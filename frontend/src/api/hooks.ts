import { useEffect, useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError, unwrap, type Artifact, type Schemas } from "./client";

const on = (id: string | undefined) => Boolean(id);

export const useAuthInfo = () =>
  useQuery({ queryKey: ["auth-info"], queryFn: () => unwrap(api.GET("/api/v1/auth/info")), staleTime: Infinity });

export const useDevUsers = (enabled: boolean) =>
  useQuery({ queryKey: ["dev-users"], queryFn: () => unwrap(api.GET("/api/v1/auth/dev-users")), enabled });

export const useMe = () => useQuery({ queryKey: ["me"], queryFn: () => unwrap(api.GET("/api/v1/me")) });

export const useProjects = (workspaceId?: string) =>
  useQuery({
    queryKey: ["projects", workspaceId],
    enabled: on(workspaceId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/workspaces/{workspace_id}/projects", { params: { path: { workspace_id: workspaceId! } } })),
  });

/** Osoby przestrzeni; z `projectId` — zespół projektu z rolami w projekcie (ADR-32), np. do wyboru właściciela storki. */
export const useMembers = (workspaceId?: string, projectId?: string | null) =>
  useQuery({
    queryKey: ["members", workspaceId, projectId ?? null],
    enabled: on(workspaceId),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/workspaces/{workspace_id}/members", {
          params: { path: { workspace_id: workspaceId! }, query: projectId ? { project_id: projectId } : {} },
        }),
      ),
  });

export const useProcesses = (projectId?: string) =>
  useQuery({
    queryKey: ["processes", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/processes", { params: { path: { project_id: projectId! } } })),
  });

/** Katalog użytkowników — wybór lidera i członków zespołu (ADR-18). */
export const useUsers = (enabled = true) =>
  useQuery({ queryKey: ["users"], enabled, queryFn: () => unwrap(api.GET("/api/v1/users")) });

/** Zespoły: administrator widzi wszystkie, pozostali swoje (ADR-18). */
export const useTeams = (enabled = true) =>
  useQuery({ queryKey: ["teams"], enabled, queryFn: () => unwrap(api.GET("/api/v1/teams")) });

export type ArtifactQuery = {
  review_required?: boolean;
  type?: Schemas["ArtifactType"][];
  category?: string;
  q?: string;
  sprint_id?: string;
};

export const useSystemInfo = () =>
  useQuery({ queryKey: ["system"], queryFn: () => unwrap(api.GET("/api/v1/system")), staleTime: Infinity });

/** Klucz nowego artefaktu nadaje serwer (ten sam algorytm co przy przyjęciu propozycji). */
export const useNextKey = (projectId?: string, type: Schemas["ArtifactType"] = "story", ownerId?: string) =>
  useQuery({
    queryKey: ["next-key", projectId, type, ownerId ?? null],
    enabled: on(projectId),
    gcTime: 0,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/projects/{project_id}/artifacts/next-key", {
          params: { path: { project_id: projectId! }, query: { type, owner_id: ownerId || undefined } },
        }),
      ),
  });

export const useCategories = (projectId?: string) =>
  useQuery({
    queryKey: ["categories", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/categories", { params: { path: { project_id: projectId! } } })),
  });

export const useArtifactHistory = (id: string | undefined, actions: string[], limit: number) =>
  useQuery({
    queryKey: ["history", id, actions, limit],
    enabled: on(id),
    placeholderData: (prev) => prev,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/artifacts/{artifact_id}/history", {
          params: { path: { artifact_id: id! }, query: { limit, ...(actions.length ? { action: actions } : {}) } },
        }),
      ),
  });

export const useStatusOptions = (id?: string) =>
  useQuery({
    queryKey: ["status-options", id],
    enabled: on(id),
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/status-options", { params: { path: { artifact_id: id! } } })),
  });

export const useQuestions = (id?: string) =>
  useQuery({
    queryKey: ["questions", id],
    enabled: on(id),
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/questions", { params: { path: { artifact_id: id! } } })),
  });

export const useProjectQuestions = (projectId?: string) =>
  useQuery({
    queryKey: ["project-questions", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/questions", { params: { path: { project_id: projectId! } } })),
  });

export const useAddressees = () =>
  useQuery({
    queryKey: ["addressees"],
    staleTime: Infinity,
    queryFn: () => unwrap(api.GET("/api/v1/dictionaries/question-addressees")),
  });

export const useArtifactGraph = (id: string | undefined, depth: number) =>
  useQuery({
    queryKey: ["graph", id, depth],
    enabled: on(id),
    placeholderData: (prev) => prev,
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/graph", { params: { path: { artifact_id: id! }, query: { depth } } })),
  });

export const useProjectGraph = (projectId?: string) =>
  useQuery({
    queryKey: ["graph", "project", projectId],
    enabled: on(projectId),
    queryFn: () => unwrap(api.GET("/api/v1/projects/{project_id}/graph", { params: { path: { project_id: projectId! } } })),
  });

export const useReuseCandidates = (projectId?: string) =>
  useQuery({
    queryKey: ["reuse", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/reuse-candidates", { params: { path: { project_id: projectId! } } })),
  });

export const useDismissals = (projectId?: string) =>
  useQuery({
    queryKey: ["reuse", "dismissed", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/reuse-dismissals", { params: { path: { project_id: projectId! } } })),
  });

export const useAdminWorkspaces = (enabled: boolean, includeArchived = false) =>
  useQuery({
    queryKey: ["admin-workspaces", includeArchived],
    enabled,
    queryFn: () => unwrap(api.GET("/api/v1/admin/workspaces", { params: { query: { include_archived: includeArchived } } })),
  });

export const useNotes = (id?: string) =>
  useQuery({
    queryKey: ["notes", id],
    enabled: on(id),
    queryFn: () => unwrap(api.GET("/api/v1/artifacts/{artifact_id}/notes", { params: { path: { artifact_id: id! } } })),
  });

/** Powody „Do aktualizacji” (co zmieniło się w elementach, od których zależą storki); klucz pod „artifacts” — odświeża się razem z nimi. */
export const useReviewReasons = (projectId?: string) =>
  useQuery({
    queryKey: ["artifacts", projectId, "review-reasons"],
    enabled: on(projectId),
    queryFn: () => unwrap(api.GET("/api/v1/projects/{project_id}/review-reasons", { params: { path: { project_id: projectId! } } })),
  });

export const useArtifacts = (projectId?: string, query: ArtifactQuery = {}) =>
  useQuery({
    queryKey: ["artifacts", projectId, query],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/projects/{project_id}/artifacts", {
          params: { path: { project_id: projectId! }, query: { limit: 200, include_workspace: true, ...query } },
        }),
      ),
  });

export const useArtifact = (id?: string) =>
  useQuery({
    queryKey: ["artifact", id],
    enabled: on(id),
    queryFn: () => unwrap(api.GET("/api/v1/artifacts/{artifact_id}", { params: { path: { artifact_id: id! } } })),
  });

