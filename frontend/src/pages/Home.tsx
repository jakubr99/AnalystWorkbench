import { useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";
import { useAuthInfo, useCreateWorkspace, useMe, useProcesses, useProjects } from "../api/hooks";

function Loading() {
  return <p className="muted">Ładowanie…</p>;
}

/** Start: przejście do pierwszej przestrzeni albo założenie nowej. */
export function Home() {
  const me = useMe();
  const auth = useAuthInfo();
  if (me.isPending) return <Loading />;
  if (me.isError) return <p className="error">Nie udało się połączyć z serwerem: {me.error.message}</p>;
  const first = me.data.workspaces[0];
  if (first) return <Navigate to={`/w/${first.id}`} replace />;
  return (
    <>
      <h1>Witaj, {me.data.user.display_name}</h1>
      <p className="lead">Nie należysz jeszcze do żadnej przestrzeni roboczej. Utwórz własną albo — w trybie deweloperskim — przełącz się na użytkownika z danymi przykładowymi (pole „Zalogowany jako” u góry, np. „Lider zespołu analityków”).</p>
      {auth.data?.mode === "dev" && <CreateWorkspace />}
    </>
  );
}

function CreateWorkspace() {
  const [name, setName] = useState("");
  const create = useCreateWorkspace();
  const navigate = useNavigate();
  const slug = name
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/ł/g, "l")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
  return (
    <form
      className="form"
      style={{ maxWidth: 420 }}
      onSubmit={(e) => {
        e.preventDefault();
        create.mutate({ name, slug }, { onSuccess: (ws) => navigate(`/w/${ws.id}`) });
      }}
    >
      <label>
        Nazwa przestrzeni roboczej
        <input id="ws-name" type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="np. Departament Kredytów" required />
      </label>
      {create.isError && <p className="error">{create.error.message}</p>}
      <div>
        <button className="btn pri" disabled={slug.length < 2 || create.isPending}>
          Utwórz przestrzeń
        </button>
      </div>
    </form>
  );
}

export function WorkspaceHome() {
  const { workspaceId } = useParams();
  const projects = useProjects(workspaceId);
  if (projects.isPending) return <Loading />;
  if (projects.isError) return <p className="error">{projects.error.message}</p>;
  const first = projects.data[0];
  if (first) return <Navigate to={`/w/${workspaceId}/p/${first.id}`} replace />;
  return (
    <div className="empty">
      Ta przestrzeń nie ma jeszcze projektów. Tworzenie projektów i procesów z poziomu interfejsu pojawi się w kolejnej iteracji — na razie przez API (<a href="/docs">/docs</a>).
    </div>
  );
}

export function ProjectHome() {
  const { workspaceId, projectId } = useParams();
  const processes = useProcesses(projectId);
  if (processes.isPending) return <Loading />;
  if (processes.isError) return <p className="error">{processes.error.message}</p>;
  const first = processes.data[0];
  if (first) return <Navigate to={`/w/${workspaceId}/p/${projectId}/proc/${first.id}`} replace />;
  return <div className="empty">Ten projekt nie ma jeszcze procesów.</div>;
}
