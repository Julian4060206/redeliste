# Datenschutz und Sitzungen

Pro Veranstaltung genau ein Prozess mit einem Worker. Liste, Namen, Reaktionen, Agenda, Timer, Sitzungen und Besitzzuordnung bleiben im RAM des Servers. Keine Datenbank, Historie, Wiederherstellung oder Undo. Der Prozessneustart löscht alle Sitzungen und Veranstaltungsdaten.

## Browser

Die Anwendung schreibt ausschließlich den Schlüssel `redeliste.session` mit Rolle und zufälligem Bearer-Token in `sessionStorage`. Keine Passwörter, Namen, Meldungs-IDs, Besitz-Tokens, Reaktionen oder Listendaten im Web Storage. Kein localStorage und keine Authentifizierungs-Cookies. Die Oberfläche löscht alte Sitzungsschlüssel bei der Initialisierung. Beim Versionswechsel alte Tabs schließen und Website-Daten löschen.

Die Browser-Sitzung kann bei Tabduplikaten, Fensteröffnung oder Sitzungswiederherstellung kopiert werden. Der Browser kann die Speicherung intern auf Datenträger auslagern. Wer den Token erhält, kann bis zum Ablauf in dieser Rolle handeln. Nur vertrauenswürdige Inhalte unter derselben Origin betreiben. Auf gemeinsam genutzten Geräten ein privates Browserfenster verwenden und anschließend alle privaten Fenster schließen. Das bloße Schließen eines Tabs widerruft keine Serversitzung.

## Gültigkeit und Widerruf

Die Anmeldung über POST /api/session/{role} prüft das Passwort und erzeugt einen rollengebundenen Token aus 32 Zufallsbytes. Der Server akzeptiert maximal 10.000 gleichzeitige Sitzungen. Acht Stunden nach Anmeldung endet die Gültigkeit ohne automatische Verlängerung. GET prüft den Token und liefert die noch vorhandenen eigenen Einträge als ID, GO-Flag und Besitz-Token. Der Client prüft bei Reload erneut. Keine Wiederholung von Schreibaktionen. Die Cooldown-Zuordnung bleibt in derselben Sitzung erhalten.

Beim Wechsel zwischen Teilnahme und Moderation im selben Tab entfernt die Oberfläche den lokalen Token und versucht den serverseitigen Widerruf per DELETE. Ohne Verbindung kann der Token bis zum Ablauf gültig bleiben. Ein abgewiesener Token wird verworfen. Bereits eingetragene Meldungen bleiben bis zur Entfernung in der Liste. Eine neue Sitzung übernimmt sie nicht. Der Widerruf betrifft nur den vorgelegten Token. Bestehende API-Clients können die bisherigen Passwort-Header weiterhin verwenden.

## Betriebsgrenzen

Die Liste und /ws sind öffentlich im erreichbaren Netz. Nur in einem vertrauenswürdigen Netz betreiben. TLS verwenden. Die Passwörter schützen Aktionen. Keine Proxy-Zugriffsprotokolle, Traces, Aufzeichnungen, Swap, Prozessabbilder oder Browser-Sitzungswiederherstellung aktivieren. Docker Compose verwirft Containerlogs. Caddy speichert TLS-Material. Die alte API akzeptiert weiterhin new_name in der URL, die Oberfläche nutzt den Body. Bei direktem Start --no-access-log --log-level warning verwenden.

## Einstellungen zur Laufzeit

Nur die Leitung darf die Einstellungen über die Verwaltungs-API lesen, ändern und zurücksetzen. Die neun öffentlichen Werte werden über eine feste Feldliste ausgewählt. Sie erscheinen für alle erreichbaren WebSocket-Clients im vollständigen Listenstand. Der Teilnahme-Link ist auch im QR-Code öffentlich. Keine vertraulichen Inhalte in Titel, Adresse oder Tagesordnung eintragen.

Der Server übernimmt ausschließlich geprüfte Werte im RAM. Weder die Konfigurationsdatei noch Browser-Speicher werden zur Ablage der Änderungen verwendet. Zurücksetzen verwendet die beim Prozessstart geladenen Werte. Ein Neustart verwirft alle Online-Änderungen. Der Einstellungsdialog und die zugehörigen Antworten enthalten keine Passwortfelder. Fehlermeldungen der Einstellungs-API geben eingereichte Werte nicht wieder.

Eine deaktivierte Tagesordnung bleibt bis zum Leeren oder Prozessende im RAM. Die Uhr pausiert beim Ausblenden. Das Abschalten der Flammen entfernt die Zeitstempel der Reaktionen und die zugehörigen Sperrfristen.

## Konfigurationsdatei und Anmeldung

Die Startdatei gehört auf den Docker-Host und wird unter /app/config.json schreibgeschützt eingebunden. Keine Zugangsdaten in das Image oder Versionsarchiv übernehmen. Die Browseranmeldung sendet das Passwort einmalig im JSON-Anfragekörper. HTTPS verwenden und auch am Proxy weder Anfragekörper noch Anmeldeheader aufzeichnen. Die Diagnose in der README zeigt die Titel und prüft lediglich, ob die Passwortfelder belegt sind.

## Beamer im Vordergrund

Das Bild-in-Bild-Fenster lädt die öffentliche Beameransicht derselben Instanz mit eigener WebSocket-Verbindung. Die Anwendung übergibt ihr keine Passwörter oder Sitzungstoken. Namen, Tagesordnung, QR-Code und Reaktionen können auch bei einem Wechsel der Anwendung sichtbar bleiben. Vor dem Teilen eines Bildschirms die Vorschau prüfen und das Overlay anschließend schließen.