export const useRelations = (id?: string) =>
  useQuery({
    queryKey: ["relations", id],
    enabled: on(id),
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/relations", { params: { path: { artifact_id: id! } } })),
  });

export const useVersions = (id?: string) =>
  useQuery({
    queryKey: ["versions", id],
    enabled: on(id),
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/versions", { params: { path: { artifact_id: id! } } })),
  });

export const useImpact = (id?: string, depth = 3) =>
  useQuery({
    queryKey: ["impact", id, depth],
    enabled: on(id),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/artifacts/{artifact_id}/impact", {
          params: { path: { artifact_id: id! }, query: { depth } },
        }),
      ),
  });

export type AuditFilters = {
  origin?: Schemas["Origin"];
  actorId?: string;
  q?: string;
  since?: string; // ISO
  until?: string; // ISO
  projectId?: string; // tylko wpisy projektu i elementów wspólnych
};

export const useAudit = (workspaceId: string | undefined, actions: string[], limit: number, filters: AuditFilters = {}) =>
  useQuery({
    queryKey: ["audit", workspaceId, actions, limit, filters],
    enabled: on(workspaceId),
    placeholderData: (prev) => prev,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/workspaces/{workspace_id}/audit", {
          params: {
            path: { workspace_id: workspaceId! },
            query: {
              limit,
              ...(actions.length ? { action: actions } : {}),
              ...(filters.origin ? { actor_type: [filters.origin] } : {}),
              ...(filters.actorId ? { actor_id: filters.actorId } : {}),
              ...(filters.q ? { q: filters.q } : {}),
              ...(filters.since ? { since: filters.since } : {}),
              ...(filters.until ? { until: filters.until } : {}),
              ...(filters.projectId ? { project_id: filters.projectId } : {}),
            },
          },
        }),
      ),
  });

/** Po każdej zmianie odświeżamy wszystko, co mogło się zmienić (flagi przeglądu, relacje, historia). */
function useRefresh() {
  const qc = useQueryClient();
  return () =>
    Promise.all(
      ["artifacts", "next-key", "artifact", "relations", "versions", "impact", "audit", "history", "notes", "categories", "questions", "status-options", "project-questions", "graph", "reuse", "integration-links", "integration-items", "sources", "source", "proposals", "proposal-count", "provenance", "ai-operation", "story-templates", "story-check", "sprints", "dashboard", "integration-outbox", "story-assist", "change-notice"].map((k) =>
        qc.invalidateQueries({ queryKey: [k] }),
      ),
    );
}

export function useUpdateArtifact(id: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["ArtifactUpdate"]) =>
      unwrap(api.PATCH("/api/v1/artifacts/{artifact_id}", { params: { path: { artifact_id: id } }, body })),
    onSuccess: refresh,
  });
}

export function useReviewArtifact(id: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (note: string | null) =>
      unwrap(api.POST("/api/v1/artifacts/{artifact_id}/review", { params: { path: { artifact_id: id } }, body: { note } })),
    onSuccess: refresh,
  });
}

/** Zbiorcze potwierdzenie aktualności: po kolei, każde jako osobny wpis w historii. Zwraca liczbę potwierdzonych. */
export function useReviewMany() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: async ({ ids, note }: { ids: string[]; note: string | null }) => {
      let done = 0;
      for (const id of ids) {
        await unwrap(
          api.POST("/api/v1/artifacts/{artifact_id}/review", { params: { path: { artifact_id: id } }, body: { note } }),
        );
        done++;
      }
      return done;
    },
    onSettled: refresh,
  });
}

export function useCreateArtifact(projectId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["ArtifactCreate"]): Promise<Artifact> =>
      unwrap(api.POST("/api/v1/projects/{project_id}/artifacts", { params: { path: { project_id: projectId } }, body })),
    onSuccess: refresh,
  });
}

export function useCreateWorkspaceArtifact(workspaceId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["ArtifactCreate"]): Promise<Artifact> =>
      unwrap(
        api.POST("/api/v1/workspaces/{workspace_id}/artifacts", { params: { path: { workspace_id: workspaceId } }, body }),
      ),
    onSuccess: refresh,
  });
}

export function useAddNote(id: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (text: string) =>
      unwrap(api.POST("/api/v1/artifacts/{artifact_id}/notes", { params: { path: { artifact_id: id } }, body: { text } })),
    onSuccess: refresh,
  });
}

export function useCreateRelation() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["RelationCreate"]) => unwrap(api.POST("/api/v1/relations", { body })),
    onSuccess: refresh,
  });
}

export function useDeleteRelation() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (relationId: string) =>
      unwrap(api.DELETE("/api/v1/relations/{relation_id}", { params: { path: { relation_id: relationId } } })),
    onSuccess: refresh,
  });
}

/** Zmiana zakresu elementu biblioteki: projekt ↔ cała przestrzeń (ADR-32). Opcje z powodem, gdy niedostępne. */
export const useScopeOptions = (artifactId: string, enabled: boolean) =>
  useQuery({
    queryKey: ["scope-options", artifactId],
    enabled,
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/scope-options", { params: { path: { artifact_id: artifactId } } })),
  });

export function useChangeScope(artifactId: string) {
  const refresh = useRefresh();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (projectId: string | null) =>
      unwrap(
        api.POST("/api/v1/artifacts/{artifact_id}/scope", {
          params: { path: { artifact_id: artifactId } },
          body: { project_id: projectId },
        }),
      ),
    onSuccess: () => Promise.all([refresh(), qc.invalidateQueries({ queryKey: ["scope-options"] })]),
  });
}

export function useExtractRule(storyId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["ExtractRuleIn"]): Promise<Artifact> =>
      unwrap(api.POST("/api/v1/artifacts/{artifact_id}/extract-rule", { params: { path: { artifact_id: storyId } }, body })),
    onSuccess: refresh,
  });
}

export function useChangeStatus(id: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["StatusChange"]): Promise<Artifact> =>
      unwrap(api.POST("/api/v1/artifacts/{artifact_id}/status", { params: { path: { artifact_id: id } }, body })),
    onSuccess: refresh,
  });
}

export function useCreateQuestion(storyId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["QuestionCreate"]) =>
      unwrap(api.POST("/api/v1/artifacts/{artifact_id}/questions", { params: { path: { artifact_id: storyId } }, body })),
    onSuccess: refresh,
  });
}

export function useUpdateQuestion() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ id, ...body }: Schemas["QuestionUpdate"] & { id: string }) =>
      unwrap(api.PATCH("/api/v1/questions/{question_id}", { params: { path: { question_id: id } }, body })),
    onSuccess: refresh,
  });
}

export function useAddQuestionEntry() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ id, ...body }: Schemas["QuestionEntryCreate"] & { id: string }) =>
      unwrap(api.POST("/api/v1/questions/{question_id}/entries", { params: { path: { question_id: id } }, body })),
    onSuccess: refresh,
  });
}

