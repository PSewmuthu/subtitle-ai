function parseGlossaryText(rawGlossary: string): Record<string, string> {
	const terms: Record<string, string> = {};
	rawGlossary
		.split("\n")
		.filter(Boolean)
		.forEach((line) => {
			const idx = line.indexOf("=");
			if (idx > 0) {
				terms[line.slice(0, idx).trim()] = line.slice(idx + 1).trim();
			}
		});
	return terms;
}

function triggerBrowserDownload(
	urlOrBlob: string | Blob,
	filename: string,
): void {
	const isBlob = urlOrBlob instanceof Blob;
	const href = isBlob ? URL.createObjectURL(urlOrBlob) : urlOrBlob;

	const anchor = document.createElement("a");
	anchor.href = href;
	anchor.download = filename;
	document.body.appendChild(anchor);
	anchor.click();
	anchor.remove();

	if (isBlob) URL.revokeObjectURL(href);
}

export { parseGlossaryText, triggerBrowserDownload };
