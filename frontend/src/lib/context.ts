import { matchPath, useLocation } from "react-router-dom";
import type { Member } from "../api/client";
import { useMe } from "../api/hooks";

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

export function useMyRole(workspaceId?: string) {
  const me = useMe();
  return me.data?.workspaces.find((w) => w.id === workspaceId)?.role ?? null;
}

export function ownerInitial(members: Member[] | undefined, ownerId?: string | null) {
  const m = members?.find((x) => x.user.id === ownerId);
  if (!m) return null;
  const name = m.user.display_name;
  const letter = /Analityk ([A-Z])\b/.exec(name)?.[1] ?? name.trim()[0]?.toUpperCase();
  return { letter, name };
}
