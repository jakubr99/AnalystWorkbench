import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { getUserEmail, setUserEmail } from "../api/client";
import {
  useArtifacts,
  useAuthInfo,
  useDevUsers,
  useMe,
  useProcesses,
  useProjectQuestions,
  useProjects,
  useSystemInfo,
} from "../api/hooks";
import { formatDate, LIBRARY_TYPES, OPEN_QUESTION, ROLE_LABEL } from "../lib/labels";
import { useTheme, type Theme } from "../lib/theme";
import { useCtx, useMyRole } from "../lib/context";
import { ArtifactDrawer } from "./ArtifactDrawer";

/** Menu użytkownika: kto jest zalogowany, jaka rola, przełącznik użytkownika (tryb dev) i motyw. */
function UserMenu({ role, workspaceId, projectId }: { role: ReturnType<typeof useMyRole>; workspaceId?: string; projectId?: string }) {
  const auth = useAuthInfo();
  const dev = auth.data?.mode === "dev";
  const users = useDevUsers(dev);
  const me = useMe();
  const qc = useQueryClient();
  const [theme, setTheme] = useTheme();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === "Escape" : !ref.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);
  const user = me.data?.user;
  const current = getUserEmail() ?? user?.email ?? "";
  const options = users.data ?? [];
  const initial = user?.display_name.trim()[0]?.toUpperCase() ?? "?";
  const themes: [Theme, string][] = [
    ["light", "Jasny"],
    ["system", "Systemowy"],
    ["dark", "Ciemny"],
  ];
  return (
    <div className="user-menu" ref={ref}>
      <button className="user-btn" aria-haspopup="true" aria-expanded={open} aria-label="Menu użytkownika" onClick={() => setOpen(!open)}>
        <span className="avatar lg" style={{ "--pc": "var(--brand)" } as React.CSSProperties}>
          {initial}
        </span>
        <span className="user-name">{user?.display_name.split(" — ")[0] ?? "…"}</span>
        <span className="muted caret">▾</span>
      </button>
      {open && (
        <div className="user-panel" role="dialog" aria-label="Ustawienia użytkownika">
          <div className="who">
            <span className="avatar lg" style={{ "--pc": "var(--brand)" } as React.CSSProperties}>
              {initial}
            </span>
            <div>
              <b>{user?.display_name}</b>
              <span className="small muted">{user?.email}</span>
            </div>
          </div>
          {role && (
            <div className="row small">
              <span className="muted">Rola w przestrzeni:</span>
              <span className="chip brand">{ROLE_LABEL[role]}</span>
            </div>
          )}
          {user?.is_admin && (
            <div className="row small">
              <span className="muted">Rola w systemie:</span>
              <span className="chip warn">administrator</span>
            </div>
          )}
          <nav className="user-links" aria-label="Ustawienia">
            {workspaceId && (
              <Link to={`/w/${workspaceId}${projectId ? `/p/${projectId}` : ""}/zespol`} onClick={() => setOpen(false)}>
                Zespół przestrzeni
              </Link>
            )}
            {user?.is_admin && (
              <Link to="/ustawienia" onClick={() => setOpen(false)}>
                Administracja (przestrzenie, projekty, procesy)
              </Link>
            )}
          </nav>
          {dev && (
            <label className="field">
              Przełącz użytkownika (tryb deweloperski)
              <select
                value={current}
                onChange={(e) => {
                  // Pełne przeładowanie: czyści wszystkie dane poprzedniego użytkownika i działa także wtedy,
                  // gdy jesteśmy już na stronie startowej (samo navigate("/") nie odświeżało widoku).
                  setUserEmail(e.target.value);
                  qc.clear();
                  setOpen(false);
                  window.location.assign("/");
                }}
              >
                {!options.some((u) => u.email === current) && current && <option value={current}>{current}</option>}
                {options.map((u) => (
                  <option key={u.id} value={u.email}>
                    {u.display_name}
                    {u.has_access ? "" : " (bez dostępu)"}
                  </option>
                ))}
              </select>
            </label>
          )}
          <div className="field">
            Motyw
            <div className="segmented" role="group" aria-label="Motyw">
              {themes.map(([value, label]) => (
                <button key={value} type="button" aria-pressed={theme === value} onClick={() => setTheme(value)}>
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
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
  const questions = useProjectQuestions(projectId);
  const openQuestions = questions.data?.filter((q) => OPEN_QUESTION.includes(q.status)).length ?? 0;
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
            </div>
            <UserMenu role={role} workspaceId={workspaceId} projectId={projectId} />
          </div>
          {workspaceId && (
            <nav className="tabs" aria-label="Sekcje">
              {base && currentProcess && <NavLink to={`${base}/proc/${currentProcess}`}>Proces</NavLink>}
              {base && (
                <NavLink to={`${base}/biblioteka`}>
                  Biblioteka{library.data && <span className="count">{library.data.length}</span>}
                </NavLink>
              )}
              {base && <NavLink to={`${base}/mapa`}>Mapa powiązań</NavLink>}
              {base && (
                <NavLink to={`${base}/pytania`}>
                  Pytania do biznesu{openQuestions > 0 && <span className="count">{openQuestions}</span>}
                </NavLink>
              )}
              {base && (
                <NavLink to={`${base}/aktualizacja`}>
                  Do aktualizacji{review.data && review.data.length > 0 && <b>{review.data.length}</b>}
                </NavLink>
              )}
              {base && <NavLink to={`${base}/integracje`}>Integracje</NavLink>}
              <NavLink to={base ? `${base}/historia` : `/w/${workspaceId}/historia`}>Historia</NavLink>
              <NavLink to={`${base ?? `/w/${workspaceId}`}/zespol`}>Zespół</NavLink>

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
