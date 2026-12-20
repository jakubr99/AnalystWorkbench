import { useSprints } from "../api/hooks";
import { dateRange, shortDate, SPRINT_STATE_LABEL } from "../lib/labels";

/** Sprint i termin gotowości storki (ADR-27): lista sprintów projektu zamiast liczby, termin ręczny opcjonalny.
 *  Zamkniętego sprintu nie można wybrać (chyba że storka już w nim jest). */
export function SprintFields({
  projectId,
  sprintId,
  due,
  onChange,
}: {
  projectId: string;
  sprintId: string;
  due: string;
  onChange: (patch: { sprintId?: string; due?: string }) => void;
}) {
  const plan = useSprints(projectId);
  const sprints = (plan.data?.sprints ?? []).filter((s) => s.state !== "closed" || s.id === sprintId);
  const chosen = sprints.find((s) => s.id === sprintId);
  return (
    <>
      <label className="sprint-field">
        Sprint
        <select value={sprintId} onChange={(e) => onChange({ sprintId: e.target.value })}>
          <option value="">— bez sprintu —</option>
          {sprints.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name} · {dateRange(s.starts_on, s.ends_on)} · {SPRINT_STATE_LABEL[s.state]}
            </option>
          ))}
        </select>
      </label>
      <label className="narrow due-field">
        Termin gotowości
        <input
          type="date"
          value={due}
          onChange={(e) => onChange({ due: e.target.value })}
          title="Puste — termin wyliczony ze sprintu (start minus bufor gotowości)"
        />
        <span className="hint">
          {due
            ? "termin ręczny (ma pierwszeństwo)"
            : chosen?.due
              ? `ze sprintu: ${shortDate(chosen.due)}`
              : "bez terminu"}
        </span>
      </label>
    </>
  );
}
