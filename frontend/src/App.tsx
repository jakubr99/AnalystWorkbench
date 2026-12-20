import { Guide } from "./pages/Guide";
import { Navigate, Route, Routes, useParams } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AiUsage } from "./pages/AiUsage";
import { Dashboard } from "./pages/Dashboard";
import { Admin } from "./pages/Admin";
import { Board } from "./pages/Board";
import { History } from "./pages/History";
import { Integrations } from "./pages/Integrations";
import { Graph } from "./pages/Graph";
import { Library } from "./pages/Library";
import { Home, ProjectHome, WorkspaceHome } from "./pages/Home";
import { NotFound } from "./pages/NotFound";
import { Proposals } from "./pages/Proposals";
import { Questions } from "./pages/Questions";
import { Review } from "./pages/Review";
import { SourceDetail } from "./pages/SourceDetail";
import { Sources } from "./pages/Sources";
import { StoryEditor } from "./pages/StoryEditor";
import { Team } from "./pages/Team";

/** Ścieżki aplikacji: przestrzeń (w) → projekt (p) → proces (proc). Panel artefaktu: parametr ?a=<id>. */
/** Szablony storek są widokiem w Zespole (iteracja 13) — dawne adresy przekierowują tam. */
function TemplatesRedirect() {
  const { workspaceId, projectId } = useParams();
  return <Navigate to={`/w/${workspaceId}${projectId ? `/p/${projectId}` : ""}/zespol?widok=szablony`} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Home />} />
        <Route path="w/:workspaceId" element={<WorkspaceHome />} />
        <Route path="przewodnik" element={<Guide />} />
        <Route path="ustawienia" element={<Admin />} />
        <Route path="w/:workspaceId/zespol" element={<Team />} />
        <Route path="w/:workspaceId/p/:projectId/zespol" element={<Team />} />
        <Route path="w/:workspaceId/historia" element={<History />} />
        <Route path="w/:workspaceId/p/:projectId/historia" element={<History />} />
        <Route path="w/:workspaceId/p/:projectId" element={<ProjectHome />} />
        <Route path="w/:workspaceId/p/:projectId/aktualizacja" element={<Review />} />
        <Route path="w/:workspaceId/p/:projectId/przeglad" element={<Navigate to="../aktualizacja" replace relative="path" />} />
        <Route path="w/:workspaceId/p/:projectId/pytania" element={<Questions />} />
        <Route path="w/:workspaceId/p/:projectId/biblioteka" element={<Library />} />
        <Route path="w/:workspaceId/p/:projectId/mapa" element={<Graph />} />
        <Route path="w/:workspaceId/p/:projectId/integracje" element={<Integrations />} />
        <Route path="w/:workspaceId/p/:projectId/zuzycie-ai" element={<AiUsage />} />
        <Route path="w/:workspaceId/p/:projectId/pulpit" element={<Dashboard />} />
        <Route path="w/:workspaceId/p/:projectId/zrodla" element={<Sources />} />
        <Route path="w/:workspaceId/p/:projectId/zrodla/:sourceId" element={<SourceDetail />} />
        <Route path="w/:workspaceId/p/:projectId/propozycje" element={<Proposals />} />
        <Route path="w/:workspaceId/p/:projectId/proc/:processId" element={<Board />} />
        <Route path="w/:workspaceId/p/:projectId/storka/nowa" element={<StoryEditor />} />
        <Route path="w/:workspaceId/p/:projectId/storka/:artifactId/edycja" element={<StoryEditor />} />
        <Route path="w/:workspaceId/szablony" element={<TemplatesRedirect />} />
        <Route path="w/:workspaceId/p/:projectId/szablony" element={<TemplatesRedirect />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
