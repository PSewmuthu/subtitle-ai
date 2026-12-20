import io
import uuid
import json
import zipfile
import asyncio
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse, Response
from app.core.config import settings
from app.core.constants import MAX_STORED_BATCH_JOBS
from app.services.translate_services import translate_request
from app.services.subtitle_services import safe_filename, render_subtitle
from app.schemas.translate_schemas import BatchTranslateRequest, TranslateRequest

router = APIRouter(prefix="/batch")

BATCH_JOBS: dict[str, dict] = {}  # In-memory storage for batch jobs


@router.post("/translate/stream")
async def batch_translate_stream(request: BatchTranslateRequest):
    if not request.files:
        raise HTTPException(
            status_code=400, detail="No files provided for translation.")

    seen_ids = set()
    total_cues = 0
    for item in request.files:
        if item.id in seen_ids:
            raise HTTPException(
                status_code=400, detail=f"Duplicate ID found: {item.id}")
        seen_ids.add(item.id)

        if not item.cues:
            raise HTTPException(
                status_code=400, detail=f"{item.filename} has no cues for translation.")

        if len(item.cues) > settings.max_cues:
            raise HTTPException(
                status_code=413, detail=f"{item.filename} exceeds the maximum number of cues ({settings.max_cues}).")

        total_cues += len(item.cues)

    if total_cues > settings.max_cues * 10:
        raise HTTPException(
            status_code=413, detail=f"Total number of cues across all files exceeds the maximum allowed ({settings.max_cues * 10}).")

    job_id = str(uuid.uuid4())
    BATCH_JOBS[job_id] = {"files": {},
                          "created": asyncio.get_running_loop().time()}

    while len(BATCH_JOBS) > MAX_STORED_BATCH_JOBS:
        BATCH_JOBS.pop(next(iter(BATCH_JOBS)))  # Remove the oldest job

    async def event_stream():
        queue: asyncio.Queue = asyncio.Queue()

        async def publish(event: dict):
            await queue.put(event)

        async def worker():
            completed_cues = 0
            succeeded = 0
            failed = 0

            try:
                await queue.put({
                    "type": "batch_started", "job_id": job_id,
                    "total_files": len(request.files), "total_cues": total_cues,
                    "overall_percent": 0,
                    "files": [{"id": f.id, "filename": safe_filename(f.filename), "total_cues": len(f.cues), "status": "queued", "percent": 0} for f in request.files]
                })

                for index, item in enumerate(request.files, start=1):
                    filename = safe_filename(item.filename)
                    await queue.put({
                        "type": "file_started", "job_id": job_id, "file_id": item.id,
                        "filename": filename, "file_index": index,
                        "total_files": len(request.files), "total_cues": len(item.cues),
                        "percent": 0, "overall_percent": round(completed_cues / total_cues * 100),
                        "stage": "starting", "status": f"Starting {filename}..."
                    })

                    try:
                        async def file_progress(event: dict):
                            file_percent = max(
                                0, min(99, int(event.get("percent", 0))))
                            file_done = int(event.get("completed_cues", 0))
                            overall = round(
                                (completed_cues + len(item.cues) * file_percent / 100) / total_cues * 100)
                            await publish({
                                "type": "file_progress", "job_id": job_id,
                                "file_id": item.id, "filename": filename,
                                "file_index": index, "total_files": len(request.files),
                                "total_cues": len(item.cues), "overall_percent": overall,
                                **event, "percent": file_percent,
                            })

                        full_translate_request = TranslateRequest(
                            cues=item.cues, options=request.options, format=item.format
                        )
                        result = await translate_request(full_translate_request, file_progress)
                        translated_map = {
                            row.id: row.translated_text for row in result.translations}
                        rendered = render_subtitle(
                            item.cues, translated_map, item.format)
                        output_name = f"{Path(filename).stem}_si.{item.format}"

                        BATCH_JOBS[job_id]["files"][item.id] = {
                            "filename": output_name,
                            "content": rendered.encode("utf-8"),
                            "format": item.format,
                            "warnings": result.warnings
                        }
                        succeeded += 1
                        completed_cues += len(item.cues)

                        await queue.put({
                            "type": "file_complete", "job_id": job_id,
                            "file_id": item.id, "filename": filename,
                            "download_filename": output_name, "file_index": index,
                            "total_files": len(request.files), "total_cues": len(item.cues),
                            "percent": 100, "overall_percent": round(completed_cues / total_cues * 100),
                            "stage": "complete", "status": "Translation completed — ready to download",
                            "warnings": result.warnings
                        })
                    except Exception as e:
                        failed += 1
                        completed_cues += len(item.cues)
                        await queue.put({
                            "type": "file_error", "job_id": job_id,
                            "file_id": item.id, "filename": filename,
                            "file_index": index, "total_files": len(request.files),
                            "total_cues": len(item.cues), "percent": 0,
                            "overall_percent": round(completed_cues / total_cues * 100),
                            "stage": "error", "status": str(e)
                        })

                BATCH_JOBS[job_id]["complete"] = True
                await queue.put({
                    "type": "batch_complete", "job_id": job_id,
                    "total_files": len(request.files), "succeeded": succeeded,
                    "failed": failed, "overall_percent": 100,
                    "status": f"Finished: {succeeded} completed, {failed} failed."
                })
            except asyncio.CancelledError:
                raise
            except Exception as e:
                await queue.put({"type": "batch_error", "job_id": job_id, "status": str(e)})
            finally:
                await queue.put(None)

        task = asyncio.create_task(worker())

        try:
            while True:
                event = await queue.get()
                if event is None:
                    break

                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(
        event_stream(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache",
                 "Connection": "keep-alive", "X-Accel-Buffering": "no"}
    )


@router.get("/{job_id}/files/{file_id}/download")
async def download_batch_file(job_id: str, file_id: str):
    job = BATCH_JOBS.get(job_id)

    if not job or file_id not in job["files"]:
        raise HTTPException(
            status_code=404, detail="File not found for the given job ID.")

    item = job["files"][file_id]
    media = {
        "srt": "application/x-subrip; charset=utf-8",
        "vtt": "text/vtt; charset=utf-8",
        "ass": "text/plain; charset=utf-8"
    }[item["format"]]

    return Response(
        content=item["content"],
        media_type=media,
        headers={
            "Content-Disposition": f'attachment; filename="{item["filename"]}"'}
    )


@router.post("/{job_id}/download-all")
async def download_all_files(job_id: str, request: dict):
    job = BATCH_JOBS.get(job_id)

    if not job:
        raise HTTPException(
            status_code=404, detail="Batch results not found. The server may have been restarted or the job ID is invalid.")

    file_ids = request.get("file_ids", [])
    if not isinstance(file_ids, list) or not file_ids:
        raise HTTPException(
            status_code=400, detail="Select at least one file to download.")

    selected = [(file_id, job["files"].get(file_id)) for file_id in file_ids]
    selected = [(file_id, item) for file_id, item in selected if item]
    if not selected:
        raise HTTPException(
            status_code=404, detail="None of the selected files are redy for download or do not exist.")

    output = io.BytesIO()
    used_names = set()

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_id, item in selected:
            name = item["filename"]
            if name in used_names:
                stem, suffix = Path(name).stem, Path(name).suffix
                name = f"{stem}_{file_id[:8]}{suffix}"

            used_names.add(name)
            archive.writestr(name, item["content"])

    return Response(
        content=output.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="sinhala_subtitles_{job_id[:8]}.zip"'}
    )
