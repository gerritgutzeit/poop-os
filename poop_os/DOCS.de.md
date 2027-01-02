# POOP/OS 0.14.0

## Erste Einrichtung

Bei einer neuen Installation die App starten und über das Home-Assistant-Panel öffnen. MQTT, Gastzugang und Relay sind optional.

1. Deutsch oder Englisch wählen. Falls noch keine Verwaltung eingetragen ist, die angezeigte Home-Assistant-Benutzer-ID des gewünschten Kontos kopieren. In der App-Konfiguration unter **manager_user_id** eintragen, die Zeitzone prüfen, speichern und die App neu starten. Nur dieses Konto kann die Einrichtung abschließen. Gäste erhalten keinen Zugang zum Assistenten.
2. Den Namen des ersten Hundes eingeben. Die App übernimmt die konfigurierte Zeitzone für die Tagesgrenzen. Die Sprachauswahl ändert diese Einstellung nicht.
3. Das Profil mit der Wahl des nächsten Schrittes speichern. Die Übersicht startet das lokale Journal. Die anderen Optionen führen zu **System → Quick Log** oder **Sync**. Dadurch werden keine Dienste aktiviert und keine Daten freigegeben.

Die gewählte Sprache ist die Vorgabe der Installation. Über **DE / EN** lässt sie sich später je Browser ändern. Für den Gastzugang gilt zunächst die Browsersprache. Ein Sprachwechsel lässt Namen und Zeitstempel unverändert. Die Sprache der Home-Assistant-Konfiguration richtet sich nach Home Assistant. Die Sprachauswahl im Browser verändert bestehende MQTT-Entitäten nicht.

Der Zugriff auf das Journal im Home-Assistant-Panel ist auf das Verwaltungskonto begrenzt. Für den Seitenleisteneintrag ein Administratorkonto von Home Assistant verwenden. Der Gastzugang über den separaten HTTPS-Dienst hat eigene Berechtigungen.

## Update bestehender Installationen

Vor dem Update ein geschütztes App-Backup und die lokalen Quellen sichern. Eine vorhandene Datenbank überspringt den Assistenten auch dann, wenn ihr Journal leer ist. Die bisherige Kennung, Profile, Einträge, Geräte und MQTT-IDs bleiben bestehen. Vor einem Update die bestehende **manager_user_id** prüfen. Eine Installation aus einem anderen Repository hat einen eigenen Datenordner. Die alte Installation erst nach einem geprüften Umzug entfernen.

Bei neuen Installationen veröffentlicht die App nach der Einrichtung die drei MQTT-Sensoren des ersten Hundes mit den vorgeschlagenen IDs `sensor.poop_os_main_last_poop`, `sensor.poop_os_main_count_today` und `sensor.poop_os_main_count_total`. Eine Namensänderung ändert diese Kennungen nicht.

Die App nutzt die Zeitzone aus **timezone**. Zeitfenster 7 und 30 Tage schließen heute ein. Die vier hellen Kennzahlen und das Radar beziehen sich immer auf das ausgewählte Profil. Die Filter darunter wirken auf Diagramme, Karte und Journal. Ein Tag ohne Eintrag belegt keine Aktivität oder Inaktivität. Abstände werden zwischen aufeinanderfolgenden Treffern berechnet. Das stärkste Fenster umfasst drei volle Uhrzeitstunden einschließlich eines möglichen Tageswechsels. Das Radar zeigt Punkte um die Medianposition mit einem Radius, der mindestens 90 Prozent der Einträge mit Ort abdeckt. Alle Orte sind auf der Karte sichtbar. Nach deiner Zustimmung für diese Sitzung liefert OpenFreeMap Kartendaten und kann dabei den sichtbaren Kartenausschnitt sowie die IP-Adresse sehen.

Öffne über **Heute**, **7 Tage**, **30 Tage** oder **Gesamt** das gefilterte Journal. Tippe auf **Zeitpunkt**, um die Sortierung zu ändern, oder auf eine Zeile, um die Details zu sehen. Die Suche findet Datum, Uhrzeit, Quelle und ID. Die Verwaltung kann bis zu zehn Einträge auf der aktuellen Seite als JSON exportieren. Diese Datei kann genaue Standorte enthalten. Ein Seitenwechsel hebt die Auswahl auf.

**Im Journal anzeigen** öffnet die Einträge ohne Ort. Tippe erneut auf **ohne Ort**, um den Filter auszuschalten. Über **Bearbeiten** kannst du beide Koordinaten ergänzen oder nur die Zeit korrigieren. Löschen erfordert eine Bestätigung.

