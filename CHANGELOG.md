# Redeliste Live

Änderungen gegenüber der gemeinsamen Basis `6cee832`. Den Verlauf zeigt `git log --reverse --oneline 6cee832..redeliste-beamer`.

## Beamer im Vordergrund

- Die Leitung, die Teilnahme und die separate Beamerseite können das native Dokument-Bild-in-Bild-Fenster öffnen. Die Oberfläche unterscheidet es vom normalen Fenster und meldet fehlende Unterstützung oder eine Blockade.
- Die Projektion enthält die öffentliche Live-Ansicht mit eigener Verbindung und reagiert auf Größenänderungen. Der gezielte Chromium-Test prüft Öffnen, laufende Aktualisierungen, Schließen und die Rückkehr zur normalen Ansicht.

## Konfiguration und Anmeldung beim Start

- Der Container verlangt die zur Laufzeit eingebundene Konfigurationsdatei. Compose bindet sie schreibgeschützt ein und erstellt bei fehlendem Quellpfad kein Verzeichnis. Die Datei bleibt außerhalb des Images.
- UTF-8 mit und ohne BOM wird unterstützt. Die Browseranmeldung überträgt das Passwort als JSON, auch bei Unicode und Leerzeichen. Die bisherige Anmeldung per Header bleibt verfügbar.
- Ein zusätzlicher Chromium-Test prüft eigene Titel und beide Zugänge vor und nach einem Prozesswechsel. Die Anleitung beschreibt die Mount-Prüfung ohne Ausgabe der Zugangsdaten.

## Einstellungen während der Veranstaltung

- Die Leitung öffnet über das Zahnrad einen responsiven Dialog mit Tastatursteuerung. Änderungen erscheinen live in allen verbundenen Ansichten.
- Der Server prüft Berechtigung, Feldnamen, Datentypen, Wertebereiche und Teilnahmeadresse vor der Übernahme. Eine Versionsnummer schützt vor konkurrierenden Änderungen aus dem Dialog.
- Alle neun öffentlichen Einstellungen gelten nur im Arbeitsspeicher. Zurücksetzen stellt die Startwerte wieder her. Passwörter bleiben außerhalb der Einstellungsoberfläche.
- Das Redezeitbudget bleibt während des aktiven Beitrags erhalten. Das Deaktivieren der Uhr pausiert sie, das Ausblenden der Agenda erhält den aktuellen Punkt. Deaktivierte Flammen verlieren Zähler und Sperrfristen.

## Teilnahme und Moderation

- Normale Wortmeldungen und GO-Anträge bleiben nach dem Neuladen im selben Tab einzeln bedienbar. Der Server verhindert doppelte Meldungen desselben Typs je Sitzung.
- Die Leitung kann Namen bearbeiten, zum nächsten Beitrag wechseln (Alt+N) und Beiträge ans Ende stellen (Alt+S).
- Die gemeinsame Redezeituhr unterstützt Start, Pause, Reset, Verlängerung, Warnung und Überzeit. GO hat eine eigene Zeitvorgabe.
- Ein aktueller Tagesordnungspunkt und ein lokal erzeugter QR-Code für die Teilnahme sind optional. Die Einstellungen stehen in [README.md](README.md).

## Echtzeit und Datenschutz

- Die Ansichten kennzeichnen veraltete Daten und gleichen die Liste bei erneuter Verbindung vollständig ab. Schreibaktionen werden nicht automatisch wiederholt.
- WebSocket-Nachrichten werden geordnet mit begrenzter Parallelität und Zeitlimits verschickt. Reaktionen nutzen kompakte Nachrichten. Die monotone Sperrfrist ist unabhängig vom 60-Sekunden-Zähler.
- Pro Liste verwaltet ein einzelner Prozess den gesamten Veranstaltungszustand im RAM. Die Sitzung läuft nach acht Stunden oder bei einem Prozessneustart ab. Nur Rolle und zufälliger Token liegen im Sitzungsspeicher des Tabs. Details in [PRIVACY.md](PRIVACY.md).

## Betrieb und Tests

- Tailwind CSS und SortableJS liegen lokal bei. Python-Abhängigkeiten und npm-Lockdatei sind festgelegt. Die CI führt pytest und den Docker-Build aus.
- 21 automatisierte Tests und der Chromium-Test bestanden. Geprüft wurden unter anderem Rollenwechsel, Neuladen und Besitzzuordnung. Ein zusätzlicher Test mit zwei offenen Tabs bestätigte die Invalidierung beim Prozessneustart.
- Lokaler Lasttest mit 20 Meldungen, 100 Verbindungen, 25 Neuverbindungen und 30 Reaktionen. Die Zustellung an alle Clients dauerte im Median 3,89 ms, im 95. Perzentil 6,42 ms und maximal 7,99 ms. Messung auf Loopback ohne TLS.
- Compose-Schema und Caddy-Konfigurationen wurden geprüft. Docker-Laufzeit, externe CI, öffentliche Zertifikate, physischer QR-Scan und ein echtes Mobilgerät wurden nicht getestet.
