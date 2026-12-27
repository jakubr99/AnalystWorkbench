import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { Link, Outlet, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { ApiError, getUserEmail, setUserEmail, type Schemas } from "../api/client";
import {
  useArtifact,
  useAiStatus,
  useArtifacts,
  useAuthInfo,
  useDevUsers,
  useMe,
  useOutboxWatcher,
  useProcesses,
  useProjectQuestions,
  useProjects,
  useProposalCount,
  useSystemInfo,
  useTeams,
} from "../api/hooks";
import { canEdit, formatDate, OPEN_QUESTION, ROLE_LABEL } from "../lib/labels";
import { useTheme, type Theme } from "../lib/theme";
import { useCtx, useMyRole } from "../lib/context";
import { ArtifactDrawer } from "./ArtifactDrawer";

/**
 * Zakładka paska sekcji; `also` — dodatkowe ścieżki, na których zakładka pozostaje zaznaczona (widoki w jej obrębie).
 */
function Tab({ to, also = [], children }: { to: string; also?: string[]; children: React.ReactNode }) {
  const loc = useLocation();
  const path = loc.pathname;
  const active = [to, ...also].some((t) => path === t || path.startsWith(`${t}/`));
  return (
    <Link to={to} className={active ? "active" : undefined} aria-current={active ? "page" : undefined}>
      {children}
    </Link>
  );
}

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
                {!current && (
                  <option value="" disabled>
                    — wybierz użytkownika —
                  </option>
                )}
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
  const ai = useAiStatus();
  return (
    <footer className="foot">
      <div className="wrap">
        <span>
          <b>Analyst Workbench</b> {info.data ? `v${info.data.version}` : ""}
          {info.data?.commit && <span className="muted"> · wersja kodu {info.data.commit}</span>}
          {info.data && <span className="muted"> · uruchomiono {formatDate(info.data.started_at)}</span>}
          {ai.data && (
            <span className="muted" title="Dostawca modelu językowego dla operacji AI (ADR-19)">
              {" "}
              · {ai.data.mode_label}
            </span>
          )}
        </span>
        <span>
          <a href="https://github.com/jakubr99/AnalystWorkbench/blob/main/CHANGELOG.md" target="_blank" rel="noreferrer">
            Co nowego
          </a>{" "}
          · <Link to="/przewodnik">Przewodnik</Link> · <a href="/docs">Dokumentacja API</a>
        </span>
      </div>
    </footer>
  );
}

const lastKey = (workspaceId: string) => `awb.lastProject.${workspaceId}`;
const read = (key: string) => {
  try {
    return localStorage.getItem(key) ?? undefined;
  } catch {
    return undefined;
  }
};
const write = (key: string, value: string) => {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* tryb prywatny — kontekst po prostu nie jest zapamiętywany */
  }
};

/** Strona dla kogoś, kto nie jest członkiem przestrzeni z adresu (administrator nie widzi treści — ADR-16). */
function NoAccess({ admin, project = false }: { admin: boolean; project?: boolean }) {
  return (
    <div className="empty" role="alert">
      {project && !admin ? (
        <>
          <p>
            <b>Nie masz dostępu do tego projektu.</b>
          </p>
          <p>Treść projektu widzą członkowie jego zespołu. Poproś lidera zespołu o dodanie albo wybierz swój projekt u góry.</p>
          <Link className="btn" to="/">
            Wróć na start
          </Link>
        </>
      ) : admin ? (
        <>
          <p>
            <b>Administrator systemu nie ma dostępu do treści przestrzeni.</b>
          </p>
          <p>Strukturę przestrzeni, projektów i procesów zmieniasz w Administracji.</p>
          <Link className="btn pri" to="/ustawienia">
            Przejdź do Administracji
          </Link>
        </>
      ) : (
        <>
          <p>Nie znaleziono zasobu albo nie masz do niego dostępu.</p>
          <Link className="btn" to="/">
            Wróć na start
          </Link>
        </>
      )}
    </div>
  );
}

