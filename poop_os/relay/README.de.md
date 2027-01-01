# Poop Sync · Server einrichten

Zwei oder mehr unabhängige POOP/OS-Installationen können sich über ein gemeinsames Postfach (Relay) verschlüsselte Momentaufnahmen schicken. Die Verwaltung entscheidet für jeden Hund und jeden Empfänger, was übertragen wird. Eine Servereinladung allein gibt keine Hundedaten frei.

| Standort des Servers | Wer bekommt einen Token? | Wer verwaltet Zugänge? |
| --- | --- | --- |
| A · Home-Assistant-App | Jeder eingeladene Haushalt. Der Gastgeber verbindet sich intern. | Der Gastgeber unter **Sync → Serverfreigabe** |
| B · Linux mit Docker Compose | Jeder Haushalt, auch der des Betreibers | Der Betreiber per `manage.py` oder über eine autorisierte App |

Wähle für eine Gruppe einen gemeinsamen Server. Eine App kann jeweils einen Server nutzen oder selbst hosten. Wer nur als Gast auf einer fremden Installation mitarbeitet, braucht dafür keinen Sync-Server. Gastzugänge und iPhone-Kurzbefehle bleiben auf dem bisherigen Gastdienst.

## Vorbereiten

1. Beide Haushalte richten ihre eigene App mit eigener Verwaltung ein. Unter **Sync → Haushalte** den öffentlichen Schlüssel kopieren. Er besteht aus 64 kleinen Hexadezimalzeichen. Die Schlüssel müssen verschieden sein. Private Schlüssel und App-Datenbanken bleiben im jeweiligen Haushalt.
2. Beide Seiten vergleichen die vollständigen öffentlichen Schlüssel über einen zweiten Kanal und fügen den jeweils anderen Haushalt mit Anzeigenamen und geprüftem Schlüssel hinzu.
3. Eine eigene HTTPS-Adresse ohne Pfad wählen, zum Beispiel `https://sync.example.org`. Sie muss sich von der Gastadresse unterscheiden. DNS und Zertifikat am Reverse-Proxy einrichten. Die Proxy-Ziele und Tests stehen unten.

## A · Server in Home Assistant

1. In der App-Konfiguration des Gastgebers `manager_user_id` prüfen. `relay_host_url` auf die neue HTTPS-Adresse setzen. `relay_url` und `relay_token` leer lassen. Ohne Host-Adresse startet kein zusätzlicher Webdienst.
2. Den HTTPS-Proxy intern auf die App über HTTP und Port **8787** richten. Ist die App über das interne Netz des Proxys erreichbar, kann die Portzuordnung in Home Assistant leer bleiben. Andernfalls unter **Netzwerk** einen Port für `8787/tcp` zuordnen und den Zugriff auf den Proxy beschränken. Die Gastseite nutzt weiterhin **8766**.
3. Speichern und die App neu starten. Beim ersten Start ist das Postfach pausiert. In der App **Sync → Serverfreigabe → Server aktivieren** wählen. Die Entscheidung bleibt über Neustarts erhalten.
4. Beim geprüften Haushalt **Einladen** wählen. Die App zeigt den Token einmal an. Adresse und Token vertraulich an genau diesen Haushalt übermitteln. Danach **Ausblenden** wählen. Bei Verlust **Token erneuern**. Der alte Token wird dadurch sofort ungültig.
5. Die eingeladenen Haushalte führen den Abschnitt **Als Teilnehmer verbinden** aus. Der Gastgeber braucht keinen eigenen Token.

**Pausieren** unterbricht den Austausch für alle. Zugänge und Pakete bleiben gespeichert, die Aufbewahrungsfrist läuft weiter. Um den Port zu schließen, die Freigabe pausieren, die Host-Adresse und gegebenenfalls die Portzuordnung entfernen, die App neu starten und den Proxy-Eintrag zurücknehmen.

## B · Eigenständiger Linux-Server

Voraussetzung ist Docker mit Compose. Alle Befehle im entpackten Ordner `relay` mit der Datei `compose.yaml` ausführen. Für einen lokalen Build genügt das ZIP. Es sind weder Home Assistant noch eine Python-Installation auf dem Linux-Host nötig.

```bash
docker compose up -d --build
docker compose ps
```

