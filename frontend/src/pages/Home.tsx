import { Navigate, useLocation, useParams } from "react-router-dom";
import { useMe, useProcesses, useProjects } from "../api/hooks";

function Loading() {
  return <p className="muted">Ładowanie…</p>;
}

/** Start: przejście do pierwszej przestrzeni; administrator bez przestrzeni trafia do administracji. */
export function Home() {
  const me = useMe();
  const { search } = useLocation(); // parametr ?a= (link do storki) przechodzi przez przekierowania
  if (me.isPending) return <Loading />;
  if (me.isError) return <p className="error">Nie udało się połączyć z serwerem: {me.error.message}</p>;
  const first = me.data.workspaces[0];
  if (first) return <Navigate to={{ pathname: `/w/${first.id}`, search }} replace />;
  if (me.data.user.is_admin) return <Navigate to="/ustawienia" replace />;
  return (
    <>
      <h1>Witaj, {me.data.user.display_name}</h1>
      <p className="lead">
        Nie należysz jeszcze do żadnego zespołu, więc nie masz dostępu do przestrzeni roboczych. Zespoły zakłada administrator
        systemu, a osoby dodaje do nich lider zespołu. W trybie deweloperskim możesz przełączyć się na użytkownika z danymi przykładowymi (menu
        użytkownika w prawym górnym rogu, np. „Lider zespołu analityków” albo „Administrator systemu”).
      </p>
    </>
  );
}

export function WorkspaceHome() {
  const { workspaceId } = useParams();
  const { search } = useLocation();
  const projects = useProjects(workspaceId);
  if (projects.isPending) return <Loading />;
  if (projects.isError) return <p className="error">{projects.error.message}</p>;
  const first = projects.data[0];
  if (first) return <Navigate to={{ pathname: `/w/${workspaceId}/p/${first.id}`, search }} replace />;
  return (
    <div className="empty">
      Ta przestrzeń nie ma jeszcze projektów. Projekty i procesy zakłada administrator systemu (menu użytkownika → Administracja).
    </div>
  );
}

export function ProjectHome() {
  const { workspaceId, projectId } = useParams();
  const { search } = useLocation();
  const processes = useProcesses(projectId);
  if (processes.isPending) return <Loading />;
  if (processes.isError) return <p className="error">{processes.error.message}</p>;
  const first = processes.data[0];
  if (first) return <Navigate to={{ pathname: `/w/${workspaceId}/p/${projectId}/proc/${first.id}`, search }} replace />;
  return <div className="empty">Ten projekt nie ma jeszcze procesów. Procesy z krokami zakłada administrator systemu (menu użytkownika → Administracja).</div>;
}