/** Wybór osoby w trybie demonstracyjnym (przegląd 0.19.1, nr 6): kto jest kim, jedno kliknięcie i start. */
function ChooseUser({ users, error }: { users: Schemas["DevUserOut"][]; error?: string }) {
  const qc = useQueryClient();
  const pick = (email: string) => {
    setUserEmail(email);
    qc.clear();
    window.location.assign("/");
  };
  const withAccess = users.filter((u) => u.has_access);
  return (
    <div className="choose-user">
      <h1>Wybierz użytkownika</h1>
      <p className="lead">
        To wersja demonstracyjna bez logowania. Wybierz osobę, w której imieniu chcesz pracować — zmienisz ją w każdej chwili w menu
        użytkownika w prawym górnym rogu.
      </p>
      <ul className="small role-legend">
        <li>
          <b>Lider zespołu</b> — wszystko w projektach swojego zespołu, skład zespołu, szablony storek, zużycie AI.
        </li>
        <li>
          <b>Analityk</b> — pisze storki, przyjmuje propozycje AI, zadaje pytania do biznesu.
        </li>
        <li>
          <b>Kontrybutor</b> (np. Product Owner) — weryfikuje i zatwierdza storki; <b>czytelnik</b> tylko przegląda.
        </li>
        <li>
          <b>Administrator systemu</b> — przestrzenie, projekty, procesy i konta, bez dostępu do treści.
        </li>
      </ul>
      {error && !/nieaktywne/.test(error) && <p className="small muted">{error}</p>}
      <div className="choose-grid">
        {withAccess.map((u) => (
          <button key={u.id} className="btn choose-btn" onClick={() => pick(u.email)}>
            <b>{u.display_name.split(" — ")[0]}</b>
            {u.display_name.includes(" — ") && <span className="small muted">{u.display_name.split(" — ").slice(1).join(" — ")}</span>}
            <span className="small muted">{u.email}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

/** Tytuł karty przeglądarki: „A-01 · Rozpoczęcie wniosku — Analyst Workbench” albo „Do aktualizacji (3) — …”. */
function useDocumentTitle(parts: (string | undefined)[]) {
  const title = [...parts.filter(Boolean), "Analyst Workbench"].join(" — ");
  useEffect(() => {
    document.title = title;
  }, [title]);
}

export function Layout() {
  const { workspaceId: urlWorkspaceId, projectId: urlProjectId, processId } = useCtx();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [searchParams] = useSearchParams();
  const me = useMe();
  const isAdmin = me.data?.user.is_admin ?? false;
  // Tryb dev bez wybranej osoby albo z kontem nieaktywnym: ekran wyboru zamiast błędu „Konto jest nieaktywne”.
  const auth = useAuthInfo();
  const devMode = auth.data?.mode === "dev";
  const devUsers = useDevUsers(devMode);
  const chooseUser = devMode && me.isError && me.error instanceof ApiError && me.error.status === 403;
  const memberOfUrl = me.data?.workspaces.some((w) => w.id === urlWorkspaceId) ?? false;
  const noAccess =
    !!urlWorkspaceId && !!me.data && !memberOfUrl && !(isAdmin && /\/zespol$/.test(pathname));
  // Poza adresem (np. /ustawienia, nieznana strona) pamiętamy ostatnią przestrzeń i projekt, żeby nie gubić kontekstu.
  const rememberedWorkspace = read("awb.lastWorkspace");
  const workspaceId = noAccess
    ? undefined
    : (urlWorkspaceId ??
      (me.data?.workspaces.some((w) => w.id === rememberedWorkspace) ? rememberedWorkspace : undefined));
  const projects = useProjects(workspaceId);
  const rememberedProject = workspaceId ? read(lastKey(workspaceId)) : undefined;
  // Link do projektu, do którego osoba nie należy (ADR-32): komunikat zamiast pustego ekranu z zerami i nazwy innego projektu.
  const noProjectAccess = !noAccess && !!urlProjectId && !!projects.data && !projects.data.some((p) => p.id === urlProjectId);
  const projectId = noProjectAccess
    ? undefined
    : (urlProjectId ?? (projects.data?.some((p) => p.id === rememberedProject) ? rememberedProject : undefined));
  // ADR-34: projekt w symulacji — Jira, Confluence, Teams i AI bez prawdziwych systemów; znacznik w nagłówku.
  const simulation = projects.data?.find((p) => p.id === projectId)?.simulation ?? false;
  useEffect(() => {
    if (urlWorkspaceId && memberOfUrl) write("awb.lastWorkspace", urlWorkspaceId);
    if (urlWorkspaceId && urlProjectId && memberOfUrl && !noProjectAccess) write(lastKey(urlWorkspaceId), urlProjectId);
  }, [urlWorkspaceId, urlProjectId, memberOfUrl, noProjectAccess]);
  const processes = useProcesses(projectId);
  const review = useArtifacts(projectId, { review_required: true });
  const questions = useProjectQuestions(projectId);
  const proposalCount = useProposalCount(projectId);
  useOutboxWatcher(projectId);
  const pendingProposals = proposalCount.data ?? 0;
  const openQuestions = questions.data?.filter((q) => OPEN_QUESTION.includes(q.status)).length ?? 0;
  const role = useMyRole(workspaceId);
  // „Zużycie AI” (ADR-26): lider zespołu tego projektu albo administrator — rola w przestrzeni to maksimum ze wszystkich zespołów.
  const teams = useTeams(role === "owner" && !isAdmin);
  const leadsProject = !!projectId && !!teams.data?.some((t) => t.role === "owner" && t.projects.some((p) => p.id === projectId));
  const base = workspaceId && projectId ? `/w/${workspaceId}/p/${projectId}` : null;
  // Na stronach bez procesu w adresie (przegląd, historia) pamiętamy ostatnio oglądany proces.
  const [lastProcess, setLastProcess] = useState<string>();
  useEffect(() => {
    if (processId) setLastProcess(processId);
  }, [processId]);
  const currentProcess =
    processId ?? (processes.data?.some((p) => p.id === lastProcess) ? lastProcess : processes.data?.[0]?.id);

  const openArtifactId = searchParams.get("a") ?? undefined;
  const openArtifact = useArtifact(openArtifactId);
  const section = (() => {
    const last = pathname.split("/").filter(Boolean).pop();
    if (pathname === "/ustawienia") return "Administracja";
    if (pathname === "/przewodnik") return "Przewodnik";
    if (processId) return processes.data?.find((p) => p.id === processId)?.name;
    if (/\/zrodla\/[^/]+$/.test(pathname)) return "Źródło";
    switch (last) {
      case "biblioteka":
        return "Biblioteka";
      case "mapa":
        return "Mapa powiązań";
      case "pytania":
        return openQuestions > 0 ? `Pytania do biznesu (${openQuestions})` : "Pytania do biznesu";
      case "aktualizacja":
      case "przeglad":
        return review.data?.length ? `Do aktualizacji (${review.data.length})` : "Do aktualizacji";
      case "historia":
        return "Historia";
      case "zrodla":
        return "Źródła";
      case "propozycje":
        return pendingProposals > 0 ? `Propozycje (${pendingProposals})` : "Propozycje";
      case "zespol":
        return "Zespół";
      case "zuzycie-ai":
        return "Zużycie AI";
      case "pulpit":
        return "Pulpit";
      case "integracje":
        return "Integracje";
      case "nowa":
        return "Nowa storka";
      case "edycja":
        return "Edycja storki";
    }
  })();
  // Wąskie okno: menu zakładek przewija się w bok — pokazujemy aktywną zakładkę, żeby było wiadomo, gdzie się jest.
  useEffect(() => {
    document.querySelector("nav.tabs a.active")?.scrollIntoView({ inline: "center", block: "nearest" });
  }, [pathname]);
  useDocumentTitle([openArtifact.data ? `${openArtifact.data.key} · ${openArtifact.data.title}` : undefined, section]);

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
                        {p.simulation ? " (symulacja)" : ""}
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
          {simulation && (
            <details className="sim-banner">
              {/* Jeden wiersz (usprawnienie z przeklikania 0.19.1); szczegóły po rozwinięciu. */}
              <summary>
                <b>Tryb symulacji</b> Jira, Confluence, Teams i operacje AI działają na danych symulowanych
              </summary>
              <p>
                Ten projekt nie łączy się z prawdziwymi systemami (ADR-34). Zmiany w aplikacji są prawdziwe, ale nic nie
                trafia do zewnętrznych systemów ani do modelu językowego.
              </p>
            </details>
          )}
          {workspaceId && (
            <nav className="tabs" aria-label="Sekcje">
              {/* Trzy grupy (iteracja 13, ADR-29): praca codzienna, AI, projekt. Etykiety grup nie są klikalne. */}
              <span className="tab-group" aria-hidden="true">
                Praca
              </span>
              {base && currentProcess && <Tab to={`${base}/proc/${currentProcess}`}>Proces</Tab>}
              {base && (
                <Tab to={`${base}/pytania`}>
                  Pytania{openQuestions > 0 && <b>{openQuestions}</b>}
                </Tab>
              )}
              {base && (
                <Tab to={`${base}/aktualizacja`}>
                  Do aktualizacji{review.data && review.data.length > 0 && <b>{review.data.length}</b>}
                </Tab>
              )}
              {base && <Tab to={`${base}/integracje`}>Integracje</Tab>}
              {base && (
                <>
                  <span className="tab-sep" aria-hidden="true" />
                  <span className="tab-group" aria-hidden="true">
                    AI
                  </span>
                  <Tab to={`${base}/zrodla`} also={[`${base}/propozycje`]}>
                    Źródła i propozycje{pendingProposals > 0 && <b>{pendingProposals}</b>}
                  </Tab>
                </>
              )}
              {base && (leadsProject || isAdmin) && <Tab to={`${base}/zuzycie-ai`}>Zużycie AI</Tab>}
              <span className="tab-sep" aria-hidden="true" />
              <span className="tab-group" aria-hidden="true">
                Projekt
              </span>
              {base && (
                <Tab to={`${base}/biblioteka`} also={[`${base}/mapa`]}>
                  Biblioteka
                </Tab>
              )}
              {base && canEdit(role) && <Tab to={`${base}/pulpit`}>Pulpit</Tab>}
              <Tab to={`${base ?? `/w/${workspaceId}`}/zespol`}>Zespół</Tab>
              <Tab to={base ? `${base}/historia` : `/w/${workspaceId}/historia`}>Historia</Tab>
            </nav>
          )}
        </div>
      </header>
      <main className="wrap">
        {chooseUser ? (
          <ChooseUser users={devUsers.data ?? []} error={me.error?.message} />
        ) : noAccess ? (
          <NoAccess admin={isAdmin} />
        ) : noProjectAccess ? (
          <NoAccess admin={isAdmin} project />
        ) : (
          <Outlet context={{ currentProcess }} />
        )}
      </main>
      <Footer />
      <ArtifactDrawer />
    </>
  );
}
