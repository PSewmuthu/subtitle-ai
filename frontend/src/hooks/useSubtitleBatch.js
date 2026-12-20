import { useMemo, useState } from "react";
import {
	parseSubtitleFile,
	startBatchTranslationStream,
	fetchZipArchive,
	getSingleFileDownloadUrl,
} from "../api/subtitleService";
import {
	parseGlossaryText,
	triggerBrowserDownload,
} from "../utils/subtitleHelpers";

function useSubtitleBatch() {
	const [items, setItems] = useState([]);
	const [busy, setBusy] = useState("");
	const [error, setError] = useState("");
	const [overall, setOverall] = useState(null);
	const [jobId, setJobId] = useState("");
	const [selectedIds, setSelectedIds] = useState([]);

	const [settings, setSettings] = useState({
		style: "natural",
		profanity: "contextual",
		preserveEnglish: true,
		glossary: "",
		characterNotes: "",
	});

	const updateSetting = (key, value) =>
		setSettings((prev) => ({ ...prev, [key]: value }));

	const parsedItems = useMemo(() => items.filter((x) => x.parsed), [items]);
	const readyItems = useMemo(
		() => items.filter((x) => x.status === "complete"),
		[items],
	);
	const pendingItems = useMemo(
		() => parsedItems.filter((x) => x.status !== "complete"),
		[parsedItems],
	);
	const selectedReady = useMemo(
		() => selectedIds.filter((id) => readyItems.some((x) => x.id === id)),
		[selectedIds, readyItems],
	);

	const hasQueued = items.some(
		(x) => x.status === "queued" || x.status === "parse_error",
	);
	const allReadySelected =
		readyItems.length > 0 &&
		readyItems.every((x) => selectedIds.includes(x.id));
	const canTranslate =
		pendingItems.length > 0 &&
		!busy &&
		!items.some((x) => x.status === "parsing") &&
		!jobId;

	function addFiles(fileList) {
		const accepted = Array.from(fileList || []).filter((f) =>
			/\.(srt|vtt|ass|ssa)$/i.test(f.name),
		);
		if (!accepted.length) {
			setError("Choose subtitle files in SRT, VTT, ASS, or SSA format.");
			return;
		}
		setError("");
		const additions = accepted.map((file) => ({
			id: crypto.randomUUID(),
			file,
			filename: file.name,
			status: "queued",
			percent: 0,
			total_cues: 0,
			source_language: "",
			parsed: null,
			error: "",
		}));
		setItems((curr) => [...curr, ...additions]);
	}

	function removeItem(id) {
		setItems((curr) => curr.filter((x) => x.id !== id));
		setSelectedIds((curr) => curr.filter((x) => x !== id));
	}

	async function parseFiles() {
		const queued = items.filter(
			(x) => x.status === "queued" || x.status === "parse_error",
		);
		if (!queued.length) return;

		setError("");
		setBusy("Parsing files…");
		setItems((curr) =>
			curr.map((x) =>
				queued.some((q) => q.id === x.id)
					? { ...x, status: "parsing", error: "" }
					: x,
			),
		);

		await Promise.all(
			queued.map(async (item) => {
				try {
					const data = await parseSubtitleFile(item.file);
					setItems((curr) =>
						curr.map((x) =>
							x.id === item.id
								? {
										...x,
										parsed: data,
										status: "parsed",
										percent: 0,
										total_cues: data.cue_count,
										source_language: data.source_language,
										error: "",
									}
								: x,
						),
					);
				} catch (err) {
					setItems((curr) =>
						curr.map((x) =>
							x.id === item.id
								? { ...x, status: "parse_error", error: err.message }
								: x,
						),
					);
				}
			}),
		);
		setBusy("");
	}

	async function translateAll() {
		if (!parsedItems.length) return;

		setError("");
		setJobId("");
		setSelectedIds([]);
		setBusy("Translating files…");
		setOverall({
			percent: 0,
			status: "Preparing your subtitle files…",
			total_files: parsedItems.length,
			completed_files: 0,
		});
		setItems((curr) =>
			curr.map((x) =>
				x.parsed
					? { ...x, status: "queued", percent: 0, error: "", downloadUrl: "" }
					: x,
			),
		);

		const payload = {
			files: pendingItems.map((item) => ({
				id: item.id,
				filename: item.file.name,
				format: item.parsed.format,
				cues: item.parsed.cues,
			})),
			options: {
				style: settings.style,
				profanity: settings.profanity,
				preserve_english: settings.preserveEnglish,
				glossary: parseGlossaryText(settings.glossary),
				character_notes: settings.characterNotes,
			},
		};

		try {
			await startBatchTranslationStream(payload, (event) => {
				if (!event?.type) return;
				if (event.job_id) setJobId(event.job_id);

				switch (event.type) {
					case "batch_started":
						setOverall({
							percent: 0,
							status: "Translation queue started",
							total_files: event.total_files,
							completed_files: 0,
						});
						break;
					case "file_started":
						setItems((curr) =>
							curr.map((x) =>
								x.id === event.file_id
									? {
											...x,
											status: "translating",
											percent: 0,
											statusText: event.status,
										}
									: x,
							),
						);
						setOverall((curr) => ({
							...curr,
							percent: event.overall_percent || 0,
							status: `Processing file ${event.file_index} of ${event.total_files}: ${event.filename}`,
						}));
						break;
					case "file_progress":
						setItems((curr) =>
							curr.map((x) =>
								x.id === event.file_id
									? {
											...x,
											status:
												event.stage === "retrying" ? "retrying" : "translating",
											percent: event.percent || 0,
											statusText: event.status,
											completed_cues: event.completed_cues || 0,
										}
									: x,
							),
						);
						setOverall((curr) => ({
							...curr,
							percent: event.overall_percent ?? curr?.percent ?? 0,
							status: `File ${event.file_index} of ${event.total_files}: ${event.status}`,
						}));
						break;
					case "file_complete":
						setItems((curr) =>
							curr.map((x) =>
								x.id === event.file_id
									? {
											...x,
											status: "complete",
											percent: 100,
											statusText: "Ready to download",
											downloadUrl: getSingleFileDownloadUrl(
												event.job_id,
												event.file_id,
											),
											downloadFilename: event.download_filename,
											warnings: event.warnings || [],
										}
									: x,
							),
						);
						setOverall((curr) => ({
							...curr,
							percent: event.overall_percent ?? curr?.percent ?? 0,
							status: `${event.filename} completed`,
							completed_files: (curr?.completed_files || 0) + 1,
						}));
						break;
					case "file_error":
						setItems((curr) =>
							curr.map((x) =>
								x.id === event.file_id
									? {
											...x,
											status: "failed",
											percent: 0,
											error: event.status,
											statusText: "Translation failed",
										}
									: x,
							),
						);
						setOverall((curr) => ({
							...curr,
							percent: event.overall_percent ?? curr?.percent ?? 0,
							status: `${event.filename} failed — continuing with the next file`,
						}));
						break;
					case "batch_complete":
						setOverall({
							percent: 100,
							status: event.status,
							total_files: event.total_files,
							completed_files: event.succeeded,
							failed_files: event.failed,
							complete: true,
						});
						break;
					case "batch_error":
						throw new Error(event.status || "Batch translation failed");
				}
			});
		} catch (err) {
			setError(err.message);
			setOverall((curr) =>
				curr ? { ...curr, status: err.message, failed: true } : null,
			);
		} finally {
			setBusy("");
		}
	}

	async function downloadZip(ids, filename) {
		if (!jobId || !ids.length) return;
		setError("");
		try {
			const blob = await fetchZipArchive(jobId, ids);
			triggerBrowserDownload(blob, filename);
		} catch (err) {
			setError(err.message);
		}
	}

	function downloadOne(item) {
		if (!item.downloadUrl) return;
		const filename =
			item.downloadFilename || `${item.file.name}_si.${item.parsed.format}`;
		triggerBrowserDownload(item.downloadUrl, filename);
	}

	const toggleSelected = (id, checked) =>
		setSelectedIds((curr) =>
			checked ? [...new Set([...curr, id])] : curr.filter((x) => x !== id),
		);

	const toggleAllReady = () =>
		setSelectedIds(allReadySelected ? [] : readyItems.map((x) => x.id));

	return {
		items,
		parsedItems,
		readyItems,
		pendingItems,
		selectedReady,
		selectedIds,
		busy,
		error,
		overall,
		jobId,
		settings,
		hasQueued,
		allReadySelected,
		canTranslate,
		updateSetting,
		addFiles,
		removeItem,
		parseFiles,
		translateAll,
		downloadZip,
		downloadOne,
		toggleSelected,
		toggleAllReady,
	};
}

export default useSubtitleBatch;
