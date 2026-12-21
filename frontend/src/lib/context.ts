import { matchPath, useLocation } from "react-router-dom";
import type { Member } from "../api/client";
import { useMe, useProjects } from "../api/hooks";

/** Kontekst z adresu: przestrzeń / projekt / proces (działa niezależnie od zagnieżdżenia tras). */
export function useCtx() {
  const { pathname } = useLocation();
  const m =
    matchPath("/w/:workspaceId/p/:projectId/proc/:processId", pathname) ??
    matchPath("/w/:workspaceId/p/:projectId/*", pathname) ??
    matchPath("/w/:workspaceId/p/:projectId", pathname) ??
    matchPath("/w/:workspaceId/*", pathname) ??
    matchPath("/w/:workspaceId", pathname);
  const p = (m?.params ?? {}) as { workspaceId?: string; projectId?: string; processId?: string };
  return p;
}

/**
 * Rola bieżącej osoby (ADR-32): w projekcie — rola w zespole projektu (`my_role`), dla elementów wspólnych przestrzeni
 * (`projectId === null`) — rola w przestrzeni. Bez `projectId` bierzemy projekt z adresu.
 */
export function useMyRole(workspaceId?: string, projectId?: string | null) {
  const me = useMe();
  const ctx = useCtx();
  const projects = useProjects(workspaceId);
  const pid = projectId === undefined ? ctx.projectId : projectId;
  if (pid) return projects.data?.find((p) => p.id === pid)?.my_role ?? null;
  return me.data?.workspaces.find((w) => w.id === workspaceId)?.role ?? null;
}

/** Osoba do znaczka: litera, nazwa i stały kolor (z identyfikatora). */
export function person(members: Member[] | undefined, userId?: string | null) {
  const m = members?.find((x) => x.user.id === userId);
  if (!m || !userId) return null;
  const name = m.user.display_name;
  const letter = /Analityk ([A-Z])\b/.exec(name)?.[1] ?? name.trim()[0]?.toUpperCase() ?? "?";
  let h = 0;
  for (const ch of userId) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return { letter, name, color: `var(--p${h % 6})` };
}
