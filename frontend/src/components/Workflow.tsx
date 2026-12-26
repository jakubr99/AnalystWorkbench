import { useState } from "react";
import type { Artifact, Schemas } from "../api/client";
import { useChangeStatus, useStatusOptions } from "../api/hooks";
import { StatusChip } from "./Status";

/** Czasowniki akcji przejścia — czytelniejsze niż nazwa statusu docelowego. */
const ACTION: Partial<Record<Schemas["ArtifactStatus"], string>> = {
  in_analysis: "Do analizy",
  in_review: "Przekaż do weryfikacji",
  changes_requested: "Odeślij do poprawy",
  approved: "Zatwierdź",
  handed_over: "Przekazana do realizacji",
  on_hold: "Wstrzymaj",
  cancelled: "Anuluj storkę",
  draft: "Cofnij do szkicu",
  active: "Obowiązuje",
  archived: "Wycofaj",
};

const RARE: Schemas["ArtifactStatus"][] = ["on_hold", "cancelled"];

/** Pasek przepływu: bieżący status i dostępne przejścia (z powodem blokady, np. Definition of Ready). */
export function WorkflowBar({ a, onChanged }: { a: Artifact; onChanged: (msg: string) => void }) {
  const options = useStatusOptions(a.id);
  const change = useChangeStatus(a.id);
  const [target, setTarget] = useState<Schemas["StatusOptionOut"] | null>(null);
  const [comment, setComment] = useState("");
  const blocked = options.data?.filter((o) => !o.allowed && o.reason && !o.reason.startsWith("wymaga roli")) ?? [];
  const available = options.data?.filter((o) => o.allowed) ?? [];
  // Rzadkie przejścia (wstrzymanie, anulowanie) w menu „Więcej” — z dala od „Zamknij” panelu (iteracja 13, D-09).
  const main = available.filter((o) => !RARE.includes(o.status));
  const rare = available.filter((o) => RARE.includes(o.status));
  const pick = (o: Schemas["StatusOptionOut"]) => {
    setTarget(o);
    setComment("");
  };
  return (
    <div className="workflow" aria-label="Przepływ statusu">
      <div className="wf-head">
        <span className="row" style={{ gap: 6 }}>
          <span className="small muted">Status:</span>
          <StatusChip status={a.status} />
        </span>
        <div className="wf-actions">
        {main.map((o) => (
          <button key={o.status} className={`btn sm${o.status === "approved" || o.status === "in_review" ? " pri" : ""}`} disabled={change.isPending} onClick={() => pick(o)}>
            {ACTION[o.status] ?? o.label}
          </button>
        ))}
        {rare.length > 0 && (
          <details className="wf-more">
            <summary className="btn sm">Więcej ▾</summary>
            <div className="wf-more-menu">
              {rare.map((o) => (
                <button
                  key={o.status}
                  className="btn sm"
                  onClick={(e) => {
                    e.currentTarget.closest("details")?.removeAttribute("open");
                    pick(o);
                  }}
                >
                  {ACTION[o.status] ?? o.label}
                </button>
              ))}
            </div>
          </details>
        )}
        </div>
      </div>
      {blocked.map((o) => (
        <p key={o.status} className="reason" style={{ margin: 0 }}>
          „{ACTION[o.status] ?? o.label}” niedostępne: {o.reason}
        </p>
      ))}
      {target && (
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault();
            const submitted = target;
            change
              .mutateAsync({ status: submitted.status, comment: comment.trim() || null })
              .then(() => {
                onChanged(`${a.key}: status „${submitted.label}”.`);
                // Zamykamy tylko formularz tej zmiany: gdy w międzyczasie wybrano kolejne przejście, jego formularz zostaje.
                setTarget((t) => (t?.status === submitted.status ? null : t));
              }, () => undefined);
          }}
        >
          <input
            type="text"
            aria-label="Komentarz do zmiany statusu"
            placeholder={target.status === "changes_requested" ? "Co poprawić? (zalecane)" : "Komentarz (opcjonalnie)"}
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            style={{ flex: 1 }}
            autoFocus
          />
          <button className="btn sm pri" disabled={change.isPending}>
            Potwierdź: {target.label}
          </button>
          <button type="button" className="btn sm" onClick={() => setTarget(null)}>
            Anuluj
          </button>
        </form>
      )}
      {change.isError && <p className="error">{change.error.message}</p>}
    </div>
  );
}
