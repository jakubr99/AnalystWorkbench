import createClient, { type Middleware } from "openapi-fetch";
import type { components, paths } from "./schema";

/** Typy danych z backendu — generowane z OpenAPI (npm run api:types). */
export type Schemas = components["schemas"];
export type Artifact = Schemas["ArtifactOut"];
export type ArtifactSummary = Schemas["ArtifactSummary"];
export type Relation = Schemas["RelationDetailOut"];
export type Version = Schemas["VersionOut"];
export type Process = Schemas["ProcessOut"];
export type Project = Schemas["ProjectOut"];
export type Workspace = Schemas["WorkspaceOut"];
export type Member = Schemas["MemberOut"];
export type AuditEvent = Schemas["AuditOut"];
export type Role = Schemas["Role"];
export type ExternalItem = Schemas["ExternalItemOut"];
export type ExternalLink = Schemas["ExternalLinkOut"];
export type IntegrationSystem = Schemas["IntegrationSystem"];
export type OutboxJob = Schemas["OutboxJobOut"];
export type IntegrationSettings = Schemas["IntegrationSettingsOut"];
export type Source = Schemas["SourceOut"];
export type SourceDetail = Schemas["SourceDetailOut"];
export type Fragment = Schemas["FragmentOut"];
export type Proposal = Schemas["ProposalOut"];
export type AiOperation = Schemas["AiOperationOut"];
export type StoryTemplate = Schemas["StoryTemplateOut"];
export type StoryCheck = Schemas["StoryCheckOut"];
export type Sprint = Schemas["SprintOut"];
export type SprintRef = Schemas["SprintRef"];
export type Dashboard = Schemas["DashboardOut"];
export type DashboardStory = Schemas["DashboardStory"];
export type DueState = Schemas["ArtifactOut"]["due_state"];
export type SprintState = Schemas["SprintRef"]["state"];

const USER_KEY = "awb.userEmail";

/** Tryb deweloperski: wybrany użytkownik jest wysyłany w nagłówku X-User-Email. */
export function getUserEmail(): string | null {
  try {
    return localStorage.getItem(USER_KEY);
  } catch {
    return null;
  }
}

export function setUserEmail(email: string): void {
  try {
    localStorage.setItem(USER_KEY, email);
  } catch {
    /* przeglądarka bez localStorage — użytkownik domyślny */
  }
}

const devUser: Middleware = {
  onRequest({ request }) {
    const email = getUserEmail();
    if (email) request.headers.set("X-User-Email", email);
    return request;
  },
};

export const api = createClient<paths>({ baseUrl: "" });
api.use(devUser);

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function describe(error: unknown): string {
  if (error && typeof error === "object" && "detail" in error) {
    const detail = (error as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((d) => (d as { msg?: string }).msg ?? "").join("; ");
  }
  return "Wystąpił błąd serwera. Spróbuj ponownie.";
}

export const NETWORK_ERROR = "Brak połączenia z serwerem. Sprawdź sieć i spróbuj ponownie.";

/** Zwraca dane albo rzuca ApiError z komunikatem z backendu. */
export async function unwrap<T>(call: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  let result: { data?: T; error?: unknown; response: Response };
  try {
    result = await call;
  } catch {
    // fetch rzuca „Failed to fetch” (TypeError), gdy nie ma sieci albo serwer nie odpowiada.
    throw new ApiError(0, NETWORK_ERROR);
  }
  const { data, error, response } = result;
  if (!response.ok) throw new ApiError(response.status, describe(error));
  return data as T;
}
