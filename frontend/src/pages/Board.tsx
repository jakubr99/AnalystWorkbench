import { useState } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import type { Artifact } from "../api/client";
import { useArtifacts, useCreateArtifact, useMe, useMembers, useProcesses } from "../api/hooks";
import { ArtifactCard } from "../components/ArtifactCard";
import { useMyRole } from "../lib/context";
import { canEdit, pluralPl, TYPE_LABEL } from "../lib/labels";

/** Tablica procesu: kroki jako stacje linii, storki pod krokami, pozostałe artefakty pod spodem. */
export function Board() {
  const { workspaceId, projectId, processId } = useParams();
  const processes = useProcesses(projectId);
  const artifacts = useArtifacts(projectId);
  const members = useMembers(workspaceId);
  const role = useMyRole(workspaceId);
  const process = processes.data?.find((p) => p.id === processId);

  if (processes.isPending || artifacts.isPending) return <p className="muted">Ładowanie…</p>;
  if (processes.isError) return <p className="error">{processes.error.message}</p>;
  if (artifacts.isError) return <p className="error">{artifacts.error.message}</p>;
  if (!process) return <div className="empty">Nie znaleziono procesu.</div>;

  const all = artifacts.data;
  const stepIds = new Set(process.steps.map((s) => s.id));
  const inProcess = all.filter((a) => a.step_id && stepIds.has(a.step_id));
  const stories = inProcess.filter((a) => a.type === "story");
  const others = all.filter((a) => !(a.step_id && stepIds.has(a.step_id)) && a.status !== "archived");
  const review = all.filter((a) => a.review_required);
  const owners = new Set(stories.map((s) => s.owner_id).filter(Boolean));
  const editable = canEdit(role);

  const kpis: [string, number | string, boolean?][] = [
    ["Storki w procesie", stories.length],
    ["Analitycy", owners.size],
    ["Reguły", all.filter((a) => a.type === "rule").length],
    ["Pojęcia", all.filter((a) => a.type === "term").length],
    ["Do przeglądu", review.length, review.length > 0],
  ];

  return (
    <>
      <h1>{process.name}</h1>
      <p className="lead">
        {process.steps.length} {pluralPl(process.steps.length, "krok", "kroki", "kroków")} · kliknij artefakt, aby zobaczyć treść,
        powiązania, wersje i wpływ zmian.
      </p>
      <div className="kpis">
        {kpis.map(([label, value, warn]) => (
          <div key={label} className={`kpi${warn ? " warn" : ""}`}>
            <span>{label}</span>
            <strong>{value}</strong>
          </div>
        ))}
      </div>
      {review.length > 0 && (
        <div className="notice">
          <b>{review.length} {pluralPl(review.length, "artefakt wymaga", "artefakty wymagają", "artefaktów wymaga")} przeglądu</b> —
          zmieniło się coś, od czego zależą. Otwórz artefakt, sprawdź zmianę i potwierdź aktualność.
        </div>
      )}
      <div className="scroll">
        <div className="metro" style={{ "--n": process.steps.length } as React.CSSProperties}>
          {process.steps.map((step) => {
            const here = inProcess.filter((a) => a.step_id === step.id);
            return (
              <section className="st" key={step.id} data-step={step.code}>
                <div className="stop">
                  <i className={here.some((a) => a.review_required) ? "warn" : ""} />
                </div>
                <h3>
                  <small>{step.code}</small>
                  {step.name}
                </h3>
                {here.map((a) => (
                  <ArtifactCard key={a.id} a={a} members={members.data} showType={a.type !== "story"} />
                ))}
                {editable && <AddStory projectId={projectId!} stepId={step.id} existing={all} />}
              </section>
            );
          })}
        </div>
      </div>
      <h2>Reguły, pojęcia i pozostałe artefakty</h2>
      {others.length === 0 ? (
        <div className="empty">Brak artefaktów poza krokami procesu.</div>
      ) : (
        <div className="grid-cards">
          {others.map((a) => (
            <ArtifactCard key={a.id} a={a} members={members.data} showType />
          ))}
        </div>
      )}
    </>
  );
}

function AddStory({ projectId, stepId, existing }: { projectId: string; stepId: string; existing: Artifact[] }) {
  const [open, setOpen] = useState(false);
  const [key, setKey] = useState("");
  const [title, setTitle] = useState("");
  const create = useCreateArtifact(projectId);
  const me = useMe();
  const [params, setParams] = useSearchParams();
  const taken = existing.some((a) => a.key === key.trim());
  if (!open)
    return (
      <button className="add" onClick={() => setOpen(true)}>
        + storka
      </button>
    );
  return (
    <form
      className="addform"
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate(
          {
            type: "story",
            key: key.trim(),
            title: title.trim(),
            step_id: stepId,
            owner_id: me.data?.user.id,
            attributes: {},
            status: "active",
          },
          {
            onSuccess: (a) => {
              setOpen(false);
              setKey("");
              setTitle("");
              const next = new URLSearchParams(params);
              next.set("a", a.id);
              setParams(next);
            },
          },
        );
      }}
    >
      <input type="text" aria-label="Klucz" placeholder="Klucz, np. A-05" value={key} onChange={(e) => setKey(e.target.value)} required />
      <input type="text" aria-label="Tytuł" placeholder={`Tytuł (${TYPE_LABEL.story})`} value={title} onChange={(e) => setTitle(e.target.value)} required />
      {taken && <span className="error">Klucz „{key}” jest już zajęty.</span>}
      {create.isError && <span className="error">{create.error.message}</span>}
      <div className="row">
        <button className="btn sm pri" disabled={!key.trim() || !title.trim() || taken || create.isPending}>
          Dodaj
        </button>
        <button type="button" className="btn sm" onClick={() => setOpen(false)}>
          Anuluj
        </button>
      </div>
    </form>
  );
}
