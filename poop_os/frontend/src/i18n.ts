import { computed, ref, watch } from "vue"
import messages from "./en.json"

export type Language = "de" | "en"
const key = "poop-os.language"
function preference() {
  try {
    const saved = localStorage.getItem(key)
    if (saved === "de" || saved === "en") return saved
  } catch {
    /* Local storage may be blocked inside an iframe. */
  }
}
const detected = typeof navigator !== "undefined" && navigator.language?.startsWith("de") ? "de" : "en"
export const language = ref<Language>(preference() ?? detected)
export const locale = computed(() => (language.value === "en" ? "en-GB" : "de-DE"))
watch(
  language,
  (value) => {
    if (typeof document !== "undefined") document.documentElement.lang = value
  },
  { immediate: true },
)

export function setLanguage(value: Language) {
  language.value = value
  try {
    localStorage.setItem(key, value)
  } catch {
    /* Keep the in-memory preference. */
  }
}
export function useDefault(value: Language) {
  if (!preference()) language.value = value
}
export function t(source: string, params: Record<string, string | number> = {}) {
  const label =
    language.value === "en" && Object.hasOwn(messages, source)
      ? messages[source as keyof typeof messages]
      : source
  return label.replace(/\{(\w+)\}/g, (original, k) =>
    Object.hasOwn(params, k) ? String(params[k]) : original,
  )
}
export function translatedError(source?: string) {
  if (!source || (language.value === "en" && !Object.hasOwn(messages, source)))
    return t("Anfrage fehlgeschlagen")
  return t(source)
}

export function mapLocale() {
  return {
    "Map.Title": t("Karte"),
    "NavigationControl.ZoomIn": t("Vergrößern"),
    "NavigationControl.ZoomOut": t("Verkleinern"),
    "AttributionControl.ToggleAttribution": t("Quellen anzeigen oder ausblenden"),
  }
}
