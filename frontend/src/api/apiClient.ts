import type { EndpointConfig } from "./endpoints";

const API_BASE_URL =
	import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

interface ApiRequestOptions {
	body?: unknown;
	headers?: Record<string, string>;
	signal?: AbortSignal;
}

function buildApiUrl(path: string): string {
	const baseUrl = API_BASE_URL.replace(/\/+$/, "");
	const normalizedPath = path.startsWith("/") ? path : `/${path}`;
	return `${baseUrl}${normalizedPath}`;
}

async function apiClient(
	endpoint: EndpointConfig & { responseType: "stream" },
	options?: ApiRequestOptions,
): Promise<Response>;

async function apiClient(
	endpoint: EndpointConfig & { responseType: "blob" },
	options?: ApiRequestOptions,
): Promise<Blob>;

async function apiClient<T>(
	endpoint: EndpointConfig,
	options?: ApiRequestOptions,
): Promise<T>;

async function apiClient<T>(
	endpoint: EndpointConfig,
	{ body, headers = {}, signal }: ApiRequestOptions = {},
): Promise<T | Blob | Response | null> {
	const isFormData = body instanceof FormData;

	const requestHeaders: HeadersInit = {
		...(isFormData ? {} : { "Content-Type": "application/json" }),
		...headers,
	};

	const response = await fetch(buildApiUrl(endpoint.path), {
		method: endpoint.method,
		headers: requestHeaders,
		body:
			body !== undefined
				? isFormData
					? (body as FormData)
					: JSON.stringify(body)
				: undefined,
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
	if (endpoint.responseType === "blob") return await response.blob();
	if (response.status === 204) return null;

	return (await response.json()) as T;
}

export type { ApiRequestOptions };
export { buildApiUrl, apiClient };
