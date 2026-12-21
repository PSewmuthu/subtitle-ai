import {
	AlertCircle,
	Check,
	ChevronDown,
	ExternalLink,
	FileCheck2,
	Languages,
	Layers3,
	Moon,
	Monitor,
	Sparkles,
	Sun,
} from "lucide-react";
import { flushSync } from "react-dom";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useSubtitleBatch } from "./hooks/useSubtitleBatch";
import { UploadPanel } from "./components/UploadPanel";
import { SettingsPanel } from "./components/SettingsPanel";
import { BatchOverview } from "./components/BatchOverview";
import { ResultsPanel } from "./components/ResultsPanel";

type ThemePreference = "system" | "light" | "dark";
type Theme = Exclude<ThemePreference, "system">;

const THEME_STORAGE_KEY = "subtitle-ai-theme";
const COLOR_SCHEME_QUERY = "(prefers-color-scheme: dark)";

function readThemePreference(): ThemePreference {
	try {
		const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
		return stored === "light" || stored === "dark" ? stored : "system";
	} catch (error) {
		if (error instanceof DOMException && error.name === "SecurityError") {
			console.warn(
				"Theme preference storage is unavailable; using device theme.",
				error,
			);
			return "system";
		}
		throw error;
	}
}

function saveThemePreference(preference: ThemePreference): void {
	try {
		window.localStorage.setItem(THEME_STORAGE_KEY, preference);
	} catch (error) {
		if (
			error instanceof DOMException &&
			(error.name === "SecurityError" || error.name === "QuotaExceededError")
		) {
			console.warn(
				"Theme preference could not be saved and will reset on reload.",
				error,
			);
			return;
		}
		throw error;
	}
}

function getDeviceTheme(): Theme {
	return window.matchMedia(COLOR_SCHEME_QUERY).matches ? "dark" : "light";
}