/** Wgrywa grafikę do magazynu plików przestrzeni; zwraca adres do wstawienia w treść. */
export async function uploadImage(workspaceId: string, file: File): Promise<string> {
  const form = new FormData();
  form.append("file", file);
  const res = await unwrap(
    api.POST("/api/v1/workspaces/{workspace_id}/files", {
      params: { path: { workspace_id: workspaceId } },
      body: form as unknown as { file: string },
      bodySerializer: (b) => b as unknown as FormData,
    }),
  );
  return res.url;
}

/**
 * Odrzucenie i przywrócenie sugestii aktualizują listy od razu w pamięci podręcznej, a pełne odświeżenie idzie w tle.
 * Wcześniej mutacja czekała na ponowne pobranie wszystkich list: przycisk był wyszarzony tak długo, a jeśli odpowiedź
 * przyszła ze stanem sprzed zapisu, odrzucona sugestia zostawała na ekranie z otwartym formularzem (uwaga 47).
 */
export function useDismissCandidate(projectId: string) {
  const qc = useQueryClient();
  const refresh = useRefresh();
  const drop = (fingerprint: string) =>
    qc.setQueryData<Schemas["ReuseCandidateOut"][]>(["reuse", projectId], (old) =>
      old?.filter((c) => c.fingerprint !== fingerprint),
    );
  return useMutation({
    mutationFn: (body: Schemas["ReuseDismiss"]) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/reuse-candidates/dismiss", { params: { path: { project_id: projectId } }, body }),
      ),
    onSuccess: (dismissal, body) => {
      drop(body.fingerprint);
      qc.setQueryData<Schemas["ReuseDismissalOut"][]>(["reuse", "dismissed", projectId], (old) => [
        dismissal,
        ...(old ?? []).filter((d) => d.id !== dismissal.id),
      ]);
      void refresh();
    },
    onError: (error, body) => {
      // 404: sugestii już nie ma (np. odrzucona w innej karcie) — usuń ją z ekranu i pobierz listy od nowa
      if (error instanceof ApiError && error.status === 404) {
        drop(body.fingerprint);
        void refresh();
      }
    },
  });
}

export function useRestoreDismissal(projectId?: string) {
  const qc = useQueryClient();
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (id: string) =>
      unwrap(api.DELETE("/api/v1/reuse-dismissals/{dismissal_id}", { params: { path: { dismissal_id: id } } })),
    onSuccess: (_data, id) => {
      qc.setQueryData<Schemas["ReuseDismissalOut"][]>(["reuse", "dismissed", projectId], (old) =>
        old?.filter((d) => d.id !== id),
      );
      void refresh();
    },
  });
}

/** Administracja i zespół: po każdej zmianie odświeżamy strukturę, członków i listę przestrzeni użytkownika. */
function useRefreshStructure() {
  const qc = useQueryClient();
  return () =>
    Promise.all(
      ["admin-workspaces", "admin-users", "members", "me", "projects", "processes", "audit", "teams", "users", "dev-users"].map((k) => qc.invalidateQueries({ queryKey: [k] })),
    );
}

export function useAdminCreateWorkspace() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: (body: Schemas["WorkspaceCreate"]) => unwrap(api.POST("/api/v1/workspaces", { body })),
    onSuccess: refresh,
  });
}

export function useAdminUpdateWorkspace() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ workspaceId, ...body }: Schemas["WorkspaceUpdate"] & { workspaceId: string }) =>
      unwrap(api.PATCH("/api/v1/workspaces/{workspace_id}", { params: { path: { workspace_id: workspaceId } }, body })),
    onSuccess: refresh,
  });
}

/** Lider procesu (ADR-17/18/28): administrator lub lider zespołu wybiera go spośród zespołu projektu. */
export function useSetProcessLead() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ processId, ...body }: Schemas["ProcessLeadSet"] & { processId: string }) =>
      unwrap(api.PUT("/api/v1/processes/{process_id}/lead", { params: { path: { process_id: processId } }, body })),
    onSuccess: refresh,
  });
}

export function useAdminCreateProject() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ workspaceId, ...body }: Schemas["ProjectCreate"] & { workspaceId: string }) =>
      unwrap(api.POST("/api/v1/workspaces/{workspace_id}/projects", { params: { path: { workspace_id: workspaceId } }, body })),
    onSuccess: refresh,
  });
}

export function useAdminCreateProcess() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ projectId, ...body }: Schemas["ProcessCreate"] & { projectId: string }) =>
      unwrap(api.POST("/api/v1/projects/{project_id}/processes", { params: { path: { project_id: projectId } }, body })),
    onSuccess: refresh,
  });
}

export function useAdminUpdateProcess() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ processId, ...body }: Schemas["ProcessUpdate"] & { processId: string }) =>
      unwrap(api.PATCH("/api/v1/processes/{process_id}", { params: { path: { process_id: processId } }, body })),
    onSuccess: refresh,
  });
}

export function useAdminAddStep() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ processId, ...body }: Schemas["StepCreate"] & { processId: string }) =>
      unwrap(api.POST("/api/v1/processes/{process_id}/steps", { params: { path: { process_id: processId } }, body })),
    onSuccess: refresh,
  });
}

export function useAdminUpdateStep() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ stepId, ...body }: Schemas["StepUpdate"] & { stepId: string }) =>
      unwrap(api.PATCH("/api/v1/steps/{step_id}", { params: { path: { step_id: stepId } }, body })),
    onSuccess: refresh,
  });
}

/** Panel „Użytkownicy” administratora (ADR-32): katalog osób do wyboru w zespołach. */
export const useAdminUsers = (enabled = true) =>
  useQuery({ queryKey: ["admin-users"], enabled, queryFn: () => unwrap(api.GET("/api/v1/admin/users")) });

export function useAdminCreateUser() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: (body: Schemas["AdminUserCreate"]) => unwrap(api.POST("/api/v1/admin/users", { body })),
    onSuccess: refresh,
  });
}

export function useAdminUpdateUser() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ userId, ...body }: Schemas["AdminUserUpdate"] & { userId: string }) =>
      unwrap(api.PATCH("/api/v1/admin/users/{user_id}", { params: { path: { user_id: userId } }, body })),
    onSuccess: refresh,
  });
}

export function useAdminUserState() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ userId, action }: { userId: string; action: "deactivate" | "activate" | "delete" }) => {
      const path = { params: { path: { user_id: userId } } };
      if (action === "delete") return unwrap(api.DELETE("/api/v1/admin/users/{user_id}", path));
      return action === "deactivate"
        ? unwrap(api.POST("/api/v1/admin/users/{user_id}/deactivate", path))
        : unwrap(api.POST("/api/v1/admin/users/{user_id}/activate", path));
    },
    onSuccess: refresh,
  });
}

export function useCreateTeam() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: (body: Schemas["TeamCreate"]) => unwrap(api.POST("/api/v1/teams", { body })),
    onSuccess: refresh,
  });
}

