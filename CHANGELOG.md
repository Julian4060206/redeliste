# Redeliste Live

Änderungen gegenüber der gemeinsamen Basis `6cee832`. Den Verlauf zeigt `git log --reverse --oneline 6cee832..redeliste-de`.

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
- Zehn automatisierte Tests und der Chromium-Test bestanden. Geprüft wurden unter anderem Rollenwechsel, Neuladen und Besitzzuordnung. Ein zusätzlicher Test mit zwei offenen Tabs bestätigte die Invalidierung beim Prozessneustart.
- Lokaler Lasttest mit 20 Meldungen, 100 Verbindungen, 25 Neuverbindungen und 30 Reaktionen. Die Zustellung an alle Clients dauerte im Median 2,87 ms, im 95. Perzentil 4,78 ms und maximal 7,11 ms. Messung auf Loopback ohne TLS.
- Compose-Schema und Caddy-Konfigurationen wurden geprüft. Docker-Laufzeit, externe CI, öffentliche Zertifikate, physischer QR-Scan und ein echtes Mobilgerät wurden nicht getestet.
