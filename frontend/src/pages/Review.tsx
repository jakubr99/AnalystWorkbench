import { useParams } from "react-router-dom";
import { useArtifacts, useMembers } from "../api/hooks";
import { ItemRow } from "../components/ItemRow";

/** Artefakty, które mogły się zdezaktualizować, bo zmieniło się coś, od czego zależą. */
export function Review() {
  const { workspaceId, projectId } = useParams();
  const list = useArtifacts(projectId, { review_required: true });
  const members = useMembers(workspaceId);
  if (list.isPending) return <p className="muted">Ładowanie…</p>;
  if (list.isError) return <p className="error">{list.error.message}</p>;
  return (
    <>
      <h1>Do aktualizacji</h1>
      <p className="lead">
        Storki i elementy biblioteki, od których <b>zależało coś, co ktoś zmienił</b> — np. zmieniono regułę R-01, więc storki,
        które ją stosują, trafiają tutaj. Sama edycja storki nie umieszcza jej na tej liście; trafiają tu storki od niej
        zależne (zakładka „Powiązania”). Otwórz każdą, sprawdź zmianę i popraw storkę albo potwierdź jej aktualność.
      </p>
      {list.data.length === 0 ? (
        <div className="notice g">
          Wszystko aktualne — żaden artefakt nie czeka na aktualizację po zmianach w elementach, od których zależy.
        </div>
      ) : (
        <section className="group">
          {list.data.map((a) => (
            <ItemRow key={a.id} a={a} members={members.data} showType />
          ))}
        </section>
      )}
    </>
  );
}
