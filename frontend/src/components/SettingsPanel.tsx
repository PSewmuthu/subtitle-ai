import { Sparkles } from "lucide-react";
import type {
	DialogueStyle,
	ProfanityHandling,
	QualityMode,
	TranslationSettings,
} from "../types/subtitle.types";

interface SettingsPanelProps {
	settings: TranslationSettings;
	busy: string;
	pendingCount: number;
	canTranslate: boolean;
	onUpdateSetting: <K extends keyof TranslationSettings>(
		key: K,
		value: TranslationSettings[K],
	) => void;
	onTranslateAll: () => void;
}

function SettingsPanel({
	settings,
	busy,
	pendingCount,
	canTranslate,
	onUpdateSetting,
	onTranslateAll,
}: SettingsPanelProps) {
	return (
		<section className="panel settings-panel" aria-labelledby="settings-title">
			<div className="section-title">
				<span className="step">02</span>
				<div>
					<h2 id="settings-title">Choose your translation style</h2>
					<p>These preferences apply to every file in this batch.</p>
				</div>
			</div>

			<label className="field">
				<span>Dialogue style</span>
				<select
					value={settings.style}
					onChange={(e) =>
						onUpdateSetting("style", e.target.value as DialogueStyle)
					}
					disabled={!!busy}
				>
					<option value="natural">Natural conversational (recommended)</option>
					<option value="casual">Casual / informal</option>
					<option value="formal">Formal / respectful</option>
					<option value="cinematic">Cinematic / dramatic</option>
				</select>
			</label>

			<label className="field">
				<span>Profanity handling</span>
				<select
					value={settings.profanity}
					onChange={(e) =>
						onUpdateSetting("profanity", e.target.value as ProfanityHandling)
					}
					disabled={!!busy}
				>
					<option value="contextual">Preserve contextual intensity</option>
					<option value="soften">Soften offensive expressions</option>
					<option value="censor">Censor strong profanity</option>
				</select>
			</label>

			<label className="field">
				<span>Quality mode</span>
				<select
					value={settings.quality}
					onChange={(e) =>
						onUpdateSetting("quality", e.target.value as QualityMode)
					}
					disabled={!!busy}
				>
					<option value="fast">Fast: parallel batches only</option>
					<option value="balanced">
						Balanced: + consistent names and tone (recommended)
					</option>
					<option value="best">Best: + editor review pass (slower)</option>
				</select>
			</label>

			<label className="toggle">
				<input
					type="checkbox"
					checked={settings.preserveEnglish}
					onChange={(e) => onUpdateSetting("preserveEnglish", e.target.checked)}
					disabled={!!busy}
				/>
				<span>
					<b>Natural Sinhala-English mix</b>
					<small>Keep familiar English words where they sound natural.</small>
				</span>
			</label>

			<label className="field">
				<span>
					Character and scene notes <small>Optional</small>
				</span>
				<textarea
					rows={3}
					value={settings.characterNotes}
					onChange={(e) => onUpdateSetting("characterNotes", e.target.value)}
					disabled={!!busy}
					placeholder="e.g. Maya and Nimal are siblings; keep their banter warm and casual."
				/>
			</label>

			<label className="field">
				<span>
					Preferred translations <small>Optional</small>
				</span>
				<textarea
					rows={3}
					value={settings.glossary}
					onChange={(e) => onUpdateSetting("glossary", e.target.value)}
					disabled={!!busy}
					placeholder={"One term per line, like:\nHello=ආයුබෝවන්"}
				/>
			</label>

			<button
				className="button primary full"
				disabled={!canTranslate || !!busy}
				onClick={onTranslateAll}
			>
				<Sparkles size={17} /> Translate {pendingCount} file
				{pendingCount === 1 ? "" : "s"} into Sinhala
			</button>
			{!pendingCount && !busy && (
				<p className="button-hint">Add and parse files to get started.</p>
			)}
		</section>
	);
}

export type { SettingsPanelProps };
export { SettingsPanel };
