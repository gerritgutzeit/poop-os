# POOP/OS Quick Log für das iPhone

Für Deutsch und Englisch steht jeweils eine signierte, universelle Datei bereit. Die gewählte Sprache bestimmt den Download. Bereits installierte Kurzbefehle funktionieren weiter. Für die Kopplung muss der HTTPS-Zugang über den Gastdienst eingerichtet sein. Das funktioniert auch für eigene Hunde ohne Gastkonto. Bei einer reinen LAN-Installation bleibt der bisherige lokale Weg über Port 8765 verfügbar.

## Einrichten

1. In Home Assistant das Hundeprofil wählen oder als Gast auf der Gastseite anmelden. **System → Quick Log** öffnen.
2. Einen Gerätenamen vergeben, **Code erstellen** antippen und den vollständigen Code kopieren. Die angezeigte HTTPS-Adresse muss zum vertrauten Betreiber gehören. Der Code ist einmalig und maximal zehn Minuten gültig. Er erscheint nur bis zum Verlassen der Seite, Ablauf, Widerruf oder Verbrauch.
3. **Kurzbefehl laden**, die Datei auf dem iPhone öffnen und den Code bei der Importfrage einsetzen. Bei Problemen mit dem Download im eingebetteten Browser direkt in Safari den Pfad `/quick-log.shortcut` an der HTTPS-Adresse des Gastdienstes aufrufen. Für Englisch gilt der Pfad `/quick-log-en.shortcut`. Die Dateien enthalten keine individuellen Zugangsdaten.
4. Einmal online starten, den gewünschten Server prüfen und die benötigten Zugriffe erlauben. Die erste Ausführung koppelt das Gerät. In der Geräteliste erscheint **Verbunden**. Falls der Code verbraucht wurde, aber das Speichern fehlschlug, den Zugang widerrufen und mit einem neuen Code erneut importieren.
5. Den Kurzbefehl nach dem Hund benennen, auf den Home-Bildschirm oder die Aktionstaste legen. Jeder weitere Start erfasst die aktuelle Uhrzeit und den Standort. Bei mehreren Hunden je einen getrennten Kurzbefehl einrichten und beim erneuten Import beide Kopien behalten.

## Geräte und Datenschutz

- Die Verwaltung sieht alle Geräte des ausgewählten Hundes. Gäste sehen nur die Geräte ihres eigenen Zugangs. Pro Hund und Zugang sind bis zu 20 offene oder aktive Geräte möglich. Jede Installation erhält ausschließlich Schreibrecht für neue Einträge. Lesen, Bearbeiten und Löschen laufen über das Konto.
- **Widerrufen** sperrt den einzelnen Code oder Schlüssel. Erneuern oder Widerrufen einer Gastfreigabe sperrt auch alle zugehörigen Geräteschlüssel. Mit Ablauf des Gastzugangs enden die Rechte automatisch. Bestehende Einträge bleiben erhalten.
- Der Server speichert nur Prüfsummen der zufälligen Schlüssel. Der importierte Kurzbefehl behält den verbrauchten Code zur Dateizuordnung. Der Kurzbefehle-Ordner enthält den Geräteschlüssel und noch nicht bestätigte Standorte als Textdateien mit dem Präfix `POOP-OS-`. iCloud Drive kann diese Dateien auf andere Geräte desselben Apple-Accounts übertragen. Kopien mit denselben Dateien nutzen denselben Zugang. Geräte sind benannte Installationen ohne Hardwarebindung. Für getrennten Widerruf pro Installation neu koppeln. Den Ordner und eingerichtete Kurzbefehle vertraulich behandeln.
- Nach dem Widerruf werden die Dateien auf dem iPhone nicht fernüberwacht oder gelöscht. Nicht mehr benötigte Schlüssel- und Warteschlangendateien selbst entfernen. Den zugehörigen Dateinamen bestimmt der Hash des Einrichtungscodes. Vor dem Löschen prüfen, ob alle gewünschten Einträge angekommen sind.
- Vor der Übertragung wird der Eintrag mit unveränderlicher ID in einer Datei gespeichert. Fehlt die Antwort, bleiben die Daten bis zur Bestätigung erhalten. Der nächste reguläre Eintrag sendet sie mit. Jeder neue Start erzeugt einen weiteren Eintrag. Keine parallelen Starts, da sie dieselbe Datei nutzen. Bei fehlendem Standort wird kein neuer Eintrag erzeugt. Offline-Erfassung setzt einen verfügbaren Kurzbefehle-Ordner und funktionierende Standortbestimmung voraus.
- Nach Bestätigung ersetzt der Kurzbefehl den Dateiinhalt durch `QL1`. Das Gerät erhält keine Liste der gespeicherten Orte. Der Server behält je Gerät ID und Prüfsumme empfangener Ereignisse, damit eine Wiederholung gelöschte oder korrigierte Einträge nicht wiederherstellt.

