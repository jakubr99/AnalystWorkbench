import { useParams } from "react-router-dom";
import { useArtifacts, useMembers } from "../api/hooks";
import { ArtifactCard } from "../components/ArtifactCard";

/** Lista artefaktów, które straciły aktualność po zmianach w modelu. */
export function Review() {
  const { workspaceId, projectId } = useParams();
  const list = useArtifacts(projectId, { review_required: true });
  const members = useMembers(workspaceId);
  if (list.isPending) return <p className="muted">Ładowanie…</p>;
  if (list.isError) return <p className="error">{list.error.message}</p>;
  return (
    <>
      <h1>Do przeglądu</h1>
      <p className="lead">
        Artefakty, od których zależało coś, co się zmieniło. Otwórz każdy, sprawdź zmianę i potwierdź aktualność — albo popraw
        artefakt (to utworzy jego nową wersję).
      </p>
      {list.data.length === 0 ? (
        <div className="notice g">Wszystko aktualne — nic nie czeka na przegląd.</div>
      ) : (
        <div className="grid-cards">
          {list.data.map((a) => (
            <ArtifactCard key={a.id} a={a} members={members.data} showType />
          ))}
        </div>
      )}
    </>
  );
}