Lade für einen Offline-Start das passende [Docker-Archiv](https://github.com/gerritgutzeit/poop-os/releases/tag/v0.9.0) für **amd64** oder **arm64** neben den Ordner `relay`. Prüfe den SHA-256-Wert anhand von `SHA256SUMS`. Für ARM64 im Beispiel den Dateinamen anpassen. Bei öffentlichem Paket reicht `docker compose pull` gefolgt von `docker compose up -d --no-build`.

```bash
docker load -i ../poop-sync-relay-0.9.0-linux-amd64.tar.gz
docker compose up -d --no-build --pull never
```

Der Dienst bindet standardmäßig nur an `127.0.0.1:8787`. Er startet mit leerer Zugangsliste. Für beide Teilnehmer je einen Token erstellen. Die Platzhalter durch die geprüften öffentlichen Schlüssel ersetzen.

```bash
docker compose exec -T relay python manage.py invite SCHLUESSEL_HAUSHALT_A
docker compose exec -T relay python manage.py invite SCHLUESSEL_HAUSHALT_B
docker compose exec -T relay python manage.py list
```

Jeder Aufruf von `invite` gibt genau einen geheimen Token aus. Vertraulich übergeben und die Ausgabe aus Terminalprotokollen heraushalten. Die Liste zeigt nur öffentliche Schlüssel und den letzten Zugriff in UTC. Änderungen gelten sofort.

```bash
docker compose exec -T relay python manage.py rotate SCHLUESSEL_HAUSHALT_A
docker compose exec -T relay python manage.py revoke SCHLUESSEL_HAUSHALT_B
```

`rotate` ersetzt den bisherigen Token und gibt einen neuen aus. `revoke` sperrt den Haushalt und löscht seine Postfächer in beiden Richtungen. Vor einer erneuten Einladung aktive Freigaben auf den beteiligten Apps prüfen.

### Einladungen über eine Home-Assistant-App verwalten

Ab Version 0.7.0 kann der Linux-Betreiber genau **einem** registrierten Haushalt die Verwaltung übertragen. Bei einer frischen Installation reicht zunächst der normale Zugang für den Betreiber. Weitere Haushalte lassen sich danach in der App einladen. Der Betreiber zählt zu den 32 möglichen Haushalten. Eine vorhandene Datenbank aus Version 0.6.0 im selben Volume wird automatisch erweitert.

1. App und Server aktualisieren. Vorher das Volume und die App sichern. Prüfen, dass der eigene Haushalt bereits mit `relay_url` und `relay_token` verbunden ist.
2. Am HTTPS-Proxy zusätzlich POST auf `/v1/admin/households` zulassen. `Authorization` und `X-Poop-Admin` weiterreichen. Header und Antworten weder protokollieren noch zwischenspeichern. Das interne HTTP-Netz zwischen Proxy und Server muss vertrauenswürdig sein.
3. Im Relay-Ordner auf dem Linux-Rechner den eigenen geprüften öffentlichen Schlüssel einsetzen.

```bash
docker compose exec -T relay python manage.py admin EIGENER_OEFFENTLICHER_SCHLUESSEL
```

4. Den einmal ausgegebenen Wert nur beim Betreiber unter `relay_admin_token` speichern. Den bestehenden `relay_token` beibehalten, die App neu starten. Der Verwaltungsschlüssel bleibt im Backend. Auch App-Backups entsprechend schützen.
5. Als Verwaltung **Sync → Einladungen & Zugänge → Haushalt hinzufügen** öffnen. Den öffentlichen Schlüssel des Empfängers über einen zweiten Kanal vergleichen, mit Anzeigenamen hinzufügen und **Einladen** wählen. Nur **Einladung kopieren** an den Empfänger vertraulich übergeben und den Token anschließend ausblenden. Die Nachricht enthält Serveradresse, persönlichen Zugang und öffentlichen Schlüssel des Absenders. Die Zwischenablage kann zwischen Geräten synchronisiert werden.
6. Der Empfänger führt **Als Teilnehmer verbinden** aus. Unter **Sync** lassen sich letzter Zugriff, Tokenwechsel und Sperre verwalten. Eine Einladung teilt noch keine Hundedaten. Die App kann den eigenen Betreiberzugang weder ändern noch sperren.

Der Befehl `admin` ersetzt auch bei Wiederholung den bisherigen Verwaltungsschlüssel. `docker compose exec -T relay python manage.py admin-off` entzieht die Verwaltung sofort. Danach `relay_admin_token` in der App leeren und neu starten. Normale Sync-Zugänge bleiben bestehen. Die Sperrung des Betreiberhaushalts per CLI entfernt seine Verwaltungsrechte ebenfalls. Bei einer Verbindungsunterbrechung zuerst in der App aktualisieren. Falls der Zugang bereits angelegt wurde und der Token fehlt, **Token erneuern** wählen.

### Proxy-Ziele für Docker

- Ein HTTPS-Proxy direkt auf dem Linux-Host erreicht den Dienst per HTTP unter `127.0.0.1:8787`.
- Läuft Nginx Proxy Manager als Container auf demselben Docker-Host, das bestehende gemeinsame Docker-Netz in `.env` angeben. Den folgenden Beispielnamen ersetzen. Bei späteren Compose-Aufrufen, die Container erstellen oder ändern, ebenfalls beide Compose-Dateien angeben.

```bash
# In .env eintragen
NPM_NETWORK=mein_proxy_netz

# Im Terminal ausführen
docker compose -f compose.yaml -f compose.npm.yaml up -d --build
```

Im Proxy Host als Ziel HTTP, Host `poop-sync-relay` und Port **8080** eintragen. Für das geladene Image kann `--build` durch `--no-build --pull never` ersetzt werden.

- Bei einem Proxy auf einem anderen Gerät ist Loopback unerreichbar. Einen privaten Tunnel verwenden, die Bindung in Compose auf dessen private IP beschränken und nur dem Proxy Zugriff erlauben. Alternativ einen HTTPS-Proxy auf dem Linux-Host betreiben.

### Alte Docker-Installation mit allow.json aktualisieren

Vor dem Update die bisherige Instanz stoppen und das **gesamte** Volume `messages`, die bisherige Compose-Konfiguration und `allow.json` sichern. Projektname und Volume beibehalten. Das neue Compose verwendet die Datenbank `/data/relay.db` im selben Volume. Beim Start ergänzt der Dienst die bestehende Datenbank. Die bisherige statische Liste einmal in die neue Datenbank übernehmen.

```bash
docker compose up -d --build
docker compose exec -T relay python manage.py import-allowlist < allow.json
docker compose exec -T relay python manage.py list
```

Der Import übernimmt die bisherigen Token-Prüfwerte in einer Transaktion. Bei doppelten Schlüsseln oder mehr als 32 Haushalten bricht er ab. Den alten `ALLOWLIST`-Eintrag und dessen Bind-Mount nur im bisherigen Betriebsmodus verwenden. Nach erfolgreicher Prüfung die Datei vertraulich archivieren. Für einen Rückbau auch die gesicherte Datenbank wiederherstellen. `docker compose down -v` löscht das Volume.

## HTTPS und Verbindung prüfen

Für beide Betriebsarten eine eigene Domain mit gültigem Zertifikat und erzwungenem HTTPS verwenden. Nur den Proxy von außen erreichbar machen. Die Schnittstelle braucht GET und PUT unter `/v1/boxes` einschließlich Unterpfaden. Authorization und den Antwort-Header `X-Poop-Household` weiterreichen, Caching ausschalten, Anfragen begrenzen und maximal 2.000.000 Bytes je Paket zulassen (in Nginx etwa `client_max_body_size 2m;`). Keine Header, Inhalte oder URLs mit Schlüsseln protokollieren.

```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://sync.example.org/v1/boxes
```

Ohne Token wird **401** erwartet. **404** deutet auf ein falsches Ziel oder einen falschen Pfad hin. **502** deutet auf einen für den Proxy unerreichbaren Dienst hin. Mit gültigem Token liefert ein pausierter Server **503**. Der optionale Verwaltungsendpunkt braucht zusätzlich POST und zwei Zugangsschlüssel.

## Als Teilnehmer verbinden

1. Die gemeinsame HTTPS-Adresse in `relay_url` und den persönlichen Token in `relay_token` eintragen. `relay_host_url` leer lassen. Speichern und die App neu starten.
2. Unter **Sync** aktualisieren. Beide Seiten müssen den jeweils anderen Haushalt mit geprüftem Schlüssel kennen.
3. Zuerst mit einem Testhund einmalig nur Summen teilen. Der Empfänger aktualisiert **Sync** und prüft das Ergebnis. Optional letzten Zeitpunkt und grobe oder genaue Karte auswählen. Fortlaufende Freigaben werden etwa minütlich geprüft und bei aktivem Sender mindestens täglich erneuert. Für die Gegenrichtung eine eigene Freigabe erstellen.
4. Die empfangenen Ansichten sind schreibgeschützt. MQTT-Sensoren lassen sich pro empfangenem Hund aktivieren.
5. Für einen regulären Widerruf zuerst die Datenfreigabe widerrufen, dann Sender und Empfänger nacheinander synchronisieren und die Entfernung prüfen. Erst danach den Serverzugang sperren. Eine sofortige Sperre verwirft auch ausstehende Löschmeldungen. Beim integrierten Server enden damit auch die lokalen Freigaben an diesen Haushalt. Bereits kopierte Daten, Backups oder Offline-Kopien können bestehen bleiben.

## Daten und Grenzen

Die App verschlüsselt die Inhalte lokal mit PyNaCl Box zwischen vorab geprüften Schlüsseln. Der Server sieht öffentliche Schlüssel, Übertragungszeiten und Paketgrößen. Der Proxy sieht IP-Adressen. Der Betreiber kann Nachrichten verzögern oder zurückhalten. Es gibt keine Forward Secrecy. Wer den privaten Schlüssel erlangt, kann auch alte gespeicherte Nachrichten entschlüsseln. App-Backups und Server-Backups vertraulich behandeln.

Der Server speichert Token-Prüfwerte sowie je Freigabe nur den letzten verschlüsselten Stand. Es gibt höchstens 32 eingeladene Haushalte und 64 Postfächer je Haushaltspaar und Richtung einschließlich Widerrufen. Pakete laufen nach 31 Tagen ab und werden beim nächsten Start, Schreiben oder Listenabruf entfernt. Bereits empfangene Momentaufnahmen bleiben lokal verfügbar. Speicherplatz und Zertifikatsablauf überwachen. Nach Wiederherstellung eines älteren Backups kann eine neue Freigabe nötig sein.
