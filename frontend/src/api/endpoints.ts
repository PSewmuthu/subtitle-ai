type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
type ResponseType = "json" | "blob" | "stream";

interface EndpointConfig {
	method: HttpMethod;
	path: string;
	responseType?: ResponseType;
}

const ENDPOINTS = {
	SUBTITLES: {
		PARSE: { method: "POST", path: "/parse", responseType: "json" },
		TRANSLATE_STREAM: {
			method: "POST",
			path: "/batch/translate/stream",
			responseType: "stream",
		},
		DOWNLOAD_ZIP: (jobId: string): EndpointConfig => ({
			method: "POST",
			path: `/batch/${jobId}/download-zip`,
			responseType: "blob",
		}),
		DOWNLOAD_FILE: (jobId: string, fileId: string): EndpointConfig => ({
			method: "GET",
			path: `/batch/${jobId}/files/${fileId}/download`,
			responseType: "blob",
		}),
	},
} as const;

export type { HttpMethod, ResponseType, EndpointConfig };
export { ENDPOINTS };