export function useRenameTeam() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ teamId, ...body }: Schemas["TeamUpdate"] & { teamId: string }) =>
      unwrap(api.PATCH("/api/v1/teams/{team_id}", { params: { path: { team_id: teamId } }, body })),
    onSuccess: refresh,
  });
}

export function useDeleteTeam() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: (teamId: string) => unwrap(api.DELETE("/api/v1/teams/{team_id}", { params: { path: { team_id: teamId } } })),
    onSuccess: refresh,
  });
}

export function useSetMember(teamId: string) {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: (body: Schemas["MemberAdd"]) =>
      unwrap(api.PUT("/api/v1/teams/{team_id}/members", { params: { path: { team_id: teamId } }, body })),
    onSuccess: refresh,
  });
}

export function useRemoveMember(teamId: string) {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: (userId: string) =>
      unwrap(
        api.DELETE("/api/v1/teams/{team_id}/members/{user_id}", {
          params: { path: { team_id: teamId, user_id: userId } },
        }),
      ),
    onSuccess: refresh,
  });
}

export function useAdminUpdateProject() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: ({ projectId, ...body }: Schemas["ProjectUpdate"] & { projectId: string }) =>
      unwrap(api.PATCH("/api/v1/projects/{project_id}", { params: { path: { project_id: projectId } }, body })),
    onSuccess: refresh,
  });
}

/** Usunięcie kroku (administrator lub lider procesu); krok z przypiętymi elementami — błąd 409. */
export function useDeleteStep() {
  const refresh = useRefreshStructure();
  return useMutation({
    mutationFn: (stepId: string) => unwrap(api.DELETE("/api/v1/steps/{step_id}", { params: { path: { step_id: stepId } } })),
    onSuccess: refresh,
  });
}

type StructureKind = Schemas["DeletionPreview"]["kind"];

/** Co zniknie przy trwałym usunięciu (ADR-35) — pobierane na żądanie, tuż przed oknem potwierdzenia. */
export const fetchDeletionPreview = (kind: StructureKind, id: string) =>
  kind === "workspace"
    ? unwrap(api.GET("/api/v1/admin/workspaces/{workspace_id}/deletion", { params: { path: { workspace_id: id } } }))
    : kind === "project"
      ? unwrap(api.GET("/api/v1/admin/projects/{project_id}/deletion", { params: { path: { project_id: id } } }))
      : unwrap(api.GET("/api/v1/admin/processes/{process_id}/deletion", { params: { path: { process_id: id } } }));

/** Trwałe usunięcie przestrzeni, projektu albo procesu (administrator, ADR-35); `confirm` — wpisana nazwa. */
export function useAdminDeleteStructure() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ kind, id, confirm }: { kind: StructureKind; id: string; confirm: string }) => {
      const query = { confirm };
      if (kind === "workspace")
        return unwrap(api.DELETE("/api/v1/workspaces/{workspace_id}", { params: { path: { workspace_id: id }, query } }));
      if (kind === "project")
        return unwrap(api.DELETE("/api/v1/projects/{project_id}", { params: { path: { project_id: id }, query } }));
      return unwrap(api.DELETE("/api/v1/processes/{process_id}", { params: { path: { process_id: id }, query } }));
    },
    // Usunięcie dotyka prawie każdej listy (storki, biblioteka, powiązania, zużycie AI) — odświeżamy wszystko.
    onSuccess: () => qc.invalidateQueries(),
  });
}

export const useAdminDeletions = () =>
  useQuery({ queryKey: ["admin-deletions"], queryFn: () => unwrap(api.GET("/api/v1/admin/deletions")) });

// ---------------------------------------------------------------- integracje (ADR-21, symulacja)

type System = Schemas["IntegrationSystem"];

export const useIntegrations = (projectId?: string) =>
  useQuery({
    queryKey: ["integrations", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/integrations", { params: { path: { project_id: projectId! } } })),
  });

export const useExternalItems = (projectId: string | undefined, system: System) =>
  useQuery({
    queryKey: ["integration-items", projectId, system],
    enabled: on(projectId),
    retry: false,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/projects/{project_id}/integrations/{system}/items", {
          params: { path: { project_id: projectId!, system } },
        }),
      ),
  });

export const useExternalItem = (projectId: string | undefined, system: System, externalId?: string) =>
  useQuery({
    queryKey: ["integration-items", projectId, system, externalId],
    enabled: on(projectId) && on(externalId),
    retry: false,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/projects/{project_id}/integrations/{system}/items/{external_id}", {
          params: { path: { project_id: projectId!, system, external_id: externalId! } },
        }),
      ),
  });

/** Powiązanie z zadaniem w kolejce zmienia się samo (wątek roboczy) — odświeżamy co 2 s, dopóki zadanie czeka. */
const waitingJob = (links?: Schemas["ExternalLinkOut"][]) =>
  links?.some((l) => l.pending_job?.status === "queued") ? 2000 : false;

export const useIntegrationLinks = (projectId?: string) =>
  useQuery({
    queryKey: ["integration-links", "project", projectId],
    enabled: on(projectId),
    retry: false,
    refetchInterval: (q) => waitingJob(q.state.data),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/integrations/links", { params: { path: { project_id: projectId! } } })),
  });

export const useArtifactIntegrations = (id?: string) =>
  useQuery({
    queryKey: ["integration-links", "artifact", id],
    enabled: on(id),
    retry: false,
    refetchInterval: (q) => waitingJob(q.state.data),
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/integrations", { params: { path: { artifact_id: id! } } })),
  });

function useIntegrationRefresh() {
  const qc = useQueryClient();
  const refresh = useRefresh();
  return () => Promise.all([refresh(), qc.invalidateQueries({ queryKey: ["integrations"] })]);
}

/** „Wyślij do Jiry” (ADR-30): zadanie trafia do kolejki wysyłki, wysyła je wątek roboczy. */
export function useSendToJira(artifactId: string) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: (force: boolean = false) =>
      unwrap(
        api.POST("/api/v1/artifacts/{artifact_id}/integrations/jira/send", {
          params: { path: { artifact_id: artifactId } },
          body: { force },
        }),
      ),
    onSuccess: refresh,
  });
}

export function useSendLink() {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: ({ id, force = false }: { id: string; force?: boolean }) =>
      unwrap(api.POST("/api/v1/integrations/links/{link_id}/send", { params: { path: { link_id: id } }, body: { force } })),
    onSuccess: refresh,
  });
}

export function useUnlink() {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: (id: string) => unwrap(api.DELETE("/api/v1/integrations/links/{link_id}", { params: { path: { link_id: id } } })),
    onSuccess: refresh,
  });
}

export function useLinkItem(projectId: string, system: System) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: ({ externalId, artifactId }: { externalId: string; artifactId: string }) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/integrations/{system}/items/{external_id}/link", {
          params: { path: { project_id: projectId, system, external_id: externalId } },
          body: { artifact_id: artifactId },
        }),
      ),
    onSuccess: refresh,
  });
}