function App() {
	const batch = useSubtitleBatch();
	const [themePreference, setThemePreference] =
		useState<ThemePreference>(readThemePreference);
	const [deviceTheme, setDeviceTheme] = useState<Theme>(getDeviceTheme);
	const themeMenuRef = useRef<HTMLDetailsElement>(null);
	const themeButtonRef = useRef<HTMLElement>(null);
	const transitionIdRef = useRef(0);
	const activeTheme =
		themePreference === "system" ? deviceTheme : themePreference;

	useEffect(() => {
		const mediaQuery = window.matchMedia(COLOR_SCHEME_QUERY);
		const updateDeviceTheme = () =>
			setDeviceTheme(mediaQuery.matches ? "dark" : "light");

		mediaQuery.addEventListener("change", updateDeviceTheme);
		return () => mediaQuery.removeEventListener("change", updateDeviceTheme);
	}, []);

	useEffect(() => {
		const closeOnOutsideClick = (event: PointerEvent) => {
			const target = event.target;
			if (target instanceof Node && !themeMenuRef.current?.contains(target)) {
				themeMenuRef.current?.removeAttribute("open");
			}
		};
		const closeOnEscape = (event: KeyboardEvent) => {
			if (event.key !== "Escape" || !themeMenuRef.current?.open) return;
			themeMenuRef.current.removeAttribute("open");
			themeButtonRef.current?.focus();
		};

		document.addEventListener("pointerdown", closeOnOutsideClick);
		document.addEventListener("keydown", closeOnEscape);
		return () => {
			document.removeEventListener("pointerdown", closeOnOutsideClick);
			document.removeEventListener("keydown", closeOnEscape);
		};
	}, []);

	useLayoutEffect(() => {
		document.documentElement.dataset.theme = activeTheme;
		document.documentElement.style.colorScheme = activeTheme;
	}, [activeTheme]);

	function changeTheme(preference: ThemePreference): void {
		const nextTheme = preference === "system" ? deviceTheme : preference;
		saveThemePreference(preference);
		themeMenuRef.current?.removeAttribute("open");
		themeButtonRef.current?.focus();

		if (nextTheme === activeTheme) {
			flushSync(() => setThemePreference(preference));
			return;
		}

		const root = document.documentElement;
		const rect = themeButtonRef.current?.getBoundingClientRect();
		const x = rect ? rect.left + rect.width / 2 : window.innerWidth / 2;
		const y = rect ? rect.top + rect.height / 2 : 32;
		const radius =
			Math.ceil(
				Math.hypot(
					Math.max(x, window.innerWidth - x),
					Math.max(y, window.innerHeight - y),
				),
			) * 1.1;
		root.style.setProperty("--theme-origin-x", `${x}px`);
		root.style.setProperty("--theme-origin-y", `${y}px`);
		root.style.setProperty("--theme-reveal-radius", `${radius}px`);

		const update = () => {
			root.dataset.theme = nextTheme;
			root.style.colorScheme = nextTheme;
			flushSync(() => setThemePreference(preference));
		};
		const clearTransitionStyles = (id: number) => {
			if (transitionIdRef.current !== id) return;
			root.style.removeProperty("--theme-origin-x");
			root.style.removeProperty("--theme-origin-y");
			root.style.removeProperty("--theme-reveal-radius");
			root.classList.remove("theme-transitioning");
		};
		const transitionId = ++transitionIdRef.current;
		const reduceMotion = window.matchMedia(
			"(prefers-reduced-motion: reduce)",
		).matches;

		if (!reduceMotion && typeof document.startViewTransition === "function") {
			const transition = document.startViewTransition(update);
			void transition.finished.then(
				() => clearTransitionStyles(transitionId),
				() => clearTransitionStyles(transitionId),
			);
			return;
		}

		if (!reduceMotion) root.classList.add("theme-transitioning");
		update();
		if (!reduceMotion) {
			window.setTimeout(() => clearTransitionStyles(transitionId), 700);
		} else {
			clearTransitionStyles(transitionId);
		}
	}

	return (
		<main className="shell">
			<header className="topbar">
				<div className="brand">
					<div className="logo">
						<Languages size={22} />
					</div>
					<div>
						<div className="brandname">
							Subtitle<span>AI</span>
						</div>
						<div className="tagline">A clearer way to localize subtitles</div>
					</div>
				</div>
				<div className="header-actions">
					<div className="workspace-label">
						<span className="dot" /> SUBTITLE WORKSPACE
					</div>
					<details className="theme-picker" ref={themeMenuRef}>
						<summary
							className="theme-button"
							ref={themeButtonRef}
							aria-label={`Appearance: ${themePreference === "system" ? `device setting, ${activeTheme}` : activeTheme}. Choose theme`}
						>
							{themePreference === "system" ? (
								<Monitor size={16} />
							) : activeTheme === "dark" ? (
								<Moon size={16} />
							) : (
								<Sun size={16} />
							)}
							<span>Theme</span>
							<ChevronDown className="theme-chevron" size={14} />
						</summary>
						<div className="theme-menu" role="group" aria-label="Choose theme">
							<button
								className="theme-option"
								type="button"
								aria-pressed={themePreference === "system"}
								onClick={() => changeTheme("system")}
							>
								<Monitor size={16} />
								<span>
									<strong>System</strong>
									<small>Match your device</small>
								</span>
								{themePreference === "system" && <Check size={15} />}
							</button>
							<button
								className="theme-option"
								type="button"
								aria-pressed={themePreference === "light"}
								onClick={() => changeTheme("light")}
							>
								<Sun size={16} />
								<span>
									<strong>Light</strong>
									<small>Bright and focused</small>
								</span>
								{themePreference === "light" && <Check size={15} />}
							</button>
							<button
								className="theme-option"
								type="button"
								aria-pressed={themePreference === "dark"}
								onClick={() => changeTheme("dark")}
							>
								<Moon size={16} />
								<span>
									<strong>Dark</strong>
									<small>Comfortable in low light</small>
								</span>
								{themePreference === "dark" && <Check size={15} />}
							</button>
						</div>
					</details>
				</div>
			</header>

			<section className="hero">
				<div className="hero-copy">
					<div className="eyebrow">
						<Sparkles size={14} /> CONTEXT-AWARE SINHALA LOCALIZATION
					</div>
					<h1>Your subtitles, in natural Sinhala.</h1>
					<p>
						Add your files, choose the voice, and follow every translation
						through to download.
					</p>
					<div className="hero-details">
						<span>
							<FileCheck2 size={15} /> SRT, VTT, ASS and SSA
						</span>
						<span>
							<Layers3 size={15} /> Multiple files, one batch
						</span>
					</div>
				</div>
			</section>

			{batch.error && (
				<div className="notice" role="alert">
					<AlertCircle size={17} />
					{batch.error}
				</div>
			)}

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

			<footer className="app-footer">
				<div className="footer-product">
					<span className="footer-mark">
						<Languages size={17} />
					</span>
					<div>
						<strong>SubtitleAI</strong>
						<span>Sinhala subtitle localization</span>
					</div>
				</div>
				<a
					className="footer-credit"
					href="https://psewmuthu.github.io/portfolio/"
					target="_blank"
					rel="noopener noreferrer"
					aria-label="Portfolio of P. Sewmuthu, opens in a new tab"
				>
					<span className="credit-monogram">PS</span>
					<span className="credit-copy">
						<small>Made by</small>
						<strong>P. Sewmuthu</strong>
					</span>
					<ExternalLink size={14} />
				</a>
			</footer>
		</main>
	);
}

export default App;
