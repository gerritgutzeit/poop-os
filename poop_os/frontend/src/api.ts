import { t, translatedError, type Language } from "./i18n"
export type Profile = {
  id: string
  name: string
  managed?: boolean
  editor?: boolean
  access?: "all" | "own" | "stats"
}
export type User = {
  dogs: Profile[]
  onboarding: boolean
  language: Language
  has_manager: boolean
  timezone: string
  relay_ready: boolean
  signer_ready: boolean
  friend: boolean
  dog_count: number
  dog_limit: number
  manager: boolean
  editor: boolean
  access: "all" | "own" | "stats"
  guest: boolean
  user_id: string
  public_url: string
}
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
  }
}
// Authorization stays in page memory. It never appears in URLs or local storage.
let credential = ""
export function login(token: string) {
  credential = token
}
export async function api<T>(path: string, method = "GET", value?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" }
  if (credential) headers.Authorization = "Bearer " + credential
  if (value !== undefined) headers["Content-Type"] = "application/json"
  const response = await fetch("./api/v2/" + path, {
    method,
    headers,
    body: JSON.stringify(value),
    cache: "no-store",
    redirect: "error",
  }).catch(() => {
    throw new ApiError(0, t("Verbindung fehlgeschlagen. Bitte erneut versuchen."))
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new ApiError(
      response.status,
      data.error?.message
        ? translatedError(data.error.message)
        : response.status === 409
          ? t("Diese ID wurde bereits verwendet.")
          : t("Anfrage fehlgeschlagen") + " (" + response.status + ").",
    )
  }
  return response.status === 204 ? (undefined as T) : await response.json()
}
