// From the repo root, use Node 22.6+ to regenerate both GitHub pages.
// node --experimental-strip-types docs/api/generate.mjs [--check]
import { readFileSync, writeFileSync } from "node:fs"
import { reference, sampleDog } from "../../poop_os/frontend/src/docs/reference.ts"

const code = (value) => "`" + value + "`"
const block = (lang, text) => "```" + lang + "\n" + text + "\n```"
const row = (cells) => "| " + cells.map((c) => String(c).replaceAll("|", "\\|")).join(" | ") + " |"
const link = (t) => "[" + t.title + "](#" + t.id + ")"

function render(lang) {
  const de = lang === "de"
  const l = (a, b) => (de ? a : b)
  const topics = reference(lang, sampleDog)
  const endpoints = topics.filter((t) => t.method)
  const [start, auth, errors] = topics
  const parts = [
    "<!-- Generated from the in-app reference. Run node --experimental-strip-types docs/api/generate.mjs -->",
    l(
      "[← POOP/OS](../../README.de.md) · [English](README.md)",
      "[← POOP/OS](../../README.md) · [Deutsch](README.de.md)",
    ),
    "# POOP/OS · " + l("Gast-API", "Guest API") + " v2",
    start.description,
    l(
      "Die interaktive Referenz mit Beispielen für cURL, Python und Node.js findest du unter `/api-docs` auf deiner Gastadresse. Die Beispiele hier zeigen Testdaten und gekürzte Antworten.",
      "Open `/api-docs` on your guest site for interactive cURL, Python and Node.js examples. This guide uses synthetic data and abbreviated responses.",
    ),
    '<a id="start"></a>\n\n## ' + start.title,
    l(
      "**1. Profile abrufen.** Ersetze die Beispieldomain durch die HTTPS-Gastadresse aus deiner Einladung. Starte Bash und gib den Leseschlüssel erst an der verdeckten Eingabeaufforderung ein.",
      "**1. Find your profile.** Replace the sample domain with the HTTPS guest address from your invitation. In Bash, enter the read key at the hidden prompt.",
    ),
    block(
      "bash",
      [
        'BASE="https://dogs.example.org/api/v2"',
        'read -rs -p "Token: " TOKEN && echo',
        'curl -fsS -H "Authorization: Bearer $TOKEN" "$BASE/profiles"',
      ].join("\n"),
    ),
    l(
      "**2. Die letzten fünf Einträge lesen.** Kopiere die passende `id` aus `dogs` in die Variable `DOG`. Bei `access: stats` verwende stattdessen [Statistik & Daten](#data).",
      "**2. Read the five latest entries.** Set `DOG` to the matching `id` from `dogs`. For `access: stats`, use [Stats & data](#data) instead.",
    ),
    block(
      "bash",
      [
        'DOG="' + sampleDog + '"',
        'curl -fsS -H "Authorization: Bearer $TOKEN" "$BASE/dogs/$DOG/events?limit=5&offset=0"',
        "unset TOKEN",
      ].join("\n"),
    ),
    "## " + l("Endpunkte", "Endpoints"),
    link(auth) +
      " · " +
      link(errors) +
      " · " +
      l("Basis für alle Pfade", "Base for all paths") +
      " `/api/v2`",
    [
      row([l("Bereich", "Group"), "HTTP", l("Details", "Reference")]),
      "| --- | --- | --- |",
      ...endpoints.map((t) => row([t.group, code(t.method + " " + t.path), link(t)])),
    ].join("\n"),
  ]
  for (const t of [auth, ...endpoints, errors]) {
    const isError = t.id === "errors"
    parts.push('<a id="' + t.id + '"></a>\n\n## ' + t.title)
    if (t.method) parts.push(code(t.method + " " + t.path) + " · " + t.access)
    parts.push(t.description)
    if (t.note) parts.push("> " + t.note)
    if (t.fields.length)
      parts.push(
        [
          row(
            isError
              ? ["HTTP", "Status", l("Abhilfe", "Resolution")]
              : [l("Feld", "Field"), l("Typ", "Type"), l("Beschreibung", "Description")],
          ),
          "| --- | --- | --- |",
          ...t.fields.map(([k, type, desc]) => row([code(k), code(type), desc])),
        ].join("\n"),
      )
    if (t.payload !== undefined) {
      const raw = typeof t.payload === "string"
      parts.push(
        "**" + l("Anfrage", "Request") + "** · " + code(raw ? "text/plain" : "application/json"),
        block(raw ? "text" : "json", raw ? t.payload : JSON.stringify(t.payload, null, 2)),
      )
    }
    if (t.method || isError) {
      const raw = typeof t.response === "string"
      parts.push("**" + l("Antwort", "Response") + "** · " + code(t.status ?? 200))
      if (t.response !== undefined)
        parts.push(block(raw ? "text" : "json", raw ? t.response : JSON.stringify(t.response, null, 2)))
    }
    parts.push(l("[↑ Schnellstart](#start)", "[↑ Quickstart](#start)"))
  }
  return parts.join("\n\n") + "\n"
}

for (const lang of ["en", "de"]) {
  const file = new URL(lang === "en" ? "README.md" : "README.de.md", import.meta.url)
  const output = render(lang)
  if (process.argv.includes("--check")) {
    if (readFileSync(file, "utf8").replaceAll("\r\n", "\n") !== output)
      throw Error("Run node --experimental-strip-types docs/api/generate.mjs to update " + file.pathname)
  } else writeFileSync(file, output)
}
