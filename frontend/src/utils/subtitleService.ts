import { apiClient, buildApiUrl } from "../api/apiClient";
import { ENDPOINTS } from "../api/endpoints";
import type {
	BatchTranslatePayload,
	ParsedSubtitleData,
	StreamEvent,
} from "../types/subtitle.types";

async function parseSubtitleFile(file: File): Promise<ParsedSubtitleData> {
	const formData = new FormData();
	formData.append("file", file);
	return await apiClient<ParsedSubtitleData>(ENDPOINTS.SUBTITLES.PARSE, {
		body: formData,
	});
}

async function startBatchTranslationStream(
	payload: BatchTranslatePayload,
	onEvent: (event: StreamEvent) => void,
): Promise<void> {
	const response = await apiClient(ENDPOINTS.SUBTITLES.TRANSLATE_STREAM, {
		body: payload,
	});
	if (!response.body) {
		throw new Error("Your browser does not support streamed progress updates.");
	}

	const reader = response.body.getReader();
	const decoder = new TextDecoder();
	let buffer = "";
	let finished = false;

	const processChunk = (rawChunk: string) => {
		const line = rawChunk.split("\n").find((x) => x.startsWith("data:"));
		if (!line) return;
		const event = JSON.parse(line.slice(5).trim()) as StreamEvent;
		if (event.type === "batch_complete") finished = true;
		onEvent(event);
	};

	while (true) {
		const { value, done } = await reader.read();
		if (done) break;
		buffer += decoder.decode(value, { stream: true });
		const chunks = buffer.split("\n\n");
		buffer = chunks.pop() || "";
		chunks.forEach(processChunk);
	}

	if (buffer.trim()) processChunk(buffer);
	if (!finished) {
		throw new Error("The progress stream ended before all files finished.");
	}
}

async function fetchZipArchive(
	jobId: string,
	fileIds: string[],
): Promise<Blob> {
	return await apiClient(ENDPOINTS.SUBTITLES.DOWNLOAD_ZIP(jobId), {
		body: { file_ids: fileIds },
	});
}

function getSingleFileDownloadUrl(jobId: string, fileId: string): string {
	return buildApiUrl(ENDPOINTS.SUBTITLES.DOWNLOAD_FILE(jobId, fileId).path);
}

export {
	parseSubtitleFile,
	startBatchTranslationStream,
	fetchZipArchive,
	getSingleFileDownloadUrl,
};
