import { Sparkles } from "lucide-react";
import type {
	DialogueStyle,
	ProfanityHandling,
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
		<div className="panel settings-panel">
			<div className="section-title">
				<span className="step">02</span>
				<div>
					<h2>Translation settings</h2>
					<p>Apply the same localization preferences to all files.</p>
				</div>
			</div>

			<label className="field">
				Dialogue style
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
				Profanity handling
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

			<label className="toggle">
				<input
					type="checkbox"
					checked={settings.preserveEnglish}
					onChange={(e) => onUpdateSetting("preserveEnglish", e.target.checked)}
					disabled={!!busy}
				/>
				<span>
					<b>Natural Sinhala-English mix</b>
					<small>
						Keep English words where Sri Lankan speakers would naturally use
						them.
					</small>
				</span>
			</label>

			<label className="field">
				Character / scene notes
				<textarea
					rows={2}
					value={settings.characterNotes}
					onChange={(e) => onUpdateSetting("characterNotes", e.target.value)}
					disabled={!!busy}
					placeholder="Optional: John and Sarah are close friends. Keep their dialogue casual."
				/>
			</label>

			<label className="field">
				Translation glossary
				<textarea
					rows={2}
					value={settings.glossary}
					onChange={(e) => onUpdateSetting("glossary", e.target.value)}
					disabled={!!busy}
					placeholder="One term per line: Source term=Preferred Sinhala term"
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
		</div>
	);
}

export type { SettingsPanelProps };
export { SettingsPanel };
