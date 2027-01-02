## 0.14.0

- Die Übersicht öffnet die passenden Einträge zu jeder Kennzahl. Die neue Hundeauswahl und getrennte Schaltflächen für Gastrechte erleichtern die Verwaltung auf kleinen Bildschirmen.
- Im Journal nach Datum, Uhrzeit, Quelle oder ID suchen, Einträge sortieren, aufklappen, bearbeiten und einzeln löschen. Die Verwaltung kann ausgewählte Zeilen einer Seite als JSON exportieren.
- „Ohne Ort“ zeigt alle Einträge mit fehlender Position. Über „Bearbeiten“ lassen sich beide Koordinaten nachtragen. Sind keine Orte vorhanden, führt die Karte direkt zum Journal.
- Enthält die Änderungen aus 0.11.2 bis 0.13.1 einschließlich Statistik-API, optionalem Ort und aktualisierten Abhängigkeiten. Vor dem Update sichern. Beim ersten Start von einer Version vor 0.13.0 wird die Journaltabelle neu aufgebaut. Für einen Rückweg die Sicherung wiederherstellen.

## 0.13.1

- Web-Abhängigkeiten innerhalb ihrer Hauptversionen aktualisiert, darunter Vue und MapLibre. Der Bau nutzt Node 24.
- Künftige Aktualisierungen der Abhängigkeiten kommen gesammelt in einem monatlichen Pull Request. Verhalten, Daten und API bleiben unverändert.

## 0.13.0

- Einträge ohne Ort speichern, wenn der Ort unbekannt ist. Das geht in der Oberfläche und über POST /api/v2/dogs/{dog}/events. Die Koordinaten lassen sich später ergänzen.
- Einträge ohne Ort zählen in Summen, Diagrammen und Sensoren und stehen im Journal als Ort unbekannt. Karte, Radar und geteilte Karten lassen sie aus. Exporte enthalten leere Koordinaten.
- Quick Log und die ältere lokale Shortcut-Schnittstelle verlangen weiterhin einen Ort.
- Vor dem Update sichern. Die Journaltabelle wird umgebaut und behält alle Einträge. Versionen vor 0.13.0 kommen mit Einträgen ohne Ort nicht zurecht. Für einen Rückweg die Sicherung einspielen.

## 0.12.0

- Summen und die Anzahl je Tag für die letzten 1 bis 90 Tage über GET /api/v2/dogs/{dog}/stats abrufen. Dashboards müssen nicht mehr das ganze Journal laden.
- Der Abruf folgt den bestehenden Zugriffsrechten und funktioniert mit dem separaten Leseschlüssel. Daten und Speicherformat bleiben unverändert.

## 0.11.2

- Drei ungenutzte Bausteine der Oberfläche entfernt. Verhalten, Daten und API bleiben unverändert.

## 0.11.1

- Karte und Standortauswahl bleiben nach der Zustimmung in Home Assistant und auf der Gastseite sichtbar. Die Karte lädt weiterhin erst nach Zustimmung.

## 0.11.0

- Unter Hunde lassen sich eigene und gehostete Hunde überblicken, umbenennen, exportieren, deaktivieren und reaktivieren.
- Das Hauptprofil ist geschützt. Weitere Hunde können erst nach Deaktivierung und Namensbestätigung gelöscht werden. Abhängige Gastprofile und ausstehende Sync-Widerrufe verhindern die Löschung.
- Alle bisherigen Profile bleiben aktiv. Die zusätzliche Statustabelle erhält Einträge, Schlüssel, Kopplungen und MQTT-IDs. Vor dem Update sichern.

## 0.10.1

- Einen Freund mit eigenem Hund, Gastzugang und separatem API-Leseschlüssel einladen. Das erste Profil lässt sich optional zum Lesen freigeben.
- Personalisierte iPhone-Kurzbefehle optional auf einem Mac signieren. Die manuelle Kopplung bleibt verfügbar.
- API-Beispiele unter System kopieren und die neuesten Einträge über GET /api/v2/dogs/{dog}/events seitenweise abfragen.
- Vor dem Update sichern. Die zusätzliche Tabelle für Freundeszugänge lässt bestehende Profile, Rechte, Geräte und MQTT-Kennungen unverändert.

## 0.9.0

