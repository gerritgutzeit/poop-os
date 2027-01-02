import type { Language } from "../i18n"

export const sampleDog = "a61b0f31be1943f0985454b23540d002"
export type Topic = {
  id: string
  group: string
  title: string
  description: string
  note?: string
  fields: [string, string, string][]
  method?: string
  path?: string
  status?: number
  payload?: unknown
  response?: unknown
  access?: string
}
export function reference(lang: Language, dog: string): Topic[] {
  const l = (de: string, en: string) => (lang === "de" ? de : en)
  const basics = l("Einstieg", "Getting started"),
    dogs = l("Hundeprofile", "Dog profiles"),
    log = l("Journal", "Journal"),
    devices = l("Geräte", "Devices")
  const read = l("Gast- oder Leseschlüssel", "Guest or read key")
  const edit = l("Gastschlüssel mit Schreibrecht", "Guest key with write access")
  const owner = l("Gastschlüssel für einen eigenen Hund", "Guest key for a managed dog")
  const id = "c5df35c7-b643-44e1-b738-a93d24e50b15"
  const evt = { id, latitude: 53.55, longitude: 10.01, occurred_at: "2026-11-17T08:30:00Z", source: "manual" }
  const row = {
    ...evt,
    accuracy_m: null,
    created_at: "2026-11-17T08:30:25Z",
    updated_at: "2026-11-17T08:30:25Z",
  }
  const profile = { id: dog, name: "Bruno", access: "all", editor: true, managed: true }
  const profileResponse = {
    dogs: [profile],
    guest: true,
    manager: false,
    dog_limit: 0,
    timezone: "Europe/Berlin",
  }
  const key = "b20fa1d83b57418d97d61b41e4eb4ceb"
  const p = "/dogs/{dog}"
  const coordinates: [string, string, string][] = [
    ["latitude", "number", l("Breitengrad von −90 bis 90.", "Latitude from −90 to 90.")],
    ["longitude", "number", l("Längengrad von −180 bis 180.", "Longitude from −180 to 180.")],
    [
      "accuracy_m",
      "number?",
      l("Optionale Genauigkeit in Metern, mindestens 0.", "Optional accuracy in metres, at least 0."),
    ],
    [
      "occurred_at",
      "ISO 8601",
      l(
        "Datum und Uhrzeit mit Zeitzone. Antworten verwenden UTC.",
        "Time with zone offset. Responses use UTC.",
      ),
    ],
  ]
  const name: [string, string, string] = [
    "name",
    "string",
    l("1 bis 48 Zeichen ohne äußere Leerzeichen.", "1 to 48 characters after trimming spaces."),
  ]
  return [
    {
      id: "start",
      group: basics,
      title: l("Schnellstart", "Quickstart"),
      description: l(
        "Rufe das Journal deines Hundes ab und nutze die Einträge in deinen eigenen Apps. Für die erste Anfrage brauchst du nur den Schlüssel aus deiner Einladung.",
        "Use your dog's journal in your own apps. The key from your invitation is all you need for your first request.",
      ),
      fields: [
        [
          "01",
          l("Anmelden", "Authenticate"),
          l(
            "Öffne Bash und lade deinen Schlüssel mit dem Befehl im Beispiel. Die Eingabe bleibt unsichtbar.",
            "Use the example command in Bash to enter your key at a hidden prompt.",
          ),
        ],
        [
          "02",
          l("Hund auswählen", "Find your dog"),
          l(
            "Rufe /profiles ab und kopiere die id aus dogs. Wähle diese ID oben für die weiteren Beispiele.",
            "Call /profiles. Copy the id from dogs and set it above to customise the other examples.",
          ),
        ],
        [
          "03",
          l("Journal lesen", "Read the journal"),
          l(
            "Öffne „Letzte Einträge“ für die neuesten Orte oder „Statistik & Daten“ für die gesamte Freigabe.",
            "Open Recent entries for the latest locations or Stats & data for the complete grant.",
          ),
        ],
      ],
      note: l(
        "Die Beispiele verwenden Testdaten. Diese Seite sendet keine API-Anfragen und fragt nie nach deinem Schlüssel.",
        "Examples use synthetic data. This page never requests your key or sends API calls.",
      ),
      path: "/profiles",
      response: profileResponse,
    },
    {
      id: "auth",
      group: basics,
      title: l("Authentifizierung", "Authentication"),
      description: l(
        "Sende pro Anfrage genau einen Schlüssel im HTTP-Header Authorization. Verwende HTTPS und halte Schlüssel aus Links, Screenshots und Protokollen heraus.",
        "Send one key per request in the Authorization header. Use HTTPS and keep keys out of links, screenshots and logs.",
      ),
      fields: [
        [
          l("Gast", "Guest"),
          "Bearer",
          l(
            "Anmeldung und Aktionen gemäß Freigabe. Eigene Hunde können vollständig verwaltet werden.",
            "Login and actions according to the grant. Managed dogs allow editing all their entries.",
          ),
        ],
        [
          l("Lesen", "Read"),
          "r1_…",
          l(
            "Nur GET für Profile, Daten, Statistik und Einträge des eigenen Hundes. Keine Geräte, zusätzlichen Hunde oder Änderungen.",
            "Only GET profiles, data, stats and events for the managed dog. No devices, extra dogs or changes.",
          ),
        ],
        [
          l("Schreiben", "Write"),
          "Bearer",
          l(
            "Optionaler Schreibschlüssel einer normalen Freigabe. Nur POST auf /dogs/{dog}/events.",
            "Optional write key on a standard grant. Only POST to /dogs/{dog}/events.",
          ),
        ],
        [
          l("Kopplung", "Pairing"),
          "p1_…",
          l(
            "Einmalig für /quick-log/pair. Regulär 10 Minuten, in einer persönlichen Datei maximal 24 Stunden.",
            "Single use at /quick-log/pair. Normally 10 minutes, up to 24 hours in a personalised file.",
          ),
        ],
        [
          l("Gerät", "Device"),
          "d1_…",
          l(
            "Nur zum Übertragen von Einträgen über /quick-log/events.",
            "Only sends logs to /quick-log/events.",
          ),
        ],
      ],
      note: l(
        "Beim Erneuern eines Gastzugangs verfallen auch seine Geräte und Leseschlüssel. Der Leseschlüssel kann einzeln ersetzt werden.",
        "Renewing guest access invalidates its devices and read key. The read key can also be replaced separately.",
      ),
      path: "/profiles",
      response: profileResponse,
    },
    {
      id: "errors",
      group: basics,
      title: l("Fehlercodes", "Errors"),
      description: l(
        "Prüfe zuerst den HTTP-Status. Bei einer fehlgeschlagenen Übertragung dieselbe Eintrags-ID erneut verwenden.",
        "Check the HTTP status first. Retry failed uploads with the same event ID.",
      ),
      fields: [
        [
          "400",
          "Bad Request",
          l("Felder, Koordinaten und Zeitformat prüfen.", "Check fields, coordinates and timestamp."),
        ],
        [
          "401",
          "Unauthorized",
          l("Schlüssel fehlt, ist abgelaufen oder gesperrt.", "Key is missing, expired or revoked."),
        ],
        [
          "403",
          "Forbidden",
          l("Aktion nicht freigegeben. Schlüsseltyp prüfen.", "Action denied. Check the key type."),
        ],
        ["404", "Not Found", l("Hund oder Eintrag nicht sichtbar.", "Dog or entry unavailable.")],
        [
          "409",
          "Conflict",
          l(
            "ID bereits mit anderen Daten belegt oder Gerätelimit erreicht.",
            "ID already used for different data or device limit reached.",
          ),
        ],
        [
          "413",
          "Too Large",
          l(
            "Maximal 4 KiB je Anfrage, bei Quick Log 64 KiB.",
            "Maximum 4 KiB per request or 64 KiB for Quick Log.",
          ),
        ],
        [
          "429",
          "Rate Limit",
          l(
            "Retry-After beachten. Der Gastdienst teilt sich 600 Anfragen pro Minute.",
            "Respect Retry-After. The guest service shares a budget of 600 requests per minute.",
          ),
        ],
      ],
      response: { error: { code: "denied", message: "Keine Berechtigung." } },
      status: 403,
    },
    {
      id: "profiles",
      group: dogs,
      title: l("Profile auflisten", "List profiles"),
      method: "GET",
      path: "/profiles",
      access: read,
      description: l(
        "Liefert die für deinen Schlüssel sichtbaren Hunde und ihre Berechtigungen.",
        "List the dogs and permissions visible to this key.",
      ),
      fields: [
        [
          "dogs[].id",
          "string",
          l("Stabile Hunde-ID für alle weiteren Aufrufe.", "Stable dog ID for subsequent requests."),
        ],
        [
          "access",
          "string",
          l(
            "stats für Summen, own für eigene Beiträge, all für das ganze Journal.",
            "stats for totals, own for your contributions, all for the full journal.",
          ),
        ],
        [
          "editor",
          "boolean",
          l("Darf Einträge anlegen und eigene Beiträge bearbeiten.", "May log and edit own contributions."),
        ],
        [
          "managed",
          "boolean",
          l(
            "Darf das Profil umbenennen und alle seine Beiträge bearbeiten.",
            "May rename this profile and edit all its entries.",
          ),
        ],
        [
          "dog_limit",
          "integer",
          l("Obergrenze für selbst angelegte Hunde.", "Maximum number of guest-created dogs."),
        ],
      ],
      response: profileResponse,
    },
    {
      id: "dog-create",
      group: dogs,
      title: l("Hund anlegen", "Create dog"),
      method: "POST",
      path: "/dogs",
      access: l("Gastschlüssel mit freiem Hundelimit", "Guest key with spare quota"),
      description: l(
        "Erstellt ein eigenes Profil, wenn der Betreiber zusätzliche Hunde erlaubt hat.",
        "Create a managed profile if your host allows extra dogs.",
      ),
      fields: [name],
      payload: { name: "Bruno" },
      response: { id: dog },
    },
    {
      id: "rename",
      group: dogs,
      title: l("Hund umbenennen", "Rename dog"),
      method: "PATCH",
      path: p,
      access: owner,
      description: l(
        "Ändert den Namen. Die Hunde-ID bleibt unverändert.",
        "Change the name while keeping the same ID.",
      ),
      fields: [name],
      payload: { name: "Bruno" },
      status: 204,
    },
    {
      id: "events",
      group: log,
      title: l("Letzte Einträge", "Recent entries"),
      method: "GET",
      path: p + "/events",
      access: read,
      description: l(
        "Liest einzelne Einträge mit Zeit und, falls bekannt, Ort, neueste zuerst. Für reine Summenfreigaben nutze /stats.",
        "Fetch individual logs with a time and, if known, a location, newest first. For totals-only grants use /stats.",
      ),
      fields: [
        [
          "limit",
          "integer",
          l("1 bis 100 Einträge pro Seite. Ohne Angabe 10.", "1 to 100 entries per page. Defaults to 10."),
        ],
        [
          "offset",
          "integer",
          l("Anzahl der übersprungenen Einträge. Beginnt bei 0.", "Number of records to skip. Starts at 0."),
        ],
        [
          "next_offset",
          "integer?",
          l(
            "Als offset übernehmen. null bedeutet, dass es keine weitere Seite gibt.",
            "Use as the next offset. A null value means no more pages.",
          ),
        ],
        [
          "events[]",
          "array",
          l(
            "Einzelne Uhrzeiten und Orte. latitude und longitude sind null, wenn der Ort unbekannt ist. Es werden keine vollständigen Gassirouten aufgezeichnet.",
            "Each log records a time and point. latitude and longitude are null when the place is unknown. Full walk routes are not recorded.",
          ),
        ],
      ],
      response: { events: [row], next_offset: null },
    },
    {
      id: "data",
      group: log,
      title: l("Statistik & Daten", "Stats & data"),
      method: "GET",
      path: p + "/data",
      access: read,
      description: l(
        "Liefert alle sichtbaren Einträge, zugehörige Statistik und deine Rechte für diesen Hund.",
        "Return all visible entries, statistics and access rights for this dog.",
      ),
      fields: [
        [
          "stats",
          "object",
          l(
            "Heute, 7 und 30 Kalendertage in der angegebenen Zeitzone sowie Gesamtzahl.",
            "Today, 7 and 30 calendar days in the specified time zone, plus the total.",
          ),
        ],
        [
          "stats.last_poop",
          "object?",
          l(
            "Letzter Eintrag oder null, auch bei reiner Summenfreigabe.",
            "Latest entry or null when empty or limited to totals.",
          ),
        ],
        [
          "events[].editable",
          "boolean",
          l(
            "Wenn true, kannst du diesen Eintrag korrigieren oder löschen.",
            "When true, you can edit or delete the event.",
          ),
        ],
      ],
      response: {
        stats: {
          count_today: 1,
          count_7d: 1,
          count_30d: 1,
          count_total: 1,
          timezone: "Europe/Berlin",
          last_poop: row,
        },
        rights: { editor: true, access: "all", dog_limit: 0 },
        events: [{ ...row, editable: true }],
      },
    },
    {
      id: "stats",
      group: log,
      title: l("Tagesstatistik", "Daily stats"),
      method: "GET",
      path: p + "/stats",
      access: read,
      description: l(
        "Liefert Summen und die Anzahl je Kalendertag, ohne das Journal zu übertragen. Geeignet für Dashboards und regelmäßige Abfragen.",
        "Return totals and a count per calendar day without transferring the journal. Suited to dashboards and regular polling.",
      ),
      fields: [
        [
          "days",
          "integer",
          l("1 bis 90 Tage einschließlich heute. Ohne Angabe 30.", "1 to 90 days including today. Defaults to 30."),
        ],
        [
          "stats",
          "object",
          l(
            "Dieselben Summen wie in /data. Mit access own zählen nur eigene Einträge.",
            "The same totals as /data. With access own, only your own entries count.",
          ),
        ],
        [
          "stats.last_poop",
          "object?",
          l(
            "Letzter Eintrag oder null, auch bei reiner Summenfreigabe.",
            "Latest entry or null when empty or limited to totals.",
          ),
        ],
        [
          "days[].date",
          "YYYY-MM-DD",
          l(
            "Kalendertag in der angegebenen Zeitzone. Ältester zuerst, heute zuletzt.",
            "Calendar day in the specified time zone. Oldest first, today last.",
          ),
        ],
        [
          "days[].count",
          "integer",
          l("Anzahl der Einträge. Tage ohne Eintrag stehen mit 0.", "Number of entries. Days without any are 0."),
        ],
      ],
      response: {
        stats: {
          count_today: 1,
          count_7d: 1,
          count_30d: 1,
          count_total: 1,
          timezone: "Europe/Berlin",
          server_time: "2026-11-17T12:00:00Z",
          last_poop: row,
        },
        days: [
          { date: "2026-11-16", count: 0 },
          { date: "2026-11-17", count: 1 },
        ],
      },
    },
    {
      id: "add",
      group: log,
      title: l("Eintrag erstellen", "Create entry"),
      method: "POST",
      path: p + "/events",
      access: l("Gast mit Schreibrecht oder Schreibschlüssel", "Guest with write access or write key"),
      description: l(
        "Speichert einen Zeitstempel mit oder ohne Ort. Verwende für jeden neuen Eintrag eine neue UUID. Bei unbekanntem Ort beide Koordinaten und accuracy_m weglassen oder als null senden.",
        "Log a timestamp with or without a location. Use a new UUID for each new entry. If the place is unknown, omit both coordinates and accuracy_m or send them as null.",
      ),
      fields: [
        ["id", "UUID", l("Bei Wiederholung identisch lassen.", "Reuse the ID for retries.")],
        ...coordinates.map(
          ([field, type, text]): [string, string, string] =>
            field === "latitude" || field === "longitude" ? [field, "number?", text] : [field, type, text],
        ),
        ["source", "string", "manual / ios_shortcut"],
      ],
      note: l(
        "201 erstellt, 200 identische Wiederholung, 409 ID-Konflikt. Nur eine Koordinate oder accuracy_m ohne Ort ergibt 400. Ersetze die Beispieldaten vor dem Senden.",
        "201 created, 200 identical retry, 409 conflicting ID. A single coordinate or accuracy_m without a location returns 400. Replace sample data before sending.",
      ),
      payload: evt,
      status: 201,
      response: { status: "created", id },
    },
    {
      id: "edit",
      group: log,
      title: l("Eintrag ändern", "Edit entry"),
      method: "PATCH",
      path: p + "/events/{id}",
      access: edit,
      description: l(
        "Ändert einen bearbeitbaren Eintrag. Neue Koordinaten immer als Paar senden. So lässt sich auch ein fehlender Ort nachtragen. Ein vorhandener Ort kann nicht entfernt werden.",
        "Update an editable event. Always send both coordinates together. This also adds a missing location later. An existing location cannot be removed.",
      ),
      fields: coordinates,
      payload: { latitude: 53.56, longitude: 10.02 },
      status: 204,
    },
    {
      id: "delete",
      group: log,
      title: l("Eintrag löschen", "Delete entry"),
      method: "DELETE",
      path: p + "/events/{id}",
      access: edit,
      description: l(
        "Löscht den angegebenen Eintrag dauerhaft. Prüfe vorher die ID und editable in /data.",
        "Permanently delete the specified event. Check id and editable in /data first.",
      ),
      fields: [["id", "UUID", l("ID des zu löschenden Eintrags.", "ID of the event to delete.")]],
      status: 204,
    },
    {
      id: "devices",
      group: devices,
      title: l("Geräte auflisten", "List devices"),
      method: "GET",
      path: p + "/devices",
      access: edit,
      description: l(
        "Zeigt die Geräte deines Gastzugangs für diesen Hund. Zeiten sind Unix-Sekunden.",
        "List your guest devices for this dog. Times are Unix seconds.",
      ),
      fields: [
        ["status", "string", "pending / active / revoked / expired"],
        ["last_used", "integer?", l("Letzte erfolgreiche Übertragung.", "Last successful upload.")],
      ],
      response: {
        items: [{ id: key, name: "iPhone", status: "active", last_used: 1794904200 }],
        enabled: true,
      },
    },
    {
      id: "issue",
      group: devices,
      title: l("Gerät koppeln", "Pair device"),
      method: "POST",
      path: p + "/devices",
      access: edit,
      description: l(
        "Erstellt einen einmaligen Code für die manuelle Einrichtung des universellen Kurzbefehls. Höchstens 20 aktive Geräte und offene Codes pro Zugang und Hund.",
        "Issue a one-time code to install the universal shortcut manually. Up to 20 active devices and pending codes per grant and dog.",
      ),
      fields: [name],
      status: 201,
      payload: { name: "iPhone" },
      response: {
        id: key,
        code: "QL1 https://dogs.example.org p1_…",
        expires_at: 1794904800,
        now: 1794904200,
      },
    },
    {
      id: "revoke",
      group: devices,
      title: l("Gerät sperren", "Revoke device"),
      method: "DELETE",
      path: p + "/devices/{device}",
      access: edit,
      description: l(
        "Sperrt das Gerät oder den offenen Code. Bereits gespeicherte Einträge bleiben erhalten.",
        "Revoke a device or unused code. Existing entries are retained.",
      ),
      fields: [["device", "string", l("Geräte-ID aus items[].id.", "Device ID from items[].id.")]],
      status: 204,
    },
    {
      id: "pair",
      group: devices,
      title: l("Code einlösen", "Redeem code"),
      method: "POST",
      path: "/quick-log/pair",
      access: "p1_…",
      description: l(
        "Der Kurzbefehl tauscht nur den letzten Teil des Codes als Bearer einmalig gegen einen Geräteschlüssel ein.",
        "The shortcut uses the final part of the one-time code as a bearer to obtain a device key.",
      ),
      fields: [["Body", "text/plain", "QL1"]],
      payload: "QL1",
      response: "d1_…",
    },
    {
      id: "upload",
      group: devices,
      title: l("Warteschlange senden", "Send queue"),
      method: "POST",
      path: "/quick-log/events",
      access: "d1_…",
      description: l(
        "Überträgt die Warteschlange eines Geräts. Erst nach QL_OK lokal leeren.",
        "Upload the device queue. Clear local entries only after QL_OK.",
      ),
      fields: [["Body", "text/plain", "UUID|ISO-8601|latitude|longitude"]],
      payload: id + "|2026-11-17T08:30:00Z|53.55|10.01",
      response: "QL_OK",
    },
  ]
}
