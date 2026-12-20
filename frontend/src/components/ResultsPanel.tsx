import {
	Download,
	AlertCircle,
	CheckCircle2,
	LoaderCircle,
	FileVideo,
	CheckSquare,
	Square,
	Archive,
	RefreshCw,
	Clock3,
} from "lucide-react";
import type { SubtitleItem } from "../types/subtitle.types";

interface ResultsPanelProps {
	parsedItems: SubtitleItem[];
	readyItems: SubtitleItem[];
	selectedIds: string[];
	selectedReady: string[];
	allReadySelected: boolean;
	jobId: string;
	onToggleSelected: (id: string, checked: boolean) => void;
	onToggleAllReady: () => void;
	onDownloadZip: (ids: string[], filename: string) => void;
	onDownloadOne: (item: SubtitleItem) => void;
}

function ResultsPanel({
	parsedItems,
	readyItems,
	selectedIds,
	selectedReady,
	allReadySelected,
	jobId,
	onToggleSelected,
	onToggleAllReady,
	onDownloadZip,
	onDownloadOne,
}: ResultsPanelProps) {
	if (!parsedItems.length) return null;

	return (
		<section className="panel file-results">
			<div className="results-toolbar">
				<div className="section-title">
					<span className="step">03</span>
					<div>
						<h2>File-by-file progress</h2>
						<p>
							Each file becomes downloadable as soon as its translation
							finishes.
						</p>
					</div>
				</div>

				<div className="download-controls">
					<button
						className="button secondary select-all"
						onClick={onToggleAllReady}
						disabled={!readyItems.length || !jobId}
					>
						{allReadySelected ? (
							<CheckSquare size={16} />
						) : (
							<Square size={16} />
						)}{" "}
						{allReadySelected ? "Clear selection" : "Select all ready"}
					</button>
					<button
						className="button primary"
						disabled={!selectedReady.length || !jobId}
						onClick={() =>
							onDownloadZip(selectedReady, "selected_sinhala_subtitles.zip")
						}
					>
						<Archive size={16} /> Download selected ({selectedReady.length})
					</button>
					<button
						className="button secondary"
						disabled={!readyItems.length || !jobId}
						onClick={() =>
							onDownloadZip(
								readyItems.map((x) => x.id),
								"all_sinhala_subtitles.zip",
							)
						}
					>
						<Download size={16} /> Download all ready
					</button>
				</div>
			</div>

			<div className="file-progress-list">
				{parsedItems.map((item) => (
					<article
						className={`file-progress-card ${item.status === "complete" ? "file-done" : ""} ${
							item.status === "failed" ? "file-failed" : ""
						}`}
						key={item.id}
					>
						<div className="file-card-top">
							<label
								className="file-select"
								title={
									item.status === "complete"
										? "Select for ZIP download"
										: "Available after translation completes"
								}
							>
								<input
									type="checkbox"
									checked={selectedIds.includes(item.id)}
									disabled={item.status !== "complete"}
									onChange={(e) => onToggleSelected(item.id, e.target.checked)}
								/>
							</label>
							<div className="file-icon">
								<FileVideo size={19} />
							</div>
							<div className="file-card-name">
								<b title={item.file.name}>{item.file.name}</b>
								<small>
									{item.parsed?.source_language} → Sinhala · {item.total_cues}{" "}
									subtitle lines · {item.parsed?.format.toUpperCase()}
								</small>
							</div>
							<span className={`file-state ${item.status}`}>
								{item.status === "complete" ? (
									<>
										<CheckCircle2 size={14} /> Completed
									</>
								) : item.status === "failed" ? (
									<>
										<AlertCircle size={14} /> Failed
									</>
								) : item.status === "retrying" ? (
									<>
										<RefreshCw size={14} className="spin" /> Retrying
									</>
								) : item.status === "translating" ? (
									<>
										<LoaderCircle size={14} className="spin" /> Translating
									</>
								) : (
									<>
										<Clock3 size={14} /> Waiting
									</>
								)}
							</span>
						</div>

						<div className="file-progress-row">
							<div className="progress-track">
								<div
									className="progress-fill"
									style={{ width: `${item.percent || 0}%` }}
								/>
							</div>
							<strong>{item.percent || 0}%</strong>
						</div>

						<div className="file-card-bottom">
							<span>
								{item.status === "complete"
									? "Your translated subtitle is ready."
									: item.status === "failed"
										? item.error
										: item.statusText ||
											(item.status === "translating"
												? "Processing subtitle batches…"
												: "Waiting in queue")}
							</span>
							{item.status === "complete" && item.parsed && (
								<button
									className="button download-one"
									onClick={() => onDownloadOne(item)}
								>
									<Download size={15} /> Download .{item.parsed.format}
								</button>
							)}
						</div>

						{item.status === "failed" && (
							<div className="file-error-text">{item.error}</div>
						)}
						{!!item.warnings?.length && (
							<div className="file-warning-text">{item.warnings.join(" ")}</div>
						)}
					</article>
				))}
			</div>
		</section>
	);
}

export type { ResultsPanelProps };
export { ResultsPanel };