/** „Opublikuj w Confluence”: co i gdzie (uwaga 122) — przez kolejkę wysyłki. */
export function usePublish(projectId: string) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: (body: Schemas["PublicationIn"]) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/integrations/confluence/publications", {
          params: { path: { project_id: projectId } },
          body,
        }),
      ),
    onSuccess: refresh,
  });
}

/** Kolejka wysyłki projektu. Dopóki coś czeka „w kolejce”, odpytujemy co 2 s, a między próbami ponowienia co 10 s. */
export const useOutbox = (projectId?: string) =>
  useQuery({
    queryKey: ["integration-outbox", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/integrations/outbox", { params: { path: { project_id: projectId! } } })),
    refetchInterval: (q) => {
      const jobs = q.state.data;
      if (jobs?.some((j) => j.status === "queued")) return 2000;
      return jobs?.some((j) => j.status === "retrying") ? 10_000 : false;
    },
  });

/**
 * Wątek roboczy wysyła zadania poza oknem przeglądarki: gdy stan zadania się zmieni (wysłane → nowe powiązanie, status
 * storki), odświeżamy powiązania, artefakty i historię. Wywoływane raz, w układzie strony — działa także po zamknięciu
 * panelu storki, z którego zlecono wysyłkę.
 */
export function useOutboxWatcher(projectId?: string) {
  const refresh = useRefresh();
  const { data } = useOutbox(projectId);
  // Pełne odświeżenie tylko przy zmianie względem już wczytanej kolejki tego projektu, nie przy pierwszym wczytaniu.
  const signature = data ? data.map((j) => `${j.id}:${j.status}:${j.attempts}`).join("|") : null;
  const last = useRef<{ projectId?: string; signature: string } | null>(null);
  useEffect(() => {
    if (signature === null) return;
    if (last.current && last.current.projectId === projectId && last.current.signature !== signature) void refresh();
    last.current = { projectId, signature };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId, signature]);
}

export function useRetryJob() {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: (id: string) => unwrap(api.POST("/api/v1/integrations/outbox/{job_id}/retry", { params: { path: { job_id: id } } })),
    onSuccess: refresh,
  });
}

/** „Pobierz z Jiry” — zgłoszenia jako propozycje storek w skrzynce. */
export function useFetchJira(projectId: string) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: (issueTypes?: string[]) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/integrations/jira/fetch", {
          params: { path: { project_id: projectId } },
          body: { issue_types: issueTypes ?? null },
        }),
      ),
    onSuccess: refresh,
  });
}

/** „Sprawdź zmiany w Jirze i Confluence” — propozycje aktualizacji i konflikty w skrzynce. */
export function useCheckChanges(projectId: string) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: () =>
      unwrap(api.POST("/api/v1/projects/{project_id}/integrations/check", { params: { path: { project_id: projectId } } })),
    onSuccess: refresh,
  });
}

export const useIntegrationSettings = (projectId?: string) =>
  useQuery({
    queryKey: ["integration-settings", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/integrations/settings", { params: { path: { project_id: projectId! } } })),
  });

export function useSaveIntegrationSettings(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["IntegrationSettingsIn"]) =>
      unwrap(
        api.PUT("/api/v1/projects/{project_id}/integrations/settings", { params: { path: { project_id: projectId } }, body }),
      ),
    onSuccess: (data) => {
      qc.setQueryData(["integration-settings", projectId], data);
      return qc.invalidateQueries({ queryKey: ["audit"] });
    },
  });
}

/** Tryb integracji projektu: symulacja albo Atlassian Cloud (ADR-31) — zmienia administrator systemu. */
export function useSetIntegrationMode(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (mode: Schemas["IntegrationModeIn"]["mode"]) =>
      unwrap(
        api.PUT("/api/v1/projects/{project_id}/integrations/mode", { params: { path: { project_id: projectId } }, body: { mode } }),
      ),
    onSuccess: (data) => {
      qc.setQueryData(["integration-settings", projectId], data);
      return Promise.all([
        qc.invalidateQueries({ queryKey: ["integrations", projectId] }),
        qc.invalidateQueries({ queryKey: ["integration-items", projectId] }),
        qc.invalidateQueries({ queryKey: ["integration-links"] }),
        qc.invalidateQueries({ queryKey: ["confluence-spaces", projectId] }),
        qc.invalidateQueries({ queryKey: ["confluence-pages", projectId] }),
        qc.invalidateQueries({ queryKey: ["projects"] }), // znacznik „Tryb symulacji” w nagłówku (ADR-34)
        qc.invalidateQueries({ queryKey: ["ai-usage-today"] }),
        qc.invalidateQueries({ queryKey: ["audit"] }),
      ]);
    },
  });
}

/** „Sprawdź połączenie” (A-6): lista kontrolna po polsku. */
export function useCheckConnection(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () =>
      unwrap(api.POST("/api/v1/projects/{project_id}/integrations/check-connection", { params: { path: { project_id: projectId } } })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["audit"] }),
  });
}

export const useConfluenceSpaces = (projectId?: string, enabled = true) =>
  useQuery({
    queryKey: ["confluence-spaces", projectId],
    enabled: on(projectId) && enabled,
    retry: false,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/projects/{project_id}/integrations/confluence/spaces", { params: { path: { project_id: projectId! } } }),
      ),
  });

export const useConfluencePages = (projectId?: string, space?: string) =>
  useQuery({
    queryKey: ["confluence-pages", projectId, space],
    enabled: on(projectId) && on(space),
    retry: false,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/projects/{project_id}/integrations/confluence/spaces/{space}/pages", {
          params: { path: { project_id: projectId!, space: space! } },
        }),
      ),
  });

export function useSimulation(projectId: string, system: System) {
  const refresh = useIntegrationRefresh();
  const path = { project_id: projectId, system };
  const outage = useMutation({
    mutationFn: (enabled: boolean) =>
      unwrap(
        api.PUT("/api/v1/projects/{project_id}/integrations/{system}/simulation/outage", { params: { path }, body: { enabled } }),
      ),
    onSuccess: refresh,
  });
  const reset = useMutation({
    mutationFn: () => unwrap(api.POST("/api/v1/projects/{project_id}/integrations/{system}/simulation/reset", { params: { path } })),
    onSuccess: refresh,
  });
  const remoteChange = useMutation({
    mutationFn: (externalId: string) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/integrations/{system}/simulation/remote-change", {
          params: { path },
          body: { external_id: externalId },
        }),
      ),
    onSuccess: refresh,
  });
  const remoteDelete = useMutation({
    mutationFn: (externalId: string) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/integrations/{system}/simulation/remote-delete", {
          params: { path },
          body: { external_id: externalId },
        }),
      ),
    onSuccess: refresh,
  });
  return { outage, reset, remoteChange, remoteDelete };
}

/* ------------------------------------------------ źródła, operacje AI, propozycje (iteracja 8, ADR-19/20) */