Ist der Ort bei einem nachgetragenen Eintrag unbekannt, **Ohne Ort speichern** wählen. Der Eintrag zählt in Summen, Diagrammen und Sensoren und steht im Journal als **Ort unbekannt**. Auf der Karte, im Radar und bei den Lieblingsorten fehlt er. Über **Korrigieren** lassen sich die Koordinaten später ergänzen. Kartenfreigaben in Sync lassen ihn aus. Quick Log erfasst immer einen Ort.

## Hunde verwalten

Als Verwalter öffnest du **Hunde** oder **System → Hunde verwalten**. Hier findest du deine eigenen Hunde und die Hunde deiner Gäste. Filtere nach Status, öffne ein Profil, ändere seinen Namen oder lade das Journal als JSON herunter. Der Export kann genaue Standorte enthalten. Hunde anderer Haushalte verwaltest du unter **Sync**.

**Deaktivieren** blendet den Hund in der Auswahl aus. Gastzugriff auf dieses Profil, Quick Log und ausgehende Aktualisierungen pausieren. Das Journal bleibt erhalten. MQTT-Sensoren erscheinen als nicht verfügbar. Gäste können weitere eigene Hunde weiter nutzen. Unter **System** kannst du den gesamten Gastzugang widerrufen. Inaktive Gastprofile zählen weiter zum Limit des Gastes.

**Reaktivieren** erhält die Profil- und Sensor-IDs. Gültige Zugänge, gekoppelte Geräte und laufende Freigaben werden wieder aktiv. Vorgemerkte Einträge können noch ankommen. Bereits versandte Kopien bleiben auch während der Pause bestehen.

**Löschen** erscheint erst nach dem Deaktivieren. Erstelle vorher eine Sicherung oder exportiere das Journal. Widerrufe ausgehende Freigaben unter **Sync** und übertrage den Widerruf. Hängen weitere Hunde an einem Gastzugang dieses Profils, bleibt es geschützt. Gib den aktuellen Namen zur Bestätigung ein. Dabei werden das lokale Journal, zugehörige Zugänge, Gerätekopplungen und die MQTT-Sensoren dieses Hundes entfernt. Sicherungen und Kopien bei anderen bleiben erhalten. Das Hauptprofil lässt sich umbenennen, es bleibt immer aktiv.

## Quick Log auf dem iPhone

Nach Einrichtung des HTTPS-Gastdienstes das eigene Hundeprofil auswählen oder als Gast mit Bearbeitungsrecht anmelden. Unter **System → Quick Log** das Gerät benennen, einen einmaligen Code kopieren und den signierten Kurzbefehl herunterladen. Der Download folgt der Sprache der App. Bereits importierte Kurzbefehle bleiben unverändert. Beim Import den ganzen Code einsetzen und innerhalb von zehn Minuten einmal online starten. Dieser erste Start koppelt das Gerät. Ab dem zweiten Start werden Zeit und Standort gespeichert.

**Widerrufen** sperrt eine einzelne Installation. Erneuern und Widerrufen eines Gastzugangs sperren auch dessen Geräte. Der Schreibschlüssel und unbestätigte Standorte liegen als Text im Kurzbefehle-Ordner, den iCloud zwischen Geräten synchronisieren kann. Für jeden Hund und jede separat verwaltete Installation einen eigenen Code anlegen. [Einrichtung, Warteschlange und Gerätedaten](shortcuts/README.de.md).

## Bestehende Geräte

- Der bisherige lokale Shortcut nutzt Port 8765 und POST /api/v1/poops. Sein Schlüssel bleibt auf das erste Profil beschränkt. Keine Weiterleitung über einen öffentlichen Proxy.
- Bestehende Hanni-Installationen behalten local_hanni_poop_map, GET /api/v1/stats und die Sensoren sensor.hanni_last_poop, sensor.hanni_poop_count_today und sensor.hanni_poop_count_total.
- Weitere lokale Profile erhalten eigene MQTT-Geräte. Für empfangene Profile ist dies je Freigabe freiwillig. Die Werte sind Momentaufnahmen vom angegebenen Zeitpunkt. Die Zähler beziehen sich auf die Zeitzone des Senders. Der Empfänger leitet keine Koordinaten über MQTT weiter.

## Gastzugang über Nginx Proxy Manager

