![POOP/OS · Hundejournal für Home Assistant](docs/images/poop-os.svg)

[English](README.md) · [Einrichtung](poop_os/DOCS.de.md) · [Quick Log](poop_os/shortcuts/README.de.md) · [Gast-API](docs/api/README.de.md) · [Poop Sync](poop_os/relay/README.de.md)

# POOP/OS

Wann war das letzte Geschäft? POOP/OS speichert ein eigenes Journal pro Hund auf deinem Home Assistant. Beim Spaziergang genügt nach der Einrichtung ein Tastendruck auf dem iPhone. Zu Hause kannst du Zeiten, Wochentage und Orte vergleichen.

**0.14.0 · Beta** · Home Assistant OS · Deutsch und Englisch

Vor dem Test bestehende Installationen sichern. Die Repository-App hat einen eigenen Datenordner. Vor dem Wechsel die [Hinweise zur Übernahme](poop_os/DOCS.de.md#update-bestehender-installationen) lesen.

[![Repository zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fgerritgutzeit%2Fpoop-os)

## Installation auf Home Assistant OS

1. Über den Button oder unter **Einstellungen → Apps → App installieren → ⋮ → Repositories** die Adresse `https://github.com/gerritgutzeit/poop-os` hinzufügen.
2. **POOP/OS** installieren, starten und als Home-Assistant-Administrator öffnen.
3. Die angezeigte ID unter **Konfiguration → manager_user_id** eintragen, Zeitzone prüfen, speichern und neu starten. Sprache und ersten Hund wählen.

Für amd64 und aarch64. Zum Einstieg können alle externen Ports geschlossen bleiben.

## Ein Freund ohne Home Assistant

[Eigenes Hundeprofil einrichten](poop_os/DOCS.de.md#hund-für-einen-freund) und die Gastseite privat teilen. Der [API-Schnellstart](docs/api/README.de.md#start) zeigt, wie du die [letzten fünf Einträge](docs/api/README.de.md#events) oder die [Statistik](docs/api/README.de.md#stats) abrufst. Interaktive Beispiele findest du unter `/api-docs` auf deiner Gastadresse.

## Einladung eines Freundes annehmen

1. Unter **Sync → Haushalte** den eigenen öffentlichen Schlüssel an den Gastgeber schicken. Beide Schlüssel über einen zweiten Kanal vergleichen.
2. In der App-Konfiguration `relay_url` und `relay_token` aus der Einladung eintragen. `relay_admin_token` und `relay_host_url` leer lassen. Speichern und neu starten.
3. Unter **Sync** den anderen Haushalt mit seinem geprüften Schlüssel hinzufügen und aktualisieren. Zum Test zuerst nur Summen für einen Testhund einmalig teilen. Eine Einladung allein gibt keine Einträge frei.

[Anleitung für Poop Sync](poop_os/relay/README.de.md)

![Übersicht mit erfundenen Testdaten für Milo](docs/images/desktop.png)

## Häufige Fragen

**Was sieht ein eingeladener Haushalt?** Eine Einladung liefert den persönlichen Serverzugang. Welche Daten pro Hund geteilt werden, entscheidest du anschließend.

**Braucht mein Freund Home Assistant?** Für den eigenen Sync-Haushalt ja. Über die Gastseite kannst du alternativ ein Profil für ihn verwalten. Als Gastgeber hast du technischen Zugriff auf seine Einträge.

**Wann verlassen Daten die Instanz?** Karten werden erst nach deiner Zustimmung geladen. OpenFreeMap sieht dann deine IP und den Kartenausschnitt. Der Kurzbefehl speichert Schlüssel und ausstehende Standorte im Kurzbefehle-Ordner. iCloud kann diese Dateien synchronisieren. MQTT, Backups, Exporte und Freigaben können weitere Kopien erzeugen.

**Die App fehlt im Store.** Home Assistant OS, Architektur, Repository-Adresse und Zugriff auf das Containerpaket prüfen. Fehler beim Download stehen im Supervisor-Protokoll. Zugangsdaten und Orte vor dem Teilen entfernen.

[Änderungen](poop_os/CHANGELOG.de.md) · [Datenschutz und Sicherheit](SECURITY.md) · [GNU AGPL-3.0-only](LICENSE)