- Erste öffentliche Beta für Home Assistant OS. Das Repository lässt sich über den Button oder den App Store eintragen. Bestehende Installationen vor einem Wechsel sichern und bis zur geprüften Übernahme behalten.
- Kurzanleitung für eingeladene Haushalte und Prüfungen der Images für AMD64 und ARM64. Der eigene Sync-Server bleibt optional.
- Docker-Archive und Prüfsummen zum Download. Einladungen, Profile und MQTT-Kennungen behalten ihr Format.

## 0.8.0

- Eigenes Repository mit englischer und deutscher Anleitung, neutraler App-Kennung und automatischem Bau der beiden Container.
- Neue Installationen verwenden poop_os.db. Bestehende Datenbanken und Sensoren behalten ihre Kennungen.
- Journal im Panel nur für das Verwaltungskonto. Karten werden erst nach Zustimmung geladen. Öffentliche Schnittstellen haben Anfragelimits.

## 0.7.0

- Externe Poop-Sync-Server lassen sich über **Sync → Einladungen & Zugänge** verwalten. Der Linux-Betreiber kann einen Haushalt dazu berechtigen.
- Einladungen mit Serveradresse, persönlichem Token und öffentlichem Schlüssel kopieren. Letzten Zugriff anzeigen, Token erneuern und Haushalte sperren.
- Bestehende Sync-Verbindungen funktionieren weiterhin ohne Verwaltungsrechte. Die Freigabe von Hundedaten erfolgt separat.

## 0.6.0

- Poop Sync als optionaler Server in der App mit eigenem Port 8787. Standardmäßig aus. Verwaltung auf Deutsch und Englisch unter **Sync → Serverfreigabe**.
- Serverzugang und Datenfreigaben getrennt verwalten. Geprüfte Haushalte einladen, Token erneuern, Zugriff sperren und den Austausch pausieren.
- Eigenständiger Linux-Container mit Docker Compose, optionalem Nginx-Proxy-Manager-Netz und lokaler Verwaltung per `manage.py`. Bestehende Postfächer und Token-Prüfwerte können übernommen werden.

## 0.5.0

- Neuer dreistufiger Assistent für Sprache, Verwaltung, erstes Hundeprofil und optionale Verbindungen.
- Deutsch und Englisch für die App, Gastseite, Zeitangaben und signierten iPhone-Kurzbefehle. Sprache pro Browser umschaltbar.
- Neutrale MQTT-Kennungen für neue Installationen. Bestehende Datenbanken behalten Profile und Entitäten und überspringen den Assistenten.

## 0.4.0

- Sichtbarkeit und Schreibrecht für den geteilten Hund getrennt vom Kontingent für eigene Gastprofile einstellbar. Bestehende Zugänge behalten ihre Rechte.
- Gastprofile mit eigener Geräteverwaltung und Quick Log. Die Verwaltung kann Zugänge nachträglich anpassen.
- Anleitung und optionale Docker-Netzwerkkonfiguration für Nginx Proxy Manager ergänzt.

## 0.3.0

- Universellen signierten iPhone-Kurzbefehl für Verwaltung und Gäste mit Schreibrecht integriert.
- Einrichtung mit einmaligem Code, Geräteübersicht und Widerruf pro Hund ergänzt. Die Kopplung erzeugt keinen Eintrag.
- Quick Log speichert ausstehende Standorte in einer Datei und sendet sie beim nächsten Eintrag erneut. Der Server erkennt Wiederholungen.
- Datenbank um Geräteschlüssel als Prüfsummen und Empfangsbestätigungen ergänzt. Der bisherige lokale Kurzbefehl bleibt verwendbar.

## 0.2.2

- Schreibweise im Footer auf g.utze.it korrigiert.

## 0.2.1

- Lokalen Supervisor-Socket für MQTT und Portinformationen bevorzugen.

## 0.2.0

- POOP/OS mit Übersicht, Radar, Journal, acht Auswertungen und verbundenen Filtern.
- Mehrere Hunde, Migration des bisherigen Profils und kompatible Sensoren.
- Separater Gast-Port und API mit widerrufbaren, hundebezogenen Rechten.
- Optionaler, verschlüsselter Poop Sync mit eigenem Relay und MQTT-Freigaben.
- Verwaltung benötigt die konfigurierte manager_user_id. Vor dem Update sichern.

# Changelog

## 0.1.0

- Erste Version der Home-Assistant-App.
- Ingress-Dashboard mit Karte, geografischen Gruppen und manuellem Eintrag.
- Externer Schreibendpunkt mit Token für den iPhone-Kurzbefehl.
- MQTT Discovery für letztes Geschäft, Anzahl heute und Gesamtzahl.
