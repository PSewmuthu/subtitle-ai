import type { OverallProgress, SubtitleItem } from "../types/subtitle.types";

interface BatchOverviewProps {
	overall: OverallProgress | null;
	items: SubtitleItem[];
	parsedCount: number;
	readyCount: number;
}

function BatchOverview({
	overall,
	items,
	parsedCount,
	readyCount,
}: BatchOverviewProps) {
	if (!overall) return null;
	const clampedPercent = Math.max(0, Math.min(100, overall.percent || 0));
	const processedCount = items.filter((x) =>
		["complete", "failed"].includes(x.status),
	).length;
	const failedCount = items.filter((x) => x.status === "failed").length;

	return (
		<section
			className={`overall-panel ${overall.complete ? "is-complete" : ""} ${overall.failed ? "has-error" : ""}`}
			aria-live="polite"
		>
			<div className="overall-heading">
				<div>
					<div className="progress-kicker">BATCH OVERVIEW</div>
					<h2>
						{overall.complete
							? "Batch processing finished"
							: "Translating your subtitle collection"}
					</h2>
					<p>{overall.status}</p>
				</div>
				<div className="overall-number">
					{clampedPercent}
					<span>%</span>
				</div>
			</div>

			<div className="progress-track overall-track">
				<div
					className="progress-fill"
					style={{ width: `${clampedPercent}%` }}
				/>
			</div>

			<div className="overall-meta">
				<span>
					{processedCount} of {overall.total_files || parsedCount} files
					processed
				</span>
				<span>
					{readyCount} ready · {failedCount} failed
				</span>
			</div>
		</section>
	);
}

export type { BatchOverviewProps };
export { BatchOverview };
