/** Wielowybór „klik / odklik” — przyciski-etykiety ze stałej listy. */
export function ChipSelect({
  label,
  options,
  value,
  onChange,
  counts,
  className,
}: {
  label: string;
  options: string[];
  value: string[];
  onChange: (next: string[]) => void;
  counts?: Record<string, number>;
  className?: string;
}) {
  const toggle = (o: string) =>
    onChange(value.includes(o) ? value.filter((v) => v !== o) : options.filter((x) => x === o || value.includes(x)));
  return (
    <div className={`chip-select ${className ?? ""}`} role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o} type="button" className={`f${value.includes(o) ? " on" : ""}`} aria-pressed={value.includes(o)} onClick={() => toggle(o)}>
          {o}
          {counts && <span className="n">{counts[o] ?? 0}</span>}
        </button>
      ))}
    </div>
  );
}
