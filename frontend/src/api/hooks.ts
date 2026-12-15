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

export const useMembers = (workspaceId?: string) =>
  useQuery({
    queryKey: ["members", workspaceId],
    enabled: on(workspaceId),
    queryFn: () =>
      unwrap(api.GET("/api/v1/workspaces/{workspace_id}/members", { params: { path: { workspace_id: workspaceId! } } })),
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
};

export const useSystemInfo = () =>
  useQuery({ queryKey: ["system"], queryFn: () => unwrap(api.GET("/api/v1/system")), staleTime: Infinity });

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

export const useAudit = (workspaceId: string | undefined, actions: string[], limit: number) =>
  useQuery({
    queryKey: ["audit", workspaceId, actions, limit],
    enabled: on(workspaceId),
    placeholderData: (prev) => prev,
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/workspaces/{workspace_id}/audit", {
          params: {
            path: { workspace_id: workspaceId! },
            query: { limit, ...(actions.length ? { action: actions } : {}) },
          },
        }),
      ),
  });

/** Po każdej zmianie odświeżamy wszystko, co mogło się zmienić (flagi przeglądu, relacje, historia). */
function useRefresh() {
  const qc = useQueryClient();
  return () =>
    Promise.all(
      ["artifacts", "artifact", "relations", "versions", "impact", "audit", "history", "notes", "categories", "questions", "status-options", "project-questions", "graph", "reuse", "integration-links", "integration-items"].map((k) =>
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
      ["admin-workspaces", "members", "me", "projects", "processes", "audit", "teams", "users", "dev-users"].map((k) => qc.invalidateQueries({ queryKey: [k] })),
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

/** Lider procesu (ADR-17/18): administrator lub lider zespołu wybiera go spośród zespołu projektu. */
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

export const useIntegrationLinks = (projectId?: string) =>
  useQuery({
    queryKey: ["integration-links", "project", projectId],
    enabled: on(projectId),
    retry: false,
    queryFn: () =>
      unwrap(api.GET("/api/v1/projects/{project_id}/integrations/links", { params: { path: { project_id: projectId! } } })),
  });

export const useArtifactIntegrations = (id?: string) =>
  useQuery({
    queryKey: ["integration-links", "artifact", id],
    enabled: on(id),
    retry: false,
    queryFn: () =>
      unwrap(api.GET("/api/v1/artifacts/{artifact_id}/integrations", { params: { path: { artifact_id: id! } } })),
  });

function useIntegrationRefresh() {
  const qc = useQueryClient();
  const refresh = useRefresh();
  return () => Promise.all([refresh(), qc.invalidateQueries({ queryKey: ["integrations"] })]);
}

export function usePushToJira(artifactId: string) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: (force: boolean = false) =>
      unwrap(
        api.POST("/api/v1/artifacts/{artifact_id}/integrations/jira/push", {
          params: { path: { artifact_id: artifactId } },
          body: { force },
        }),
      ),
    onSuccess: refresh,
  });
}

export function useSyncLink() {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: ({ id, direction, force = false }: { id: string; direction: "push" | "pull"; force?: boolean }) =>
      direction === "push"
        ? unwrap(api.POST("/api/v1/integrations/links/{link_id}/push", { params: { path: { link_id: id } }, body: { force } }))
        : unwrap(api.POST("/api/v1/integrations/links/{link_id}/pull", { params: { path: { link_id: id } }, body: { force } })),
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

export function useImportItem(projectId: string, system: System) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: ({ externalId, ...body }: { externalId: string } & Schemas["IntegrationImport"]) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/integrations/{system}/items/{external_id}/import", {
          params: { path: { project_id: projectId, system, external_id: externalId } },
          body,
        }),
      ),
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

export function usePublishPage(projectId: string) {
  const refresh = useIntegrationRefresh();
  return useMutation({
    mutationFn: (body: Schemas["IntegrationPublish"]) =>
      unwrap(
        api.POST("/api/v1/projects/{project_id}/integrations/confluence/publish", {
          params: { path: { project_id: projectId } },
          body,
        }),
      ),
    onSuccess: refresh,
  });
}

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
  return { outage, reset, remoteChange };
}