## Quick-Log-Protokoll

Die Anmeldedaten gehören ausschließlich in den HTTP-Header `Authorization: Bearer <Wert>`. Die Einrichtung liefert `QL1 <HTTPS-Ursprung> <Einmalschlüssel>`. Für das Koppeln wird nur der letzte Teil als Bearer verwendet.

| Pfad | Funktion |
| --- | --- |
| GET /quick-log.shortcut | Deutsche Vorlage über Ingress oder Gastdienst |
| GET /quick-log-en.shortcut | Englische Vorlage über Ingress oder Gastdienst |
| GET /api/v2/dogs/{dog}/devices | Liste ohne Schlüssel, Status und Zeiten in Unix-Sekunden |
| POST /api/v2/dogs/{dog}/devices | JSON mit Feld `name`, Antwort mit Einmalcode und Ablaufzeit |
| DELETE /api/v2/dogs/{dog}/devices/{id} | Gerät oder noch offenen Code sperren |
| POST /api/v2/quick-log/pair | Nur Gastdienst. Eintausch von `p1_…` gegen `d1_…` als Text |
| POST /api/v2/quick-log/events | Nur Gastdienst. Geräteschlüssel, UTF-8-Text bis 64 KiB, Bestätigung `QL_OK` |

Jede Zeile enthält `UUID|ISO-8601-Zeit mit Zeitzone|Breitengrad|Längengrad`. Punkt und Komma sind als Dezimalzeichen möglich. Leere Zeilen und die Markierung `QL1` werden ignoriert. Der ganze Stapel wird gemeinsam gespeichert. Gültige Wiederholungen mit identischen Daten zählen einmal. Bei einer widersprüchlichen ID wird der gesamte Stapel mit 409 abgewiesen. Eine ungültige Zeile ergibt 400, ein ungültiger Schlüssel 401, ein zu großer Stapel 413. In solchen Fällen die Ursache beheben, bevor weitere Einträge in der Datei gesammelt werden.

## Neue Version auf einem Mac signieren

Für normale Installationen ist kein Mac nötig. Nur bei Änderungen an der Vorlage im App-Ordner mit Python 3 und der macOS-App Kurzbefehle eine neue Datei erstellen. Apple erhält beim Signieren eine Kopie der generischen Vorlage. Nur die leere Vorlage signieren und verteilen.

```bash
workdir="$(mktemp -d)"
python3 shortcuts/build_quick_log.py > "$workdir/POOP-OS-Quick-Log.shortcut"
plutil -lint "$workdir/POOP-OS-Quick-Log.shortcut"
shortcuts sign --mode anyone --input "$workdir/POOP-OS-Quick-Log.shortcut" --output "$workdir/signed.shortcut"
shasum -a 256 "$workdir/POOP-OS-Quick-Log.shortcut" "$workdir/signed.shortcut"
```

