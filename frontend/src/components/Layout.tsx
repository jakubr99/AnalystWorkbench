import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { getUserEmail, setUserEmail } from "../api/client";
import { useArtifacts, useAuthInfo, useDevUsers, useMe, useProcesses, useProjects, useSystemInfo } from "../api/hooks";
import { formatDate, LIBRARY_TYPES, ROLE_LABEL } from "../lib/labels";
import { useTheme, type Theme } from "../lib/theme";
import { useCtx, useMyRole } from "../lib/context";
import { ArtifactDrawer } from "./ArtifactDrawer";

function UserSwitcher() {
  const auth = useAuthInfo();
  const dev = auth.data?.mode === "dev";
  const users = useDevUsers(dev);
  const me = useMe();
  const qc = useQueryClient();
  const navigate = useNavigate();
  if (!dev) return null;
  const current = getUserEmail() ?? me.data?.user.email ?? "";
  const options = users.data ?? [];
  return (
    <label className="field" title="Tryb deweloperski: wybierz, w czyim imieniu działasz">
      Zalogowany jako (tryb dev)
      <select
        value={current}
        onChange={(e) => {
          setUserEmail(e.target.value);
          qc.clear();
          navigate("/");
        }}
      >
        {!options.some((u) => u.email === current) && current && <option value={current}>{current}</option>}
        {options.map((u) => (
          <option key={u.id} value={u.email}>
            {u.display_name} ({u.email})
          </option>
        ))}
      </select>
    </label>
  );
}

function ThemeSwitch() {
  const [theme, setTheme] = useTheme();
  const options: [Theme, string][] = [
    ["light", "Jasny"],
    ["system", "Systemowy"],
    ["dark", "Ciemny"],
  ];
  return (
    <div className="row" style={{ gap: 6, flex: "none", paddingBlock: 4 }}>
      <span className="small muted">Motyw</span>
      <div className="segmented" role="group" aria-label="Motyw">
        {options.map(([value, label]) => (
          <button key={value} type="button" aria-pressed={theme === value} onClick={() => setTheme(value)}>
            {label}
          </button>
        ))}
      </div>
    </div>
  );
}

function Footer() {
  const info = useSystemInfo();
  return (
    <footer className="foot">
      <div className="wrap">
        <span>
          <b>Analyst Workbench</b> {info.data ? `v${info.data.version}` : ""}
          {info.data?.commit && <span className="muted"> · wersja kodu {info.data.commit}</span>}
          {info.data && <span className="muted"> · uruchomiono {formatDate(info.data.started_at)}</span>}
        </span>
        <span>
          <a href="https://github.com/jakubr99/AnalystWorkbench/blob/main/CHANGELOG.md" target="_blank" rel="noreferrer">
            Co nowego
          </a>{" "}
          · <a href="/docs">Dokumentacja API</a>
        </span>
      </div>
    </footer>
  );
}

export function Layout() {
  const { workspaceId, projectId, processId } = useCtx();
  const navigate = useNavigate();
  const me = useMe();
  const projects = useProjects(workspaceId);
  const processes = useProcesses(projectId);
  const review = useArtifacts(projectId, { review_required: true });
  const library = useArtifacts(projectId, { type: LIBRARY_TYPES });
  const role = useMyRole(workspaceId);
  const base = workspaceId && projectId ? `/w/${workspaceId}/p/${projectId}` : null;
  // Na stronach bez procesu w adresie (przegląd, historia) pamiętamy ostatnio oglądany proces.
  const [lastProcess, setLastProcess] = useState<string>();
  useEffect(() => {
    if (processId) setLastProcess(processId);
  }, [processId]);
  const currentProcess =
    processId ?? (processes.data?.some((p) => p.id === lastProcess) ? lastProcess : processes.data?.[0]?.id);

  return (
    <>
      <header className="top">
        <div className="wrap">
          <div className="top-row">
            <Link to="/" className="brand">
              <i />
              Analyst Workbench
            </Link>
            <div className="ctx">
              {me.data && me.data.workspaces.length > 0 && (
                <label className="field">
                  Przestrzeń
                  <select value={workspaceId ?? ""} onChange={(e) => navigate(`/w/${e.target.value}`)}>
                    {!workspaceId && <option value="">— wybierz —</option>}
                    {me.data.workspaces.map((w) => (
                      <option key={w.id} value={w.id}>
                        {w.name}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {workspaceId && projects.data && projects.data.length > 0 && (
                <label className="field">
                  Projekt
                  <select value={projectId ?? ""} onChange={(e) => navigate(`/w/${workspaceId}/p/${e.target.value}`)}>
                    {!projectId && <option value="">— wybierz —</option>}
                    {projects.data.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.key} · {p.name}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              {base && processes.data && processes.data.length > 0 && (
                <label className="field">
                  Proces
                  <select value={currentProcess ?? ""} onChange={(e) => navigate(`${base}/proc/${e.target.value}`)}>
                    {processes.data.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              <UserSwitcher />
            </div>
          </div>
          {workspaceId && (
            <nav className="tabs" aria-label="Sekcje">
              {base && currentProcess && <NavLink to={`${base}/proc/${currentProcess}`}>Proces</NavLink>}
              {base && (
                <NavLink to={`${base}/biblioteka`}>
                  Biblioteka{library.data && <span className="count">{library.data.length}</span>}
                </NavLink>
              )}
              {base && (
                <NavLink to={`${base}/przeglad`}>
                  Do przeglądu{review.data && review.data.length > 0 && <b>{review.data.length}</b>}
                </NavLink>
              )}
              <NavLink to={base ? `${base}/historia` : `/w/${workspaceId}/historia`}>Historia</NavLink>
              <span className="spacer" />
              {role && <span className="chip">rola: {ROLE_LABEL[role]}</span>}
              <ThemeSwitch />
            </nav>
          )}
        </div>
      </header>
      <main className="wrap">
        <Outlet />
      </main>
      <Footer />
      <ArtifactDrawer />
    </>
  );
}