1. Einen eigenen DNS-Namen wie hund.example.org auf den Proxy zeigen lassen. HTTPS mit gültigem Zertifikat und Force SSL einrichten. Der Proxy und die lokale Instanz gehören zum vertrauenswürdigen Bereich. Bei ungeschütztem Netz dazwischen einen verschlüsselten Transport einrichten.
2. In der App unter **public_url** den Ursprung ohne Pfad angeben, etwa https://hund.example.org. Unter Netzwerk den Gast-Port 8766/tcp einem freien lokalen Host-Port zuordnen. Neu starten. Ohne gültige HTTPS-Adresse startet der Gastdienst nicht.
3. Im Nginx Proxy Manager den Proxy Host auf HTTP, die interne HA-Adresse und diesen Gast-Port richten. Nur der Proxy soll auf den Gast-Port zugreifen können. Keine direkte Routerfreigabe von 8099, 8123, 8765 oder 8766. Keine Weiterleitung der HA-Oberfläche. Caching ausschalten, Anfragen begrenzen, keine Authorization-Header oder Inhalte protokollieren. Der Gastdienst akzeptiert maximal 4096 Byte pro Schreibanfrage und bis zu 64 KiB für den Quick-Log-Stapel.
4. Über Mobilfunk im privaten Browser prüfen, dass die Anmeldeseite erscheint, /api/v2/profiles ohne Schlüssel 401 liefert und /api/v1/setup nicht erreichbar ist.
5. Das freizugebende Hundeprofil auswählen und unter **System → Freigeben** die Sichtbarkeit einstellen. Zur Auswahl stehen Summen, nur Beiträge des Gastes oder alle Einträge mit Zeit und Ort. Zum reinen Lesen den Haken für Eintragen und Ändern ausgeschaltet lassen.
6. Unter **Eigene Hunde des Gastes** die Anzahl erlaubter Profile wählen. Für einen Gast, der Hanni sehen und einen eigenen Hund verwalten soll, **Alle Einträge mit Zeit und Ort**, kein Schreibrecht und **Bis zu 1 Hund** wählen. Nur den Gastschlüssel privat weitergeben. Der Gast meldet sich damit auf der Gastseite an und legt unter **System → Meine Hunde** ein Profil an. Über die Hundeauswahl oben wechselt er zwischen den Profilen.
7. Unter **Erteilte Zugänge → Rechte** lassen sich bestehende Zugänge anpassen. Neue und bestehende Gäste erhalten standardmäßig kein Kontingent. Wird das Limit gesenkt, bleiben bereits angelegte Profile zugänglich. Beim Entzug des Schreibrechts für den geteilten Hund werden dessen Gastgeräte und gesonderter Schreibschlüssel gesperrt. Bei erneutem Schreibrecht Quick Log neu koppeln. Für einen neuen manuellen Schreibschlüssel den Zugang erneuern.
8. Der Gast kann eigene Hunde umbenennen, Quick Log einrichten und alle Einträge dieser Hunde korrigieren oder löschen, auch die vom Betreiber angelegten. Der Betreiber verwaltet die Hunde mit und erhält bei aktivem MQTT deren lokale Sensoren. Die Verwaltung von Freigaben, Sync und Export bleibt beim Betreiber. Die gesamte Freigabe einschließlich aller Gastprofile gilt bis zum Ablauf oder Widerruf. Beim Erneuern bleiben die Profile erhalten, bisherige Schlüssel und Geräte werden gesperrt. Ein Widerruf löscht keine Profile oder Einträge beim Betreiber. Bereits kopierte Daten bleiben beim Empfänger.

## Hund für einen Freund

Unter **System → Freund einladen** gibst du den Namen des Gastes, den Hund und die Laufzeit ein. Das neue Profil ist unabhängig von deinen bisherigen Hunden. Ihr könnt es beide umbenennen und alle seine Einträge ändern oder löschen. Die zusätzliche Lesefreigabe deines ersten Hundes ist freiwillig und zeigt alle Zeitpunkte und genauen Standorte. Du kannst sie unter **Verwalten** jederzeit entfernen.

Teile die Einladung mit Gastseite und Gastschlüssel privat. Gib den separaten API-Leseschlüssel getrennt weiter. Er erlaubt ausschließlich Abrufe für den neuen Hund. **Leseschlüssel ersetzen** lässt die Geräte verbunden. **Gastzugang erneuern** verlängert den Zugang auf 90 Tage und ersetzt beide Schlüssel. Der Gast muss seine Geräte neu koppeln. **Widerrufen** sperrt Schlüssel und Geräte, das Journal bleibt erhalten.