export const useAiStatus = () =>
  useQuery({ queryKey: ["ai-status"], staleTime: 60_000, queryFn: () => unwrap(api.GET("/api/v1/ai/status")) });

export const useSources = (projectId?: string, archived = false) =>
  useQuery({
    queryKey: ["sources", projectId, archived],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/projects/{project_id}/sources", {
          params: { path: { project_id: projectId! }, query: { archived } },
        }),
      ),
  });

export const useSource = (sourceId?: string) =>
  useQuery({
    queryKey: ["source", sourceId],
    enabled: on(sourceId),
    queryFn: () => unwrap(api.GET("/api/v1/sources/{source_id}", { params: { path: { source_id: sourceId! } } })),
  });

export const useMaskedPreview = (sourceId: string | undefined, enabled: boolean) =>
  useQuery({
    queryKey: ["source", sourceId, "masked"],
    enabled: on(sourceId) && enabled,
    queryFn: () =>
      unwrap(api.GET("/api/v1/sources/{source_id}/masked-preview", { params: { path: { source_id: sourceId! } } })),
  });

export const useExampleSources = (projectId: string | undefined, enabled: boolean) =>
  useQuery({
    queryKey: ["sources", projectId, "examples"],
    enabled: on(projectId) && enabled,
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/sources/examples", { params: { path: { project_id: projectId! } } })),
  });

export function useLoadExample(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ name, processId }: { name: string; processId?: string | null }) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/sources/examples/{name}", {
          params: { path: { project_id: projectId, name } },
          body: { process_id: processId ?? null },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sources"] }),
  });
}

/** Strona Confluence jako źródło „dokument” (I-5). */
export function useAddConfluenceSource(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ pageId, processId }: { pageId: string; processId?: string | null }) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/sources/confluence", {
          params: { path: { project_id: projectId } },
          body: { page_id: pageId, process_id: processId ?? null },
        }),
      ),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sources"] }),
  });
}

export function useUploadSource(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ file, title, processId }: { file: File; title?: string; processId?: string | null }) => {
      const form = new FormData();
      form.append("file", file);
      if (title) form.append("title", title);
      if (processId) form.append("process_id", processId);
      return unwrap(
        api.POST("/api/v1/projects/{project_id}/sources", {
          params: { path: { project_id: projectId } },
          body: form as unknown as { file: string },
          bodySerializer: (b) => b as unknown as FormData,
        }),
      );
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sources"] }),
  });
}

export function useAddTextSource(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["SourceTextIn"]) =>
      unwrap(api.POST("/api/v1/projects/{project_id}/sources/text", { params: { path: { project_id: projectId } }, body })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["sources"] }),
  });
}

/** Podgląd przed importem (bez zapisu): format, fragmenty, mówcy, co zostanie zamaskowane, ostrzeżenia. */
export function useAnalyzeSource(projectId: string) {
  return useMutation({
    mutationFn: (input: { file: File } | { text: string }) => {
      if ("file" in input) {
        const form = new FormData();
        form.append("file", input.file);
        return unwrap(
          api.POST("/api/v1/projects/{project_id}/sources/analyze", {
            params: { path: { project_id: projectId } },
            body: form as unknown as { file: string },
            bodySerializer: (b) => b as unknown as FormData,
          }),
        );
      }
      return unwrap(
        api.POST("/api/v1/projects/{project_id}/sources/analyze-text", {
          params: { path: { project_id: projectId } },
          body: { text: input.text },
        }),
      );
    },
  });
}

export function useSetMaskPeople(sourceId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { people: string[]; terms: string[] }) =>
      unwrap(api.PUT("/api/v1/sources/{source_id}/mask-people", { params: { path: { source_id: sourceId } }, body })),
    onSuccess: () =>
      Promise.all([
        qc.invalidateQueries({ queryKey: ["source", sourceId] }),
        qc.invalidateQueries({ queryKey: ["sources"] }),
        qc.invalidateQueries({ queryKey: ["audit"] }),
      ]),
  });
}

export function useArchiveSource() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (sourceId: string) =>
      unwrap(api.POST("/api/v1/sources/{source_id}/archive", { params: { path: { source_id: sourceId } } })),
    onSuccess: () => Promise.all(["sources", "source"].map((k) => qc.invalidateQueries({ queryKey: [k] }))),
  });
}

export const useExtractionEstimate = (sourceId: string | undefined, enabled: boolean) =>
  useQuery({
    queryKey: ["source", sourceId, "estimate"],
    enabled: on(sourceId) && enabled,
    queryFn: () => unwrap(api.GET("/api/v1/sources/{source_id}/estimate", { params: { path: { source_id: sourceId! } } })),
  });

/** Uruchomienie ekstrakcji; `secondary` = zapasowy dostawca AI po zgodzie analityka (ADR-26). */
export function useStartExtraction(sourceId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ confirm, secondary = false }: { confirm: boolean; secondary?: boolean }) =>
      unwrap(
        api.POST("/api/v1/sources/{source_id}/extract", {
          params: { path: { source_id: sourceId } },
          body: { confirm_estimate: confirm, provider_slot: secondary ? "secondary" : "primary" },
        }),
      ),
    onSuccess: () =>
      Promise.all(["sources", "source", "audit", "ai-usage-today"].map((k) => qc.invalidateQueries({ queryKey: [k] }))),
  });
}

const FINISHED: Schemas["AiOperationStatus"][] = ["succeeded", "failed"];

/** Stan operacji AI odpytywany co 2 s, dopóki operacja trwa (ADR-20); po zakończeniu odświeża propozycje i źródła. */
export function useAiOperation(operationId?: string) {
  const qc = useQueryClient();
  return useQuery({
    queryKey: ["ai-operation", operationId],
    enabled: on(operationId),
    refetchInterval: (query) => (query.state.data && FINISHED.includes(query.state.data.status) ? false : 2000),
    queryFn: async () => {
      const op = await unwrap(
        api.GET("/api/v1/ai-operations/{operation_id}", { params: { path: { operation_id: operationId! } } }),
      );
      if (FINISHED.includes(op.status))
        await Promise.all(
          ["proposals", "proposal-count", "sources", "source", "audit"].map((k) => qc.invalidateQueries({ queryKey: [k] })),
        );
      return op;
    },
  });
}

export type ProposalQuery = {
  status?: Schemas["ProposalStatus"];
  all_statuses?: boolean;
  source_id?: string;
  operation_id?: string;
  type?: Schemas["ArtifactType"];
  origin?: Schemas["ProposalOrigin"];
  system?: string;
};

export const useProposals = (projectId: string | undefined, query: ProposalQuery = {}) =>
  useQuery({
    queryKey: ["proposals", projectId, query],
    enabled: on(projectId),
    placeholderData: (prev) => prev,
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/proposals", { params: { path: { project_id: projectId! }, query } })),
  });

