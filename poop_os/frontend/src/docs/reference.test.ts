import { describe, it, expect } from "vitest"
import { reference, sampleDog } from "./reference"

describe("Guest API documentation", () => {
  it("uses the same deep links and endpoints for both languages", () => {
    const signature = (lang: "en" | "de") =>
      reference(lang, sampleDog).map(({ id, method, path, status }) => ({ id, method, path, status }))
    const en = signature("en")
    expect(en).toEqual(signature("de"))
    expect(new Set(en.map((row) => row.id)).size).toBe(en.length)
    expect(en.filter((row) => row.method)).toHaveLength(14)
  })
  it("contains no issued credentials and keeps journal fixtures consistent", () => {
    const topics = reference("de", sampleDog)
    const recent = topics.find((t) => t.id === "events")!
    expect(recent.path).toBe("/dogs/{dog}/events")
    expect(recent.response).toMatchObject({ next_offset: null, events: [{ latitude: 53.55 }] })
    expect(JSON.stringify(topics)).not.toMatch(/(?:r1_|p1_|d1_)[a-zA-Z0-9_-]{43}/)
    expect(topics.find((t) => t.id === "profiles")?.response).toMatchObject({ dogs: [{ id: sampleDog }] })
  })
})
