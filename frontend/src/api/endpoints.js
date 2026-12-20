const ENDPOINTS = {
	SUBTITLES: {
		PARSE: {
			method: "POST",
			path: "/parse",
			responseType: "json",
		},
		TRANSLATE_STREAM: {
			method: "POST",
			path: "/batch/translate/stream",
			responseType: "stream",
		},
		DOWNLOAD_ZIP: (jobId) => ({
			method: "POST",
			path: `/batch/${jobId}/download-zip`,
			responseType: "blob",
		}),
		DOWNLOAD_FILE: (jobId, fileId) => ({
			method: "GET",
			path: `/batch/${jobId}/files/${fileId}/download`,
			responseType: "blob",
		}),
	},
};

export default ENDPOINTS;
