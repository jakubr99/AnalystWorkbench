import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap, type Artifact, type Schemas } from "./client";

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

export const useArtifactHistory = (id?: string) =>
  useQuery({
    queryKey: ["history", id],
    enabled: on(id),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/artifacts/{artifact_id}/history", { params: { path: { artifact_id: id! }, query: { limit: 200 } } }),
      ),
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

export const useAudit = (workspaceId: string | undefined, actorType: Schemas["Origin"] | "all", limit: number) =>
  useQuery({
    queryKey: ["audit", workspaceId, actorType, limit],
    enabled: on(workspaceId),
    queryFn: () =>
      unwrap(
        api.GET("/api/v1/workspaces/{workspace_id}/audit", {
          params: {
            path: { workspace_id: workspaceId! },
            query: { limit, ...(actorType === "all" ? {} : { actor_type: [actorType] }) },
          },
        }),
      ),
  });

/** Po każdej zmianie odświeżamy wszystko, co mogło się zmienić (flagi przeglądu, relacje, historia). */
function useRefresh() {
  const qc = useQueryClient();
  return () =>
    Promise.all(
      ["artifacts", "artifact", "relations", "versions", "impact", "audit", "history", "notes", "categories"].map((k) =>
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

export function useCreateArtifact(projectId: string) {
  const refresh = useRefresh();
  return useMutation({
    mutationFn: (body: Schemas["ArtifactCreate"]): Promise<Artifact> =>
      unwrap(api.POST("/api/v1/projects/{project_id}/artifacts", { params: { path: { project_id: projectId } }, body })),
    onSuccess: refresh,
  });
}

export function useCreateWorkspace() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Schemas["WorkspaceCreate"]) => unwrap(api.POST("/api/v1/workspaces", { body })),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["me"] }),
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
