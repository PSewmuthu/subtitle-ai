const BASE_URL = import.meta.env.BASE_URL || "http://localhost:8000/api";

function buildApiUrl(path) {
	return `${BASE_URL}${path}`;
}

async function apiClient(endpoint, { body, headers = {}, signal } = {}) {
	const isFormData = body instanceof FormData;
	const requestHeaders = {
		...headers(isFormData ? {} : { "Content-Type": "application/json" }),
		...headers,
	};
	const response = await fetch(buildApiUrl(endpoint.path), {
		method: endpoint.method,
		headers: requestHeaders,
		body: body ? (isFormData ? body : JSON.stringify(body)) : undefined,
		signal,
	});

	if (!response.ok) {
		const errorData = await response.json().catch(() => ({}));
		throw new Error(
			errorData.detail ||
				errorData.message ||
				`Request failed (${response.status})`,
		);
	}

	if (endpoint.responseType === "stream") return response;
	if (endpoint.responseType === "blob") return response.blob();
	if (endpoint.status === 204) return null;

	return response.json();
}

export default { buildApiUrl, apiClient };
