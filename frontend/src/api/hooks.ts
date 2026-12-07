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

export const useArtifacts = (projectId?: string, query: { review_required?: boolean } = {}) =>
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
      ["artifacts", "artifact", "relations", "versions", "impact", "audit"].map((k) =>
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
