/** Tekst bez znaczników — do historii zmian i podglądów. */
export function plainText(value: unknown): string {
  if (typeof value !== "string") return value == null ? "" : String(value);
  if (!value.trimStart().startsWith("<")) return value;
  const doc = new DOMParser().parseFromString(value, "text/html");
  return (doc.body.textContent ?? "").replace(/\s+/g, " ").trim();
}
