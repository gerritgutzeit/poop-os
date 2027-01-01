import { describe, expect, it } from "vitest"
import { language, t, locale, translatedError } from "./i18n"
import messages from "./en.json"

describe("German and English", () => {
  it("uses the chosen language and keeps profile names verbatim", () => {
    language.value = "en"
    expect(locale.value).toBe("en-GB")
    expect(t("{name} wurde gesperrt.", { name: "Meine Hunde" })).toBe("Meine Hunde has been revoked.")
    expect(translatedError("Keine Berechtigung.")).toBe("Permission denied.")
    language.value = "de"
    expect(locale.value).toBe("de-DE")
    expect(t("Hundeprofil")).toBe("Hundeprofil")
  })
  it("keeps all placeholders in translated messages", () => {
    const fields = (value: string) => (value.match(/\{\w+\}/g) ?? []).sort()
    for (const [key, value] of Object.entries(messages)) expect(fields(value), key).toEqual(fields(key))
  })
  it("covers literal UI messages", () => {
    const files = import.meta.glob<string>(["./components/*.vue", "./App.vue", "./api.ts"], {
      query: "?raw",
      import: "default",
      eager: true,
    })
    for (const [file, src] of Object.entries(files)) {
      for (const [, key] of src.matchAll(/\bt\(\s*["']([^"'\n]+)["']/g))
        expect(Object.hasOwn(messages, key), file + " " + key).toBe(true)
    }
  })
})
