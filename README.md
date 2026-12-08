# Haushaltshelden für Home Assistant

Die Integration verbindet Home Assistant mit deinem Haushaltshelden-Konto.

## Installation

1. Öffne [das Repository in Home Assistant](https://my.home-assistant.io/redirect/hacs_repository/?owner=JoghurtJulian&repository=haushaltshelden-home-assistant&category=integration). Du kannst es auch in HACS unter **Benutzerdefinierte Repositories** als Integration hinzufügen. Im Home Assistant Marketplace kannst du dieselbe GitHub-URL als benutzerdefiniertes Repository hinzufügen.
2. Installiere **Haushaltshelden** und starte Home Assistant neu.
3. Wähle **Einstellungen → Geräte & Dienste → Integration hinzufügen → Haushaltshelden**. Öffne den Freigabelink und bestätige in Haushaltshelden mit Passkey oder Authenticator. Home Assistant verbindet sich automatisch.

Bei einer älteren Kopplung öffne das Menü der Integration und wähle **Neu konfigurieren**, um den erweiterten Zugriff zu bestätigen.

## Funktionen

- **Heutige Aufgaben:** Sensor mit gemeinsamen, eigenen und von Haushaltsmitgliedern freigegebenen Aufgaben, fälligen Routinen und Daily Missions, Zuständigkeit und Erledigungsstatus.
- **Einkaufsliste:** native To-do-Liste. Du kannst Einträge anlegen, bearbeiten, abhaken und entfernen.
- **Vorräte:** Sensor mit Status und Mengen. Nutze unter **Entwicklerwerkzeuge → Aktionen** die Aktion **Vorrat ändern**, um Bestände zu pflegen. Gib den vorhandenen Produktnamen oder die ID aus dem Vorratssensor an. Verknüpfte Einkäufe aktualisieren den Bestand.
- **Kalender:** gemeinsame Einzeltermine lesen, anlegen, ändern und löschen.
- **Essensplan:** eigener Kalender mit Tageszeiten in der Beschreibung.

Haushaltshelden ist die gemeinsame Datenquelle. Änderungen aus Home Assistant werden direkt gespeichert. Home Assistant liest Änderungen aus der App etwa alle 60 Sekunden ein.

## Verbindung trennen

Klicke in **Haushaltshelden → Einstellungen → Verbindungen → Home Assistant** auf **Verbindung trennen**. Der Zugriff endet sofort. Wenn du die Geräte und Entitäten entfernen möchtest, entferne anschließend den Eintrag in Home Assistant.

## Zugriff im Haushalt

Eine persönliche Aufgabenzuordnung wird nur mit der eigenen Kopplung oder nach freiwilliger Freigabe durch die betreffende Person sichtbar. Berücksichtige die Nutzerrechte deiner Home-Assistant-Instanz, wenn du dort gemeinsame Daten oder eigene Aufgaben anzeigst.
