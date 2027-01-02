<!-- Generated from the in-app reference. Run node --experimental-strip-types docs/api/generate.mjs -->

[← POOP/OS](../../README.de.md) · [English](README.md)

# POOP/OS · Gast-API v2

Rufe das Journal deines Hundes ab und nutze die Einträge in deinen eigenen Apps. Für die erste Anfrage brauchst du nur den Schlüssel aus deiner Einladung.

Die interaktive Referenz mit Beispielen für cURL, Python und Node.js findest du unter `/api-docs` auf deiner Gastadresse. Die Beispiele hier zeigen Testdaten und gekürzte Antworten.

<a id="start"></a>

## Schnellstart

**1. Profile abrufen.** Ersetze die Beispieldomain durch die HTTPS-Gastadresse aus deiner Einladung. Starte Bash und gib den Leseschlüssel erst an der verdeckten Eingabeaufforderung ein.

```bash
BASE="https://dogs.example.org/api/v2"
read -rs -p "Token: " TOKEN && echo
curl -fsS -H "Authorization: Bearer $TOKEN" "$BASE/profiles"
```

**2. Die letzten fünf Einträge lesen.** Kopiere die passende `id` aus `dogs` in die Variable `DOG`. Bei `access: stats` verwende stattdessen [Statistik & Daten](#data).

```bash
DOG="a61b0f31be1943f0985454b23540d002"
curl -fsS -H "Authorization: Bearer $TOKEN" "$BASE/dogs/$DOG/events?limit=5&offset=0"
unset TOKEN
```

## Endpunkte

[Authentifizierung](#auth) · [Fehlercodes](#errors) · Basis für alle Pfade `/api/v2`

| Bereich | HTTP | Details |
| --- | --- | --- |
| Hundeprofile | `GET /profiles` | [Profile auflisten](#profiles) |
| Hundeprofile | `POST /dogs` | [Hund anlegen](#dog-create) |
| Hundeprofile | `PATCH /dogs/{dog}` | [Hund umbenennen](#rename) |
| Journal | `GET /dogs/{dog}/events` | [Letzte Einträge](#events) |
| Journal | `GET /dogs/{dog}/data` | [Statistik & Daten](#data) |
| Journal | `GET /dogs/{dog}/stats` | [Tagesstatistik](#stats) |
| Journal | `POST /dogs/{dog}/events` | [Eintrag erstellen](#add) |
| Journal | `PATCH /dogs/{dog}/events/{id}` | [Eintrag ändern](#edit) |
| Journal | `DELETE /dogs/{dog}/events/{id}` | [Eintrag löschen](#delete) |
| Geräte | `GET /dogs/{dog}/devices` | [Geräte auflisten](#devices) |
| Geräte | `POST /dogs/{dog}/devices` | [Gerät koppeln](#issue) |
| Geräte | `DELETE /dogs/{dog}/devices/{device}` | [Gerät sperren](#revoke) |
| Geräte | `POST /quick-log/pair` | [Code einlösen](#pair) |
| Geräte | `POST /quick-log/events` | [Warteschlange senden](#upload) |

<a id="auth"></a>

## Authentifizierung

Sende pro Anfrage genau einen Schlüssel im HTTP-Header Authorization. Verwende HTTPS und halte Schlüssel aus Links, Screenshots und Protokollen heraus.

> Beim Erneuern eines Gastzugangs verfallen auch seine Geräte und Leseschlüssel. Der Leseschlüssel kann einzeln ersetzt werden.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `Gast` | `Bearer` | Anmeldung und Aktionen gemäß Freigabe. Eigene Hunde können vollständig verwaltet werden. |
| `Lesen` | `r1_…` | Nur GET für Profile, Daten, Statistik und Einträge des eigenen Hundes. Keine Geräte, zusätzlichen Hunde oder Änderungen. |
| `Schreiben` | `Bearer` | Optionaler Schreibschlüssel einer normalen Freigabe. Nur POST auf /dogs/{dog}/events. |
| `Kopplung` | `p1_…` | Einmalig für /quick-log/pair. Regulär 10 Minuten, in einer persönlichen Datei maximal 24 Stunden. |
| `Gerät` | `d1_…` | Nur zum Übertragen von Einträgen über /quick-log/events. |

[↑ Schnellstart](#start)

<a id="profiles"></a>

## Profile auflisten

`GET /profiles` · Gast- oder Leseschlüssel

Liefert die für deinen Schlüssel sichtbaren Hunde und ihre Berechtigungen.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `dogs[].id` | `string` | Stabile Hunde-ID für alle weiteren Aufrufe. |
| `access` | `string` | stats für Summen, own für eigene Beiträge, all für das ganze Journal. |
| `editor` | `boolean` | Darf Einträge anlegen und eigene Beiträge bearbeiten. |
| `managed` | `boolean` | Darf das Profil umbenennen und alle seine Beiträge bearbeiten. |
| `dog_limit` | `integer` | Obergrenze für selbst angelegte Hunde. |

**Antwort** · `200`

```json
{
  "dogs": [
    {
      "id": "a61b0f31be1943f0985454b23540d002",
      "name": "Bruno",
      "access": "all",
      "editor": true,
      "managed": true
    }
  ],
  "guest": true,
  "manager": false,
  "dog_limit": 0,
  "timezone": "Europe/Berlin"
}
```

[↑ Schnellstart](#start)

<a id="dog-create"></a>

## Hund anlegen

`POST /dogs` · Gastschlüssel mit freiem Hundelimit

Erstellt ein eigenes Profil, wenn der Betreiber zusätzliche Hunde erlaubt hat.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `name` | `string` | 1 bis 48 Zeichen ohne äußere Leerzeichen. |

**Anfrage** · `application/json`

```json
{
  "name": "Bruno"
}
```

**Antwort** · `200`

```json
{
  "id": "a61b0f31be1943f0985454b23540d002"
}
```

[↑ Schnellstart](#start)

<a id="rename"></a>

## Hund umbenennen

`PATCH /dogs/{dog}` · Gastschlüssel für einen eigenen Hund

Ändert den Namen. Die Hunde-ID bleibt unverändert.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `name` | `string` | 1 bis 48 Zeichen ohne äußere Leerzeichen. |

**Anfrage** · `application/json`

```json
{
  "name": "Bruno"
}
```

**Antwort** · `204`

[↑ Schnellstart](#start)

<a id="events"></a>

## Letzte Einträge

`GET /dogs/{dog}/events` · Gast- oder Leseschlüssel

Liest einzelne Einträge mit Zeit und, falls bekannt, Ort, neueste zuerst. Für reine Summenfreigaben nutze /stats.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `limit` | `integer` | 1 bis 100 Einträge pro Seite. Ohne Angabe 10. |
| `offset` | `integer` | Anzahl der übersprungenen Einträge. Beginnt bei 0. |
| `next_offset` | `integer?` | Als offset übernehmen. null bedeutet, dass es keine weitere Seite gibt. |
| `events[]` | `array` | Einzelne Uhrzeiten und Orte. latitude und longitude sind null, wenn der Ort unbekannt ist. Es werden keine vollständigen Gassirouten aufgezeichnet. |

**Antwort** · `200`

```json
{
  "events": [
    {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z"
    }
  ],
  "next_offset": null
}
```

[↑ Schnellstart](#start)

<a id="data"></a>

## Statistik & Daten

`GET /dogs/{dog}/data` · Gast- oder Leseschlüssel

Liefert alle sichtbaren Einträge, zugehörige Statistik und deine Rechte für diesen Hund.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `stats` | `object` | Heute, 7 und 30 Kalendertage in der angegebenen Zeitzone sowie Gesamtzahl. |
| `stats.last_poop` | `object?` | Letzter Eintrag oder null, auch bei reiner Summenfreigabe. |
| `events[].editable` | `boolean` | Wenn true, kannst du diesen Eintrag korrigieren oder löschen. |

**Antwort** · `200`

```json
{
  "stats": {
    "count_today": 1,
    "count_7d": 1,
    "count_30d": 1,
    "count_total": 1,
    "timezone": "Europe/Berlin",
    "last_poop": {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z"
    }
  },
  "rights": {
    "editor": true,
    "access": "all",
    "dog_limit": 0
  },
  "events": [
    {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z",
      "editable": true
    }
  ]
}
```

[↑ Schnellstart](#start)

<a id="stats"></a>

## Tagesstatistik

`GET /dogs/{dog}/stats` · Gast- oder Leseschlüssel

Liefert Summen und die Anzahl je Kalendertag, ohne das Journal zu übertragen. Geeignet für Dashboards und regelmäßige Abfragen.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `days` | `integer` | 1 bis 90 Tage einschließlich heute. Ohne Angabe 30. |
| `stats` | `object` | Dieselben Summen wie in /data. Mit access own zählen nur eigene Einträge. |
| `stats.last_poop` | `object?` | Letzter Eintrag oder null, auch bei reiner Summenfreigabe. |
| `days[].date` | `YYYY-MM-DD` | Kalendertag in der angegebenen Zeitzone. Ältester zuerst, heute zuletzt. |
| `days[].count` | `integer` | Anzahl der Einträge. Tage ohne Eintrag stehen mit 0. |

**Antwort** · `200`

```json
{
  "stats": {
    "count_today": 1,
    "count_7d": 1,
    "count_30d": 1,
    "count_total": 1,
    "timezone": "Europe/Berlin",
    "server_time": "2026-11-17T12:00:00Z",
    "last_poop": {
      "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
      "latitude": 53.55,
      "longitude": 10.01,
      "occurred_at": "2026-11-17T08:30:00Z",
      "source": "manual",
      "accuracy_m": null,
      "created_at": "2026-11-17T08:30:25Z",
      "updated_at": "2026-11-17T08:30:25Z"
    }
  },
  "days": [
    {
      "date": "2026-11-16",
      "count": 0
    },
    {
      "date": "2026-11-17",
      "count": 1
    }
  ]
}
```

[↑ Schnellstart](#start)

<a id="add"></a>

## Eintrag erstellen

`POST /dogs/{dog}/events` · Gast mit Schreibrecht oder Schreibschlüssel

Speichert einen Zeitstempel mit oder ohne Ort. Verwende für jeden neuen Eintrag eine neue UUID. Bei unbekanntem Ort beide Koordinaten und accuracy_m weglassen oder als null senden.

> 201 erstellt, 200 identische Wiederholung, 409 ID-Konflikt. Nur eine Koordinate oder accuracy_m ohne Ort ergibt 400. Ersetze die Beispieldaten vor dem Senden.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `id` | `UUID` | Bei Wiederholung identisch lassen. |
| `latitude` | `number?` | Breitengrad von −90 bis 90. |
| `longitude` | `number?` | Längengrad von −180 bis 180. |
| `accuracy_m` | `number?` | Optionale Genauigkeit in Metern, mindestens 0. |
| `occurred_at` | `ISO 8601` | Datum und Uhrzeit mit Zeitzone. Antworten verwenden UTC. |
| `source` | `string` | manual / ios_shortcut |

**Anfrage** · `application/json`

```json
{
  "id": "c5df35c7-b643-44e1-b738-a93d24e50b15",
  "latitude": 53.55,
  "longitude": 10.01,
  "occurred_at": "2026-11-17T08:30:00Z",
  "source": "manual"
}
```

**Antwort** · `201`

```json
{
  "status": "created",
  "id": "c5df35c7-b643-44e1-b738-a93d24e50b15"
}
```

[↑ Schnellstart](#start)

<a id="edit"></a>

## Eintrag ändern

`PATCH /dogs/{dog}/events/{id}` · Gastschlüssel mit Schreibrecht

Ändert einen bearbeitbaren Eintrag. Neue Koordinaten immer als Paar senden. So lässt sich auch ein fehlender Ort nachtragen. Ein vorhandener Ort kann nicht entfernt werden.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `latitude` | `number` | Breitengrad von −90 bis 90. |
| `longitude` | `number` | Längengrad von −180 bis 180. |
| `accuracy_m` | `number?` | Optionale Genauigkeit in Metern, mindestens 0. |
| `occurred_at` | `ISO 8601` | Datum und Uhrzeit mit Zeitzone. Antworten verwenden UTC. |

**Anfrage** · `application/json`

```json
{
  "latitude": 53.56,
  "longitude": 10.02
}
```

**Antwort** · `204`

[↑ Schnellstart](#start)

<a id="delete"></a>

## Eintrag löschen

`DELETE /dogs/{dog}/events/{id}` · Gastschlüssel mit Schreibrecht

Löscht den angegebenen Eintrag dauerhaft. Prüfe vorher die ID und editable in /data.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `id` | `UUID` | ID des zu löschenden Eintrags. |

**Antwort** · `204`

[↑ Schnellstart](#start)

<a id="devices"></a>

## Geräte auflisten

`GET /dogs/{dog}/devices` · Gastschlüssel mit Schreibrecht

Zeigt die Geräte deines Gastzugangs für diesen Hund. Zeiten sind Unix-Sekunden.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `status` | `string` | pending / active / revoked / expired |
| `last_used` | `integer?` | Letzte erfolgreiche Übertragung. |

**Antwort** · `200`

```json
{
  "items": [
    {
      "id": "b20fa1d83b57418d97d61b41e4eb4ceb",
      "name": "iPhone",
      "status": "active",
      "last_used": 1794904200
    }
  ],
  "enabled": true
}
```

[↑ Schnellstart](#start)

<a id="issue"></a>

## Gerät koppeln

`POST /dogs/{dog}/devices` · Gastschlüssel mit Schreibrecht

Erstellt einen einmaligen Code für die manuelle Einrichtung des universellen Kurzbefehls. Höchstens 20 aktive Geräte und offene Codes pro Zugang und Hund.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `name` | `string` | 1 bis 48 Zeichen ohne äußere Leerzeichen. |

**Anfrage** · `application/json`

```json
{
  "name": "iPhone"
}
```

**Antwort** · `201`

```json
{
  "id": "b20fa1d83b57418d97d61b41e4eb4ceb",
  "code": "QL1 https://dogs.example.org p1_…",
  "expires_at": 1794904800,
  "now": 1794904200
}
```

[↑ Schnellstart](#start)

<a id="revoke"></a>

## Gerät sperren

`DELETE /dogs/{dog}/devices/{device}` · Gastschlüssel mit Schreibrecht

Sperrt das Gerät oder den offenen Code. Bereits gespeicherte Einträge bleiben erhalten.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `device` | `string` | Geräte-ID aus items[].id. |

**Antwort** · `204`

[↑ Schnellstart](#start)

<a id="pair"></a>

## Code einlösen

`POST /quick-log/pair` · p1_…

Der Kurzbefehl tauscht nur den letzten Teil des Codes als Bearer einmalig gegen einen Geräteschlüssel ein.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `Body` | `text/plain` | QL1 |

**Anfrage** · `text/plain`

```text
QL1
```

**Antwort** · `200`

```text
d1_…
```

[↑ Schnellstart](#start)

<a id="upload"></a>

## Warteschlange senden

`POST /quick-log/events` · d1_…

Überträgt die Warteschlange eines Geräts. Erst nach QL_OK lokal leeren.

| Feld | Typ | Beschreibung |
| --- | --- | --- |
| `Body` | `text/plain` | UUID\|ISO-8601\|latitude\|longitude |

**Anfrage** · `text/plain`

```text
c5df35c7-b643-44e1-b738-a93d24e50b15|2026-11-17T08:30:00Z|53.55|10.01
```

**Antwort** · `200`

```text
QL_OK
```

[↑ Schnellstart](#start)

<a id="errors"></a>

## Fehlercodes

Prüfe zuerst den HTTP-Status. Bei einer fehlgeschlagenen Übertragung dieselbe Eintrags-ID erneut verwenden.

| HTTP | Status | Abhilfe |
| --- | --- | --- |
| `400` | `Bad Request` | Felder, Koordinaten und Zeitformat prüfen. |
| `401` | `Unauthorized` | Schlüssel fehlt, ist abgelaufen oder gesperrt. |
| `403` | `Forbidden` | Aktion nicht freigegeben. Schlüsseltyp prüfen. |
| `404` | `Not Found` | Hund oder Eintrag nicht sichtbar. |
| `409` | `Conflict` | ID bereits mit anderen Daten belegt oder Gerätelimit erreicht. |
| `413` | `Too Large` | Maximal 4 KiB je Anfrage, bei Quick Log 64 KiB. |
| `429` | `Rate Limit` | Retry-After beachten. Der Gastdienst teilt sich 600 Anfragen pro Minute. |

**Antwort** · `403`

```json
{
  "error": {
    "code": "denied",
    "message": "Keine Berechtigung."
  }
}
```

[↑ Schnellstart](#start)
