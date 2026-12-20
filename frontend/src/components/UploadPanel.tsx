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
	return (
		<div className="panel upload-panel">
			<div className="section-title">
				<span className="step">01</span>
				<div>
					<h2>Upload subtitle files</h2>
					<p>Select multiple SRT, VTT, ASS or SSA files at once.</p>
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
				<strong>Choose multiple subtitle files</strong>
				<span>or drag files here · multi-select supported</span>
				<small>Maximum 20 MB per file · UTF-8 recommended</small>
			</label>

			<div className="upload-actions">
				<span className="file-count">
					<FileText size={14} />
					{items.length} file{items.length === 1 ? "" : "s"} in queue
				</span>
				<button
					className="button secondary"
					disabled={!hasQueued || !!busy}
					onClick={onParseFiles}
				>
					<FileText size={16} /> Parse files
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
		</div>
	);
}

export type { UploadPanelProps };
export { UploadPanel };
