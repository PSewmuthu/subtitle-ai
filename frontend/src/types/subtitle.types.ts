type ItemStatus =
	| "queued"
	| "parsing"
	| "parsed"
	| "parse_error"
	| "translating"
	| "retrying"
	| "complete"
	| "failed";

type DialogueStyle = "natural" | "casual" | "formal" | "cinematic";
type ProfanityHandling = "contextual" | "soften" | "censor";
type QualityMode = "fast" | "balanced" | "best";

interface SubtitleCue {
	index?: number;
	start: string;
	end: string;
	text: string;
	[key: string]: unknown;
}

interface ParsedSubtitleData {
	format: string;
	cue_count: number;
	source_language: string;
	cues: SubtitleCue[];
}

interface SubtitleItem {
	id: string;
	file: File;
	filename: string;
	status: ItemStatus;
	percent: number;
	total_cues: number;
	source_language: string;
	parsed: ParsedSubtitleData | null;
	error: string;
	statusText?: string;
	completed_cues?: number;
	total_batches?: number;
	batch?: number;
	downloadUrl?: string;
	downloadFilename?: string;
	warnings?: string[];
}

interface TranslationSettings {
	style: DialogueStyle;
	profanity: ProfanityHandling;
	preserveEnglish: boolean;
	quality: QualityMode;
	glossary: string;
	characterNotes: string;
}

interface OverallProgress {
	percent: number;
	status: string;
	total_files: number;
	completed_files: number;
	failed_files?: number;
	complete?: boolean;
	failed?: boolean;
}

interface BatchTranslatePayload {
	files: Array<{
		id: string;
		filename: string;
		format: string;
		cues: SubtitleCue[];
	}>;
	options: {
		style: DialogueStyle;
		profanity: ProfanityHandling;
		preserve_english: boolean;
		quality: QualityMode;
		glossary: Record<string, string>;
		character_notes: string;
	};
}

type StreamEvent =
	| { type: "batch_started"; job_id?: string; total_files: number }
	| {
			type: "file_started";
			job_id?: string;
			file_id: string;
			file_index: number;
			total_files: number;
			filename: string;
			status: string;
			overall_percent?: number;
	  }
	| {
			type: "file_progress";
			job_id?: string;
			file_id: string;
			file_index: number;
			total_files: number;
			stage?: string;
			percent?: number;
			status: string;
			completed_cues?: number;
			total_batches?: number;
			batch?: number;
			overall_percent?: number;
	  }
	| {
			type: "file_complete";
			job_id: string;
			file_id: string;
			filename: string;
			download_filename?: string;
			warnings?: string[];
			overall_percent?: number;
	  }
	| {
			type: "file_error";
			job_id?: string;
			file_id: string;
			filename: string;
			status: string;
			overall_percent?: number;
	  }
	| {
			type: "batch_complete";
			job_id?: string;
			status: string;
			total_files: number;
			succeeded: number;
			failed: number;
	  }
	| { type: "batch_error"; job_id?: string; status?: string };

export type {
	ItemStatus,
	DialogueStyle,
	ProfanityHandling,
	QualityMode,
	SubtitleCue,
	ParsedSubtitleData,
	SubtitleItem,
	TranslationSettings,
	OverallProgress,
	BatchTranslatePayload,
	StreamEvent,
};