Nach Prüfung `signed.shortcut` unter `frontend/public/POOP-OS-Quick-Log.shortcut` ablegen und beide SHA-256-Werte in `shortcuts/checksums.json` aktualisieren. Die Tests erkennen Abweichungen zwischen den geprüften Dateien und dem Paket. Den tatsächlichen Import und den vollständigen Ablauf auf iOS vor dem öffentlichen Release testen. [Apple-Handbuch zum Signieren](https://support.apple.com/de-at/guide/shortcuts-mac/-apd455c82f02/mac).

Für die englische Version beim Erzeugen zusätzlich `--language en` angeben. Separat signieren und unter `frontend/public/POOP-OS-Quick-Log-EN.shortcut` ablegen. In der Prüfsummendatei die Einträge `template_en` und `signed_en` aktualisieren.

## Persönliche Datei

Mit einem [eigenen Signier-Mac](SIGNING.md) kannst du unter **System → Freund einladen** oder **Verwalten** eine private Datei erzeugen. Der Einmalcode ist bereits eingesetzt. Die Datei nur dem vorgesehenen Gast geben. Der erste Start koppelt das Gerät für diesen Hund. Die Frist beträgt maximal 24 Stunden. Apple erhält die Datei samt Code zur Prüfung.

## Gast-API

Öffne `/api-docs` auf der Gastadresse. Die Suche findet Endpunkte nach Pfad, Methode oder Titel. Alle Beispiele sind in cURL, Python und Node.js verfügbar. Schlüssel immer lokal einsetzen. Der separate Leseschlüssel eines Freundes erlaubt nur GET für Profile, Daten, Statistik und Einträge seines eigenen Hundes. Das gilt auch bei einer zusätzlichen Lesefreigabe für den ersten Hund.

`GET /api/v2/dogs/{dog}/events?limit=5&offset=0` liefert die fünf neuesten sichtbaren Einträge. `limit` akzeptiert 1 bis 100 und ist standardmäßig 10. Für die nächste Seite den Wert aus `next_offset` als `offset` übernehmen. Bei `null` ist die letzte Seite erreicht. Die Reihenfolge kann sich durch neue Einträge ändern. Für reine Summenfreigaben stehen `/stats` und `/data` zur Verfügung.

Alle Pfade beziehen sich auf den konfigurierten HTTPS-Ursprung. API-Anfragen verwenden Authorization mit dem Schema Bearer. Der Schlüssel für die Gastseite darf entsprechend der Freigabe lesen und eigene Daten verwalten. Der separate Shortcut-Schlüssel kann ausschließlich erstellen.

| Methode und Pfad | Bedeutung |
| --- | --- |
| GET /api/v2/profiles | Freigegebene und eigene Hunde mit individuellen Rechten |
| POST /api/v2/dogs | Eigenes Profil im Rahmen des Kontingents anlegen, JSON mit name |
| PATCH /api/v2/dogs/{dog} | Eigenes Profil umbenennen, JSON mit name |
| GET /api/v2/dogs/{dog}/data | stats und events, abhängig von der Sichtbarkeit |
| GET /api/v2/dogs/{dog}/stats?days=30 | Summen und Anzahl je Tag für 1 bis 90 Tage, ohne das Journal |
| POST /api/v2/dogs/{dog}/events | Beispiel-JSON, 201 bei Anlage, 200 bei Wiederholung, 409 bei Konflikt. Bei unbekanntem Ort beide Koordinaten weglassen |
| PATCH /api/v2/dogs/{dog}/events/{id} | Eigene Einträge korrigieren oder einen Ort nachtragen, latitude und longitude zusammen oder occurred_at, optional accuracy_m |
| DELETE /api/v2/dogs/{dog}/events/{id} | Eigenen Eintrag löschen |

Änderungen und Löschungen liefern 204. Fremde Profile und unzulässige Änderungen liefern 404, ein ungültiger Schlüssel 401, fehlende Rechte 403. Für die eigenen Beiträge nach einem Schlüsselwechsel „Erneuern“ verwenden.