export const useProposalCount = (projectId?: string) =>
  useQuery({
    queryKey: ["proposal-count", projectId],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/proposals/count", { params: { path: { project_id: projectId! } } })),
  });

export function useAcceptProposal() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ id, ...body }: Schemas["ProposalAcceptIn"] & { id: string }) =>
      unwrap(api.POST("/api/v1/proposals/{proposal_id}/accept", { params: { path: { proposal_id: id } }, body })),
    onSuccess: refresh,
  });
}

export function useRejectProposal() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string | null }) =>
      unwrap(api.POST("/api/v1/proposals/{proposal_id}/reject", { params: { path: { proposal_id: id } }, body: { reason } })),
    onSuccess: refresh,
  });
}

/** Zmiany z systemu (konflikt): zostaw wersję AWB i wyślij ją do systemu przez kolejkę (ADR-30). */
export function useKeepAwb() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (id: string) => unwrap(api.POST("/api/v1/proposals/{proposal_id}/keep-awb", { params: { path: { proposal_id: id } } })),
    onSuccess: refresh,
  });
}

/** Element usunięty w systemie (uwaga 140): anuluj storkę i odłącz, tylko odłącz albo utwórz ponownie. */
export function useMissingDecision() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: Schemas["MissingDecisionIn"]["decision"] }) =>
      unwrap(
        api.POST("/api/v1/proposals/{proposal_id}/missing-decision", {
          params: { path: { proposal_id: id } },
          body: { decision },
        }),
      ),
    onSuccess: refresh,
  });
}

export function useDecideProposals(projectId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (items: Schemas["ProposalDecision"][]) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/proposals/decisions", {
          params: { path: { project_id: projectId } },
          body: { items },
        }),
      ),
    onSuccess: refresh,
  });
}

/** Pochodzenie (cytaty ze źródła) — od roli kontrybutora, jak treść źródła; czytelnik nie odpytuje. */
export const useProvenance = (artifactId: string | undefined, enabled: boolean) =>
  useQuery({
    queryKey: ["provenance", artifactId],
    enabled: on(artifactId) && enabled,
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/provenance", { params: { path: { artifact_id: artifactId! } } })),
  });

/* ------------------------------------------------------------ szablony storek i asystent (iteracja 9) */

export const useStoryTemplates = (workspaceId?: string, includeArchived = false) =>
  useQuery({
    queryKey: ["story-templates", workspaceId, includeArchived],
    enabled: on(workspaceId),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/workspaces/{workspace_id}/story-templates", {
          params: { path: { workspace_id: workspaceId! }, query: { include_archived: includeArchived } },
        }),
      ),
  });

export function useCreateStoryTemplate(workspaceId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["StoryTemplateCreate"]) =>
      unwrap(
        api.POST("/api/v1/workspaces/{workspace_id}/story-templates", { params: { path: { workspace_id: workspaceId } }, body }),
      ),
    onSuccess: refresh,
  });
}

export function useUpdateStoryTemplate() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: Schemas["StoryTemplateUpdate"] }) =>
      unwrap(api.PATCH("/api/v1/story-templates/{template_id}", { params: { path: { template_id: id } }, body })),
    onSuccess: refresh,
  });
}

/** Sprawdzenie szkicu storki na żywo (bez zapisu). `draft` = null wyłącza zapytanie. */
export const useStoryCheck = (projectId: string | undefined, draft: Schemas["StoryCheckIn"] | null) =>
  useQuery({
    queryKey: ["story-check", projectId, draft],
    enabled: on(projectId) && draft !== null,
    placeholderData: (prev) => prev,
    queryFn: () =>
      unwrap(api.POST("/api/v1/projects/{project_id}/story-check", { params: { path: { project_id: projectId! } }, body: draft! })),
  });

// ---------------------------------------------------------------- asystent AI w edytorze storki (iteracja 10, ADR-25)

export type StoryAiAction = "quality" | "criteria" | "draft" | "rule_update" | "questions" | "compliance" | "scenarios";
export type StoryAssist = Schemas["StoryAssistOut"];

/** Zapytania do dostawcy AI dziś i dzienny limit (licznik nad przyciskami AI). */
export const useAiUsage = (projectId?: string) =>
  useQuery({
    queryKey: ["ai-usage-today", projectId ?? null],
    // ADR-34: z projektem — trasy według trybu projektu (projekt w symulacji ma AI w symulacji, bez limitów).
    queryFn: () => unwrap(api.GET("/api/v1/ai/usage/today", { params: { query: { project_id: projectId ?? null } } })),
    refetchInterval: 60_000,
  });

/** Panel „Zużycie AI” projektu (lider zespołu, administrator; ADR-26). */
export const useProjectAiUsage = (projectId: string | undefined, days: number) =>
  useQuery({
    queryKey: ["ai-usage", projectId, days],
    enabled: on(projectId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/ai-usage", { params: { path: { project_id: projectId! }, query: { days } } })),
  });

/** AI Coach (ADR-40): porady skryptu i ostatnie podsumowanie; odpytywany co sekundę, gdy podsumowanie trwa. */
export const useAiCoach = (projectId: string | undefined, days: number) => {
  const qc = useQueryClient();
  return useQuery({
    queryKey: ["ai-coach", projectId, days],
    enabled: on(projectId),
    queryFn: async () => {
      const data = await unwrap(
        api.GET("/api/v1/projects/{project_id}/ai-coach", { params: { path: { project_id: projectId! }, query: { days } } }),
      );
      const st = data.summary_operation?.status;
      if (st === "succeeded" || st === "failed") void qc.invalidateQueries({ queryKey: ["ai-usage", projectId] });
      return data;
    },
    refetchInterval: (q) => {
      const st = q.state.data?.summary_operation?.status;
      return st === "queued" || st === "running" ? 1000 : false;
    },
  });
};

/** „Podsumuj z AI” — jedno zapytanie do mniejszego modelu; te same porady → wynik z pamięci. */
export function useAiCoachSummary(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["AiCoachSummaryIn"]) =>
      unwrap(api.POST("/api/v1/projects/{project_id}/ai-coach/summary", { params: { path: { project_id: projectId } }, body })),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["ai-coach", projectId] });
      void qc.invalidateQueries({ queryKey: ["ai-usage-today"] });
    },
  });
}

/** Akcja asystenta: wynik z pamięci od razu albo operacja w kolejce (status 202). */
export function useStoryAssist(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ action, body }: { action: StoryAiAction; body: Schemas["StoryAssistIn"] }) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/story-assist/{action}", {
          params: { path: { project_id: projectId, action } },
          body,
        }),
      ),
    onSuccess: (data) => {
      qc.setQueryData(["story-assist", data.operation.id], data);
      void qc.invalidateQueries({ queryKey: ["ai-usage-today"] });
    },
  });
}