Mit dem [optionalen Mac-Helfer](shortcuts/SIGNING.md) kannst du eine persönliche Datei signieren und privat teilen. Der Empfänger öffnet sie auf dem iPhone und startet sie innerhalb der angezeigten Frist einmal online. Erst der nächste Start erfasst einen Eintrag. Alternativ koppelt der Gast sein Gerät über **System → Quick Log**.

Die deutsche und englische API-Referenz ist am Gastdienst unter `/api-docs` erreichbar. Der Link in der Freigabe setzt die Hunde-ID als Fragment ein. Er enthält keine Schlüssel. Die Seite arbeitet mit Beispieldaten. Dashboards können über `GET /api/v2/dogs/{dog}/stats` Summen und Tageswerte abfragen, ohne das Journal zu laden. Lies [die Gast-API](shortcuts/README.de.md#gast-api) für Details.

## Poop Sync

Unter **Sync → Haushalte** die öffentlichen Schlüssel beider Haushalte über einen zweiten Kanal prüfen und gegenseitig hinzufügen. Für den Austausch gibt es zwei Möglichkeiten.

- **Hier hosten** nutzt einen eigenen HTTPS-Proxy auf App-Port 8787. In der App-Konfiguration `relay_host_url` setzen, `relay_url` und `relay_token` leer lassen und neu starten. Unter **Sync → Serverfreigabe** aktivieren und den anderen Haushalt einladen. Der eigene Haushalt nutzt das Postfach direkt.
- **Server nutzen** verbindet die App mit einem eingeladenen Haushalt oder einem eigenständigen Linux-Server mit Docker Compose. Die HTTPS-Adresse als `relay_url` und den persönlichen Token als `relay_token` hinterlegen, `relay_host_url` leer lassen und neu starten.

Wer den externen Server betreibt, kann ab 0.7.0 die [Einladungsverwaltung aktivieren](relay/README.de.md#einladungen-über-eine-home-assistant-app-verwalten). Unter **Sync → Einladungen & Zugänge** den geprüften öffentlichen Schlüssel des anderen Haushalts hinzufügen, **Einladen** wählen und die Einladung vertraulich weitergeben. Den Verwaltungsschlüssel ausschließlich beim Betreiber hinterlegen.

Ohne Konfiguration bleibt der Dienst aus. Die Gastseite auf 8766 bleibt getrennt. Eine Einladung gibt noch keine Daten frei. Die vollständige [Anleitung für Home Assistant und Docker](relay/README.de.md) beschreibt Proxy, Einladungen und Betrieb.

Den eigenen Hund wählen und einzeln entscheiden, welche Summen, letzter Zeitpunkt und welche Kartengenauigkeit sichtbar sein sollen. Die Summen sind zusammen eine Option. Karten enthalten alle Orte ohne direkte Zuordnung zu Uhrzeiten. Grobe Karten runden beide Koordinaten auf zwei Dezimalstellen. Auch daraus oder aus Veränderungen zwischen Übertragungen lassen sich Gewohnheiten ableiten. Im Einmalmodus bleibt es bei der Momentaufnahme. Fortlaufende Freigaben werden etwa minütlich auf Änderungen geprüft und mindestens täglich erneuert. Unter Sync aktualisieren, um den neuesten Stand sofort abzurufen.

Widerrufen sendet eine verschlüsselte Löschmeldung. Der Empfänger muss das Relay erreichen und die Meldung vor Ablauf der Aufbewahrung abholen. Bereits kopierte Orte, Gerätehistorie, Backups oder Offline-Kopien können nicht zurückgerufen werden. Der Empfänger kann geteilte Daten unter Sync durch Entfernen des Haushalts löschen. Eigene Freigaben an diesen Haushalt müssen zuvor widerrufen und übertragen sein.

## Sicherung

Das Update von einer Version vor 0.13.0 baut die Journaltabelle um, damit Einträge ohne Ort möglich sind. Versionen vor 0.13.0 starten zwar mit der aktualisierten Datenbank, aber Anfragen und Kartenfreigaben schlagen fehl, sobald sie einen solchen Eintrag enthält. Vor dem Update sichern und für einen Rückweg diese Sicherung einspielen.

SQLite und der private Sync-Schlüssel liegen im App-Datenverzeichnis. App-Backups vertraulich behandeln. JSON und CSV enthalten genaue Orte und sind kein vollständiger Ersatz für das App-Backup. Bei notwendigem Rückbau zuerst neue Einträge exportieren, den alten Quellordner wiederherstellen und die gesicherte App-Version mit ihren Daten gezielt zurückspielen. Nicht gleichzeitig zwei Instanzen mit derselben Sync-Identität betreiben.
