import { beforeEach } from "vitest"
import { language } from "../i18n"
import { describe, expect, it } from "vitest"
import { formatAbsolute, formatRelative } from "./time"

beforeEach(() => {
  language.value = "de"
})

const zone = "Europe/Berlin"

describe("formatRelative", () => {
  it("shows hours and minutes", () => {
    const now = new Date("2026-11-17T09:00:00Z")
    expect(formatRelative("2026-11-17T06:26:00Z", now)).toBe("Vor 2 Std. 34 Min.")
  })

  it("says gerade eben inside a minute", () => {
    const now = new Date("2026-11-17T09:00:30Z")
    expect(formatRelative("2026-11-17T09:00:00Z", now)).toBe("Gerade eben")
  })
})

describe("formatAbsolute", () => {
  it("labels today and yesterday in Europe/Berlin", () => {
    const now = new Date("2026-11-17T09:00:00Z")
    expect(formatAbsolute("2026-11-17T06:26:00Z", now, zone)).toBe("Heute · 07:26 Uhr")
    expect(formatAbsolute("2026-11-16T16:42:00Z", now, zone)).toBe("Gestern · 17:42 Uhr")
  })

  it("keeps the local calendar day across the spring change", () => {
    const now = new Date("2026-03-29T12:00:00Z")
    expect(formatAbsolute("2026-03-28T23:30:00Z", now, zone)).toBe("Heute · 00:30 Uhr")
  })
})

it("uses the chosen language without changing calendar boundaries", () => {
  language.value = "en"
  const now = new Date("2026-11-17T09:00:00Z")
  expect(formatRelative("2026-11-17T09:00:00Z", now)).toBe("Just now")
  expect(formatRelative("2026-11-17T06:26:00Z", now)).toBe("2 hr 34 min ago")
  expect(formatAbsolute("2026-11-17T06:26:00Z", now, zone)).toBe("Today · 07:26")
  expect(formatAbsolute("2026-11-16T22:30:00Z", now, zone)).toBe("Yesterday · 23:30")
  expect(formatAbsolute("2026-11-16T23:30:00Z", now, zone)).toBe("Today · 00:30")
})
