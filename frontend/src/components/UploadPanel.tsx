import { Upload, FileText, X } from "lucide-react";
import type { SubtitleItem } from "../types/subtitle.types";

interface UploadPanelProps {
	items: SubtitleItem[];
	busy: string;
	jobId: string;
	hasQueued: boolean;
	onAddFiles: (files: FileList | null) => void;
	onParseFiles: () => void;
	onRemoveItem: (id: string) => void;
}

function UploadPanel({
	items,
	busy,
	jobId,
	hasQueued,
	onAddFiles,
	onParseFiles,
	onRemoveItem,
}: UploadPanelProps) {
	const parseCount = items.filter(
		(item) => item.status === "queued" || item.status === "parse_error",
	).length;

	return (
		<section className="panel upload-panel" aria-labelledby="upload-title">
			<div className="section-title">
				<span className="step">01</span>
				<div>
					<h2 id="upload-title">Add your subtitle files</h2>
					<p>Choose one file or build a batch. You can add several at once.</p>
				</div>
			</div>

			<label
				className="dropzone multi-dropzone"
				onDragOver={(e) => e.preventDefault()}
				onDrop={(e) => {
					e.preventDefault();
					if (!jobId && !busy) onAddFiles(e.dataTransfer.files);
				}}
			>
				<input
					type="file"
					accept=".srt,.vtt,.ass,.ssa"
					multiple
					disabled={!!busy || !!jobId}
					onChange={(e) => {
						onAddFiles(e.target.files);
						e.target.value = "";
					}}
				/>
				<Upload size={27} />
				<strong>Drop subtitle files here</strong>
				<span className="dropzone-action">Browse files</span>
				<small>
					SRT · VTT · ASS · SSA <i /> Up to 20 MB each
				</small>
			</label>

			<div className="upload-actions">
				<span className="file-count">
					<FileText size={14} />
					{items.length} file{items.length === 1 ? "" : "s"} in queue
				</span>
				<button
					className="button secondary parse-button"
					disabled={!hasQueued || !!busy}
					onClick={onParseFiles}
				>
					<FileText size={16} />
					{parseCount
						? `Parse ${parseCount} file${parseCount === 1 ? "" : "s"}`
						: "Parse files"}
				</button>
			</div>

			{items.length > 0 && (
				<div className="queued-files">
					{items.map((item) => (
						<div className="queued-file" key={item.id}>
							<FileText size={16} />
							<div className="queued-file-info">
								<b title={item.file.name}>{item.file.name}</b>
								<small>
									{item.parsed
										? `${item.parsed.source_language} · ${item.parsed.cue_count} subtitle lines`
										: item.status === "parsing"
											? "Parsing file…"
											: item.status === "parse_error"
												? item.error
												: `${(item.file.size / 1024).toFixed(1)} KB · Waiting to parse`}
								</small>
							</div>
							<span className={`mini-status ${item.status}`}>
								{item.status === "parsed"
									? "Ready"
									: item.status === "parsing"
										? "Parsing"
										: item.status === "parse_error"
											? "Error"
											: "Queued"}
							</span>
							{!busy && (
								<button
									className="icon-button"
									title="Remove file"
									onClick={() => onRemoveItem(item.id)}
								>
									<X size={15} />
								</button>
							)}
						</div>
					))}
				</div>
			)}
		</section>
	);
}

export type { UploadPanelProps };
export { UploadPanel };