/** Wynik akcji — odpytywany co sekundę, dopóki operacja jest w kolejce albo w toku. */
export const useStoryAssistResult = (operationId: string | undefined) => {
  const qc = useQueryClient();
  return useQuery({
    queryKey: ["story-assist", operationId],
    enabled: on(operationId),
    queryFn: async () => {
      const data = await unwrap(api.GET("/api/v1/story-assist/{operation_id}", { params: { path: { operation_id: operationId! } } }));
      if (data.operation.status === "succeeded" || data.operation.status === "failed")
        void qc.invalidateQueries({ queryKey: ["ai-usage-today"] });
      return data;
    },
    refetchInterval: (q) => {
      const s = q.state.data?.operation.status;
      return s === "queued" || s === "running" ? 1000 : false;
    },
  });
};

/** „Jak widzi model” — zamaskowane wejście bez zapytania. */
export function useStoryAssistPreview(projectId: string) {
  return useMutation({
    mutationFn: ({ action, body }: { action: StoryAiAction; body: Schemas["StoryAssistIn"] }) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/story-assist/{action}/preview", {
          params: { path: { project_id: projectId, action } },
          body,
        }),
      ),
  });
}

/** Decyzja o propozycji w edytorze: przyjęcie zmienia szkic, w bazie zostaje tylko decyzja. */
export function useDraftDecision() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: Schemas["DraftDecisionIn"] & { id: string }) =>
      unwrap(api.POST("/api/v1/proposals/{proposal_id}/draft-decision", { params: { path: { proposal_id: id } }, body })),
    onSuccess: (p) => {
      qc.setQueriesData<StoryAssist>({ queryKey: ["story-assist", p.operation_id] }, (old) =>
        old ? { ...old, proposals: old.proposals.map((x) => (x.id === p.id ? p : x)) } : old,
      );
    },
  });
}

/** Komunikat o zmianie (iteracja 18): tekst do skopiowania, liczony skryptem — pobierany na żądanie. */
export const useChangeNotice = (id: string, enabled: boolean) =>
  useQuery({
    queryKey: ["change-notice", id],
    enabled: enabled && on(id),
    queryFn: () => unwrap(api.GET("/api/v1/artifacts/{artifact_id}/change-notice", { params: { path: { artifact_id: id } } })),
  });

// ---------------------------------------------------------------- operacje AI na projekcie (iteracja 17, ADR-33)

export type AiAction = Schemas["AiActionOut"];

/** „Zaproponuj kroki”: skrypt od razu, reszta jedną paczką do modelu (202 z operacją). */
export function useSuggestSteps(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["StepSuggestIn"]) =>
      unwrap(api.POST("/api/v1/projects/{project_id}/proposals/suggest-steps", { params: { path: { project_id: projectId } }, body })),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["proposals"] });
      void qc.invalidateQueries({ queryKey: ["ai-usage-today"] });
    },
  });
}

/** „Zaproponuj treść (AI)” dla kandydata do biblioteki — wynik wypełnia formularz, niczego nie zapisuje. */
export function useLibraryDraft(projectId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["LibraryDraftIn"]) =>
      unwrap(api.POST("/api/v1/projects/{project_id}/library-draft", { params: { path: { project_id: projectId } }, body })),
    onSuccess: (data) => {
      qc.setQueryData(["ai-action", data.operation.id], data);
      void qc.invalidateQueries({ queryKey: ["ai-usage-today"] });
    },
  });
}

/** Wynik operacji AI na projekcie — odpytywany co sekundę do końca; po podpowiedzi kroków odświeża skrzynkę. */
export const useAiActionResult = (operationId: string | undefined) => {
  const qc = useQueryClient();
  return useQuery({
    queryKey: ["ai-action", operationId],
    enabled: on(operationId),
    queryFn: async () => {
      const data = await unwrap(api.GET("/api/v1/ai-actions/{operation_id}", { params: { path: { operation_id: operationId! } } }));
      if (data.operation.status === "succeeded" || data.operation.status === "failed") {
        void qc.invalidateQueries({ queryKey: ["ai-usage-today"] });
        if (data.action === "steps") void qc.invalidateQueries({ queryKey: ["proposals"] });
      }
      return data;
    },
    refetchInterval: (q) => {
      const st = q.state.data?.operation.status;
      return st === "queued" || st === "running" ? 1000 : false;
    },
  });
};

// ---------------------------------------------------------------- planowanie i pulpit lidera (ADR-27)

/** Sprinty projektu ze stanem i terminem gotowości oraz ustawienia planowania. */
export const useSprints = (projectId?: string) =>
  useQuery({
    queryKey: ["sprints", projectId],
    enabled: on(projectId),
    queryFn: () => unwrap(api.GET("/api/v1/projects/{project_id}/sprints", { params: { path: { project_id: projectId! } } })),
  });

export type DashboardFilter = { process_id?: string; owner_id?: string; sprint_id?: string };

/** Pulpit lidera — zakres zależy od roli (lider zespołu, lider procesu, „Moje terminy”). */
export const useDashboard = (projectId: string | undefined, filter: DashboardFilter) =>
  useQuery({
    queryKey: ["dashboard", projectId, filter],
    enabled: on(projectId),
    placeholderData: (prev) => prev,
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/dashboard", { params: { path: { project_id: projectId! }, query: filter } })),
  });

export function useCreateSprint(projectId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["SprintCreate"]) =>
      unwrap(api.POST("/api/v1/projects/{project_id}/sprints", { params: { path: { project_id: projectId } }, body })),
    onSuccess: refresh,
  });
}

export function useGenerateSprints(projectId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["SprintGenerate"]) =>
      unwrap(api.POST("/api/v1/projects/{project_id}/sprints/generate", { params: { path: { project_id: projectId } }, body })),
    onSuccess: refresh,
  });
}

export function useUpdateSprint() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ sprintId, ...body }: Schemas["SprintUpdate"] & { sprintId: string }) =>
      unwrap(api.PATCH("/api/v1/sprints/{sprint_id}", { params: { path: { sprint_id: sprintId } }, body })),
    onSuccess: refresh,
  });
}

export function useDeleteSprint() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (sprintId: string) => unwrap(api.DELETE("/api/v1/sprints/{sprint_id}", { params: { path: { sprint_id: sprintId } } })),
    onSuccess: refresh,
  });
}

export function useCloseSprint() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: ({ sprintId, ...body }: Schemas["SprintCloseIn"] & { sprintId: string }) =>
      unwrap(api.POST("/api/v1/sprints/{sprint_id}/close", { params: { path: { sprint_id: sprintId } }, body })),
    onSuccess: refresh,
  });
}

export function useReopenSprint() {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (sprintId: string) => unwrap(api.POST("/api/v1/sprints/{sprint_id}/reopen", { params: { path: { sprint_id: sprintId } } })),
    onSuccess: refresh,
  });
}

export function useUpdatePlanningSettings(projectId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["PlanningSettingsUpdate"]) =>
      unwrap(api.PATCH("/api/v1/projects/{project_id}/planning-settings", { params: { path: { project_id: projectId } }, body })),
    onSuccess: refresh,
  });
}
