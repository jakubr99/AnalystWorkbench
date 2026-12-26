import { useState } from "react";
import { useParams } from "react-router-dom";
import { useArtifacts, useMe, useMembers, useReviewMany, useReviewReasons } from "../api/hooks";
import { ItemRow } from "../components/ItemRow";
import { canEdit, pluralPl, TYPE_LABEL } from "../lib/labels";
import { useMyRole } from "../lib/context";

/** Artefakty, które mogły się zdezaktualizować, bo zmieniło się coś, od czego zależą. */
export function Review() {
  const { workspaceId, projectId } = useParams();
  const list = useArtifacts(projectId, { review_required: true });
  const members = useMembers(workspaceId);
  const me = useMe();
  const editable = canEdit(useMyRole(workspaceId));
  const review = useReviewMany();
  const reasons = useReviewReasons(projectId);
  const [mine, setMine] = useState(false);
  const [picked, setPicked] = useState<string[]>([]);
  const [note, setNote] = useState("");
  const [done, setDone] = useState<string | null>(null);
  if (list.isPending) return <p className="muted">Ładowanie…</p>;
  if (list.isError) return <p className="error">{list.error.message}</p>;
  const myId = me.data?.user.id;
  const visible = mine ? list.data.filter((a) => a.owner_id === myId) : list.data;
  const chosen = picked.filter((id) => visible.some((a) => a.id === id));
  const toggle = (id: string) => setPicked(picked.includes(id) ? picked.filter((x) => x !== id) : [...picked, id]);
  return (
    <>
      <h1>Do aktualizacji</h1>
      <p className="lead">
        Storki i elementy biblioteki, od których <b>zależało coś, co ktoś zmienił</b> — np. zmieniono regułę R-01, więc storki,
        które ją stosują, trafiają tutaj. Sama edycja storki nie umieszcza jej na tej liście; trafiają tu storki od niej
        zależne (zakładka „Powiązania”). Otwórz każdą, sprawdź zmianę i popraw storkę albo potwierdź jej aktualność.
      </p>
      {done && (
        <div className="notice g" role="status">
          {done}
        </div>
      )}
      {list.data.length === 0 ? (
        <div className="notice g">
          Wszystko aktualne — żaden artefakt nie czeka na aktualizację po zmianach w elementach, od których zależy.
        </div>
      ) : (
        <>
          <div className="filters">
            <label className="row small">
              <input type="checkbox" checked={mine} onChange={(e) => setMine(e.target.checked)} /> tylko moje storki
            </label>
            {editable && (
              <>
                <button className="btn sm" onClick={() => setPicked(chosen.length === visible.length ? [] : visible.map((a) => a.id))}>
                  {chosen.length === visible.length && visible.length > 0 ? "Odznacz wszystkie" : "Zaznacz wszystkie"}
                </button>
                <input
                  type="text"
                  aria-label="Notatka do zbiorczego potwierdzenia"
                  placeholder="Notatka (opcjonalnie)"
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  style={{ flex: "1 1 200px" }}
                />
                <button
                  className="btn sm pri"
                  disabled={chosen.length === 0 || review.isPending}
                  onClick={() =>
                    review
                      .mutateAsync({ ids: chosen, note: note.trim() || null })
                      .then((n) => {
                        setPicked([]);
                        setNote("");
                        setDone(`Potwierdzono aktualność: ${n} ${pluralPl(n, "element", "elementy", "elementów")}.`);
                      })
                      .catch(() => setDone("Zbiorcze potwierdzenie przerwane błędem — elementy potwierdzone wcześniej mają już wpis w historii, odśwież listę."))
                  }
                >
                  Potwierdzam aktualność zaznaczonych{chosen.length > 0 ? ` (${chosen.length})` : ""}
                </button>
              </>
            )}
          </div>
          <p className="muted small">
            Zbiorcze potwierdzenie stosuj tylko do elementów, które przejrzałeś — każde dostaje osobny wpis w historii.
          </p>
          {review.isError && <p className="error">{review.error.message}</p>}
          {visible.length === 0 && <div className="empty">Brak elementów spełniających filtr.</div>}
          <section className="group">
            {visible.map((a) => (
              <div className="pick-row" key={a.id}>
                {editable && (
                  <input
                    type="checkbox"
                    aria-label={`Zaznacz ${a.key}`}
                    checked={picked.includes(a.id)}
                    onChange={() => toggle(a.id)}
                  />
                )}
                <div className="pick-main">
                  <ItemRow a={a} members={members.data} showType />
                  {/* Co się zmieniło — bez otwierania storki (usprawnienie z przeklikania 0.19.1). */}
                  {(reasons.data ?? [])
                    .filter((r) => r.artifact_id === a.id)
                    .map((r, i) => (
                      <p className="review-reason small" key={i}>
                        {r.target_key ? <b>{r.target_key}</b> : <>{TYPE_LABEL[r.target_type]} w projekcie {r.target_project_key} (bez dostępu)</>}
                        {r.change ? <>: {r.change}</> : <> zmieniony (wersja {r.from_version} → {r.to_version})</>}
                      </p>
                    ))}
                </div>
              </div>
            ))}
          </section>
        </>
      )}
    </>
  );
}
