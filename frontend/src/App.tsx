import { Languages, Sparkles, AlertCircle } from "lucide-react";
import { useSubtitleBatch } from "./hooks/useSubtitleBatch";
import { UploadPanel } from "./components/UploadPanel";
import { SettingsPanel } from "./components/SettingsPanel";
import { BatchOverview } from "./components/BatchOverview";
import { ResultsPanel } from "./components/ResultsPanel";

function App() {
	const batch = useSubtitleBatch();

	return (
		<main className="shell">
			<header>
				<div className="brand">
					<div className="logo">
						<Languages size={22} />
					</div>
					<div>
						<div className="brandname">
							Subtitle<span>AI</span>
						</div>
						<div className="tagline">Natural Sinhala. Preserved meaning.</div>
					</div>
				</div>
				<div className="pill">
					<span className="dot" /> AI LOCALIZATION WORKSPACE
				</div>
			</header>

			<section className="hero">
				<div className="eyebrow">
					<Sparkles size={14} /> CONTEXT-AWARE BATCH TRANSLATION
				</div>
				<h1>
					All your subtitles.
					<br />
					<em>One Sinhala workflow.</em>
				</h1>
				<p>
					Upload multiple subtitle files, track each translation independently,
					and download every completed file separately or together.
				</p>
			</section>

			<section className="workspace">
				<UploadPanel
					items={batch.items}
					busy={batch.busy}
					jobId={batch.jobId}
					hasQueued={batch.hasQueued}
					onAddFiles={batch.addFiles}
					onParseFiles={batch.parseFiles}
					onRemoveItem={batch.removeItem}
				/>

				<SettingsPanel
					settings={batch.settings}
					busy={batch.busy}
					pendingCount={batch.pendingItems.length}
					canTranslate={batch.canTranslate}
					onUpdateSetting={batch.updateSetting}
					onTranslateAll={batch.translateAll}
				/>
			</section>

			<BatchOverview
				overall={batch.overall}
				items={batch.items}
				parsedCount={batch.parsedItems.length}
				readyCount={batch.readyItems.length}
			/>

			<ResultsPanel
				parsedItems={batch.parsedItems}
				readyItems={batch.readyItems}
				selectedIds={batch.selectedIds}
				selectedReady={batch.selectedReady}
				allReadySelected={batch.allReadySelected}
				jobId={batch.jobId}
				onToggleSelected={batch.toggleSelected}
				onToggleAllReady={batch.toggleAllReady}
				onDownloadZip={batch.downloadZip}
				onDownloadOne={batch.downloadOne}
			/>

			{batch.error && (
				<div className="notice">
					<AlertCircle size={17} />
					{batch.error}
				</div>
			)}

			<footer>
				<span>SubtitleAI · Sinhala Localization Toolkit</span>
				<span>
					Developed by{" "}
					<a
						href="https://psewmuthu.github.io/portfolio/"
						target="_blank"
						rel="noopener noreferrer"
					>
						P. Sewmuthu
					</a>
				</span>
			</footer>
		</main>
	);
}

export default App;
