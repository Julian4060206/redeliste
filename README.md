# Redeliste

[Deutsch](#funktionen) · [English](#speakers-list) · [Datenschutz](PRIVACY.md) · [Änderungen](CHANGELOG.md)

Redeliste verwaltet Wortmeldungen bei Versammlungen, Konferenzen und Sitzungen. FastAPI liefert die Jinja2-Seiten aus. Vanilla JavaScript synchronisiert die Ansichten über WebSockets. Tailwind CSS und SortableJS liegen lokal bei. Nach dem Build funktioniert die Anwendung im lokalen Netz ohne CDN.

**Pro Liste genau ein Prozess mit einem Worker.** Neustart, Absturz und Containerwechsel löschen den gesamten Veranstaltungszustand. Plane Updates zwischen den Sitzungen.

## Funktionen

| Ansicht | Bedienung |
|---|---|
| Teilnahme `/` | Mit dem Teilnehmerpasswort anmelden, Namen eingeben und eine normale Meldung oder einen Geschäftsordnungsantrag (GO) abgeben. Beide lassen sich einzeln zurückziehen. |
| Versammlungsleitung `/admin` | Mit eigenem Passwort anmelden, Personen hinzufügen, umbenennen, aufrufen oder entfernen. Am Griff ☰ per Maus oder Touch sortieren. Die gesamte Liste lässt sich nach Bestätigung leeren. |
| Projektion `/beamer` | Die Liste mit aktivem Beitrag, GO, Themenmarkierung, Flammenzähler und optionalem QR-Code auf einem zweiten Bildschirm zeigen. Die Ansicht lässt sich als Vordergrundfenster oder normales Fenster öffnen. |

- **Reihenfolge und Freeze.** Normale Meldungen stehen in Eingangsreihenfolge. GO wird vor wartenden normalen Beiträgen eingeordnet, hinter dem aktiven Beitrag und bereits vorn stehenden GO-Anträgen. Freeze sperrt neue reguläre Teilnehmermeldungen. GO bleibt möglich.
- **Zum aktuellen Thema.** Die meldende Person kann den Themenbezug beim Eintragen wählen und später für den eigenen Eintrag ändern. Die Leitung kann ihn für jeden Beitrag umschalten. Das Merkmal ändert die Reihenfolge nicht.
- **Aufrufen und Weitergehen.** Ein einzelner Aufruf hebt die Person überall hervor. Alt+N beendet den aktiven Beitrag und ruft die erste wartende Person auf. Ohne aktiven Beitrag beginnt es mit der ersten Person. Alt+S verschiebt den aktiven oder ersten Beitrag ans Ende und aktiviert die neue Spitze. Die Kürzel gelten in der Moderation außerhalb von Eingabefeldern.
- **Redezeit.** Nach dem Aufruf startet die Leitung die Uhr manuell. Pause hält sie an, Start setzt sie fort, Reset lädt die ursprüngliche Dauer und +30 s verlängert sie. GO hat eine eigene Dauer. Orange warnt, Rot zeigt Überzeit. Es erfolgt kein automatischer Wechsel. Der Server führt die Uhr monoton im RAM und synchronisiert die Anzeigen regelmäßig.
- **Agenda.** Optional setzt die Leitung einen aktuellen Tagesordnungspunkt mit maximal 160 Zeichen. Alle Ansichten zeigen ihn. Ein leerer Titel oder das Leeren der Liste entfernt ihn. Es gibt keine Historie.
- **Flammen.** 🔥 zählt die Reaktionen der letzten 60 Sekunden. Die Sperrfrist pro Client gilt unabhängig davon, auch über 60 Sekunden hinaus. Die Client-ID ist flüchtig und keine verlässliche Personenidentifikation.
- **Live-Anzeige.** Alle Ansichten folgen dem Systemfarbschema. Bei Verbindungsverlust wird die Anzeige als veraltet markiert. Der Client verbindet sich mit zunehmendem Abstand erneut und erhält einen vollständigen Stand. Reaktionen werden separat übertragen. Bei unbestätigten Änderungen erst nach „Live“ den Stand prüfen. Es gibt keine automatische Wiederholung.

## Beamer über Präsentation oder Protokoll legen

1. Am Präsentationsrechner einen aktuellen Desktop-Browser mit **Document Picture-in-Picture** verwenden, etwa Chrome oder Edge mit verfügbarer API. Die Seite direkt über HTTPS oder auf demselben Rechner über `http://localhost:5005` öffnen. Eine unverschlüsselte LAN- oder VPN-IP gilt üblicherweise nicht als sicherer Browserkontext.
2. In der Leitung, der Teilnahme oder direkt auf `/beamer` auf **Beamer im Vordergrund** klicken. Erst der Klick öffnet das native Bild-in-Bild-Fenster. Das Fenster an die gewünschte Stelle ziehen und an den Rändern vergrößern oder verkleinern.
3. Den öffnenden Tab geöffnet lassen. In einen anderen Tab oder zu PowerPoint wechseln. Schließen, Neuladen oder Wegnavigieren im Ausgangstab beendet das Overlay. Für eine von der Anmeldung unabhängige Projektion am besten aus einem eigenen `/beamer`-Tab starten.
4. Das Bild-in-Bild-Fenster schließen oder im Ausgangstab **Vordergrundfenster schließen** wählen. Beim Start von `/beamer` führt **Zurück zur normalen Ansicht** direkt zur weiterhin geöffneten Projektion.

**Normales Fenster** öffnet die Projektion ohne garantierte Vordergrundposition. Bei fehlender Unterstützung oder blockierter Berechtigung zeigt die Seite einen Hinweis. Browserberechtigungen, HTTPS und gegebenenfalls die Popup-Einstellungen prüfen. Die Anwendung erzwingt keinen Fokuswechsel.

Vor der Sitzung auf dem Zielbildschirm testen. Exklusives Vollbild, andere virtuelle Desktops und einzelne Bildschirmfreigaben können das Fenster verdecken oder von der Übertragung ausnehmen. Für PowerPoint die Präsentation möglichst im Fenster zeigen. Für entfernte Teilnehmende den Präsentationsbildschirm mit dem Overlay teilen und die Vorschau kontrollieren. Private Inhalte und die Moderation von diesem Bildschirm fernhalten.

[Chrome-Dokumentation](https://developer.chrome.com/docs/web-platform/document-picture-in-picture) · [Browserunterstützung bei MDN](https://developer.mozilla.org/en-US/docs/Web/API/Document_Picture-in-Picture_API)

## Datenschutz und Betrieb

Wortmeldungen, Reaktionen, Timer und Agenda bleiben im RAM. Keine Datenbank, kein Tracking, kein Undo und keine Wiederherstellung. Die Anwendung legt keine Meldungen, Namen oder Passwörter im Browser-Speicher ab.

### Anmeldung im selben Tab

Nach F5 oder mobilem Neuladen prüft die App den zufälligen Sitzungstoken beim Server. Teilnahme und Leitung bleiben bis zu acht Stunden ab Anmeldung eingeloggt. Die eigenen noch offenen Meldungen (normal und GO) werden der Teilnahme wieder zugeordnet. Die App sendet keine Meldung erneut. Ein unabhängiger neuer Tab erfordert eine Anmeldung.

Nur Rolle und Token liegen in `sessionStorage`. Browser können diesen Speicher beim Duplizieren oder Wiederherstellen von Tabs kopieren. Auf gemeinsam genutzten Geräten ein privates Browserfenster verwenden und anschließend alle privaten Fenster schließen. Der Wechsel zwischen Teilnahme und Leitung im selben Tab, Ablauf und Serverneustart beenden die Zuordnung. Bei gesperrtem Sitzungsspeicher ist nach dem Neuladen eine Anmeldung nötig. Vor einem Rollenwechsel offene Meldungen bei Bedarf zurückziehen. Die Leitung kann zurückgebliebene Meldungen entfernen. Beim Umstieg von alten Versionen Tabs schließen und Website-Daten löschen.

**Wer den Server erreicht, kann die Liste über `/beamer` und `/ws` lesen.** Passwörter schützen Aktionen. Die kompatible Schnittstelle `/api/leave` akzeptiert Teilnehmerpasswort und ID. Begrenze den Zugang auf eine vertrauenswürdige Gruppe, etwa über VPN und Firewall. HTTPS verschlüsselt den Transport. Verwende keine Zugriffsprotokolle, Traces, Speicherabbilder, Auslagerungsdateien oder Browser-Sitzungswiederherstellung. Die Compose-Dateien verwerfen Containerlogs. Caddy speichert Zertifikatsdaten. Konfiguration und Passwörter liegen als Dateien vor. Weitere Grenzen stehen in [PRIVACY.md](PRIVACY.md).

## Installation und Start

Die Befehle verwenden eine POSIX-Shell, Docker mit Compose v2 und für das Bundle Git. Nutze den lokalen Stand `redeliste-beamer`. Entpacke das ZIP und öffne den Projektordner oder klone das Bundle aus dessen Verzeichnis.

```sh
git clone -b redeliste-beamer redeliste-beamer.bundle redeliste
cd redeliste
docker compose version
```

Für A und B im Projektordner eine Konfiguration anlegen. Vorhandene Dateien bleiben erhalten.

```sh
test -f config.json || cp config.example.json config.json
```

Bearbeite `config.json` vor dem Start. Ersetze beide Platzhalter durch unterschiedliche starke Passwörter als einzeilige JSON-Zeichenketten. Die Browseranmeldung unterstützt Unicode und übernimmt Leerzeichen exakt. Schütze die Datei vor fremdem Zugriff und halte sie aus Git heraus. Ohne Datei nutzt der direkte Python-Start die unsicheren Testwerte `admin` und `user`. Docker benötigt die Datei vor dem Einbinden.

```json
{
    "title": "Meine Redeliste",
    "admin_password": "dein_sicheres_admin_passwort",
    "user_password": "dein_sicheres_user_passwort",
    "flame_cooldown_seconds": 5,
    "timer_enabled": true,
    "speech_seconds": 180,
    "go_seconds": 60,
    "warning_seconds": 15,
    "participant_url": "",
    "agenda_enabled": false,
    "flames_enabled": true
}
```

| Feld | Bedeutung |
|---|---|
| `title` | Titel der Teilnahme- und Moderationsseite |
| `admin_password` / `user_password` | Passwörter für Leitung und Teilnahme |
| `flame_cooldown_seconds` | 5 Sekunden pro Client, 0 schaltet die Sperre aus |
| `flames_enabled` | Standardmäßig aktiv, `false` deaktiviert das Senden |
| `timer_enabled` | Standardmäßig aktiv, `false` blendet die Redezeit aus |
| `speech_seconds` / `go_seconds` | Positive Zahlen, regulär 180 und für GO 60 Sekunden |
| `warning_seconds` | Warnung ab 15 verbleibenden Sekunden |
| `participant_url` | Leer deaktiviert den QR-Code. Vollständige erreichbare Adresse wie `https://liste.example.org/` ohne Passwörter oder Tokens eintragen. Der Server erzeugt das SVG lokal. |
| `agenda_enabled` | Standardmäßig aus, `true` erlaubt den aktuellen Tagesordnungspunkt |

Die neuen Felder sind optional. Verwende JSON-Zahlen und boolesche Werte ohne Anführungszeichen. `python3 -c 'import json; json.load(open("config.json", encoding="utf-8-sig"))'` prüft die Syntax. Änderungen an der Datei greifen beim nächsten Prozessstart.

### Einstellungen im laufenden Betrieb

1. In `/admin` anmelden und auf „Live“ warten. Oben **⚙ Einstellungen** öffnen. Der Dialog zeigt die aktuell wirksamen Werte. Die Tastatur bleibt im Dialog.
2. Titel, Zeiten, Sperrfrist, Schalter und Teilnahmeadresse bearbeiten. **Abbrechen** oder Escape verwirft den Entwurf. Mit **Übernehmen** den gesamten Entwurf prüfen und in einem Schritt anwenden. Erst die Antwort des Servers bestätigt den Erfolg.
3. **Standardeinstellungen wiederherstellen** lädt nach Bestätigung die beim Prozessstart gelesenen Werte einschließlich der Vorgaben für damals fehlende Felder. Der Server liest die Datei dabei nicht erneut. Die Liste und die Anmeldung bleiben bestehen.

Alle verbundenen Ansichten erhalten Änderungen direkt. Auch nach F5 oder einer Neuverbindung gilt der aktuelle Stand. Die Online-Einstellungen liegen nur im RAM. Ein Neustart verwirft sie und lädt die Datei neu. Die beiden Passwörter bleiben ausschließlich über die Startkonfiguration einstellbar.

| Änderung | Auswirkung |
|---|---|
| Reguläre Zeit oder GO-Zeit | Der aktive Beitrag behält sein ursprüngliches Zeitbudget, auch bei Timer-Reset. Das neue Budget gilt ab dem nächsten Beitrag. |
| Warnschwelle | Wirkt sofort, auch während einer Rede. |
| Timer aus / ein | Pausiert und verbirgt die Uhr. Beim selben Beitrag bleibt die Restzeit erhalten. Mit Start manuell fortsetzen. |
| Tagesordnung aus / ein | Blendet den Punkt aus und bei erneuter Aktivierung wieder ein. Leeren der Liste entfernt ihn weiterhin. |
| Flammen aus / ein | Entfernt Zähler und Sperrfristen. Beim Einschalten beginnt der Zähler bei null. Eine neue Sperrfrist gilt ab der nächsten Reaktion. |
| Teilnahmeadresse | Aktualisiert den QR-Code auf dem Beamer. Eine leere Adresse entfernt ihn. |

Titel mit 1–120 druckbaren Zeichen verwenden. Für reguläre und GO-Beiträge sind ganze Sekunden von 1 bis 86400 möglich, für die Warnschwelle 0 bis 86400. Die Sperrfrist erlaubt auch Dezimalwerte von 0 bis 86400. Die öffentliche HTTP(S)-Adresse darf höchstens 512 Zeichen enthalten und keine Zugangsdaten, Abfrageparameter oder Fragmente. Der Server ruft die Adresse nicht ab. Diese Grenzen auch für die Startdatei beachten. Ältere Dateien ohne die optionalen Felder bleiben verwendbar.

Ändert eine zweite Leitung inzwischen die Werte, verwirft der Server den veralteten Schreibversuch. Dialog schließen und erneut öffnen. Bei fehlender Bestätigung zuerst den aktuellen Stand prüfen. Schreibaktionen werden nicht automatisch wiederholt.

### Option A – Lokal oder im VPN

1. Konfiguration wie oben vorbereiten. Port 5005 muss frei sein. Die mitgelieferte `docker-compose.yml` veröffentlicht ihn auf allen Host-Schnittstellen. Vorher den Zugriff per Firewall einschränken. Für reinen Einzelplatzbetrieb die Portangabe lokal auf `"127.0.0.1:5005:5005"` ändern.
2. Im Projektordner prüfen, bauen und starten.

```sh
docker compose config -q
docker compose up -d --build
docker compose ps
```

3. [Teilnahme](http://localhost:5005/), [Leitung](http://localhost:5005/admin) und [Beamer](http://localhost:5005/beamer) öffnen. Andere Geräte verwenden statt `localhost` die erreichbare VPN-Adresse des Servers. HTTP nur auf Loopback oder im verschlüsselten Tunnel verwenden.
4. Mit einer Testmeldung alle Ansichten prüfen. Zum Beenden `docker compose down` ausführen. Für Offline-Termine vorher Images bauen und lokal mit `docker compose up -d --no-build --pull never` starten.

### Option B – Produktiv mit eigener Domain und Caddy

1. DNS für die eigene Domain auf den Server richten. A und gegebenenfalls AAAA prüfen. Ports 80 und 443 für Caddy bereitstellen und die Zertifikatsprüfung ermöglichen. Öffentliche Zertifikate brauchen Netz. Zugriff auf die Anwendung zusätzlich beschränken.
2. In der vorhandenen versteckten Datei `.env` den Platzhalter durch etwa `DOMAIN=liste.example.org` ersetzen, ohne Protokoll oder Pfad. Es gibt keine `.env.example`. Fehlt die Datei nach dem Entpacken, lege sie mit dieser Zeile an. Git verfolgt die mitgelieferte `.env`. Dort keine Geheimnisse ablegen.
3. `config.json` wie oben vorbereiten. Für den QR-Code gegebenenfalls die HTTPS-Adresse eintragen. Die Produktionsdatei bindet nur Caddy nach außen. Das mitgelieferte `Caddyfile` leitet HTTP und WebSockets intern an `redeliste:5005` weiter.

```sh
docker compose -f docker-compose.prod.yml config -q
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

4. Unter `https://liste.example.org/` sowie `/admin` und `/beamer` Zertifikat, „Live“ und eine Testmeldung prüfen. Bei Problemen zuerst DNS, Firewall, Portbelegung und `docker compose -f docker-compose.prod.yml ps` prüfen. Mit `docker compose -f docker-compose.prod.yml down` stoppen. Ohne `-v` bleiben die Caddy-Volumes erhalten.

### Option C – Mehrere unabhängige Listen auf einem Server

Ein Caddy belegt die Ports 80 und 443. Verwende diese Variante statt B auf denselben Ports. Jede Gruppe hat eine eigene Subdomain, Konfiguration und einen eigenen Prozess. Die Gruppen teilen keine Warteschlange. Richte DNS wie bei B für beide Namen ein.

1. Lege die Dateien außerhalb des Build-Kontexts an. Passe in beiden Dateien Titel, Passwörter und gegebenenfalls die jeweilige Teilnahmeadresse an.

```sh
mkdir -p ../groups
for group in a b; do
  file="../groups/config-$group.json"
  test -f "$file" || cp config.example.json "$file"
done
```

2. Speichere im Projektordner `compose.multi.yaml`. Die Pfade beziehen sich auf diesen Ordner.

```yaml
services:
  group-a:
    build: .
    restart: unless-stopped
    logging: {driver: "none"}
    volumes:
      - type: bind
        source: ../groups/config-a.json
        target: /app/config.json
        read_only: true
        bind:
          create_host_path: false
  group-b:
    build: .
    restart: unless-stopped
    logging: {driver: "none"}
    volumes:
      - type: bind
        source: ../groups/config-b.json
        target: /app/config.json
        read_only: true
        bind:
          create_host_path: false
  caddy:
    image: caddy:2-alpine
    restart: unless-stopped
    logging: {driver: "none"}
    depends_on: [group-a, group-b]
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./Caddyfile.multi:/etc/caddy/Caddyfile:ro
      - caddy_data:/data
      - caddy_config:/config
volumes:
  caddy_data: {}
  caddy_config: {}
```

3. Speichere daneben `Caddyfile.multi` und ersetze beide Beispieldomains. Die Dienstnamen müssen mit der YAML-Datei übereinstimmen.

```caddyfile
a.example.org {
	reverse_proxy group-a:5005
}

b.example.org {
	reverse_proxy group-b:5005
}
```

4. Prüfe beide Dateien und starte das Projekt.

```sh
docker compose -f compose.multi.yaml config -q
docker compose -f compose.multi.yaml run --rm --no-deps caddy caddy validate --config /etc/caddy/Caddyfile
docker compose -f compose.multi.yaml up -d --build
docker compose -f compose.multi.yaml ps
```

5. Unter beiden Domains alle drei Ansichten öffnen. Eine Meldung in Gruppe A darf nicht in B erscheinen. Für weitere Gruppen je eine Konfiguration, einen Dienst mit eindeutigem Namen, einen Eintrag in `depends_on` und einen Domainblock ergänzen. Mit `docker compose -f compose.multi.yaml down` stoppen.

## Bestehende Instanzen aktualisieren

**Jeder ersetzte Prozess verliert die laufende Sitzung.** Vorher die Sitzung abschließen. Nur die geschützten Konfigurationsdateien, Domain- und Proxy-Einstellungen sichern. Prüfe [CHANGELOG.md](CHANGELOG.md) und vergleiche die Felder mit `config.example.json`. Bestehende Passwörter beibehalten, solange kein Wechsel erforderlich ist.

- **Erstübernahme aus einer abweichenden Historie.** Das Bundle wie oben in einen neuen Ordner klonen. Die eigene Konfiguration separat übernehmen. Bei einer abweichenden Historie die Branches getrennt lassen.
- **Bundle mit gemeinsamer Historie.** Im sauberen Checkout den Verlauf prüfen und nur bei passendem Stand vorwärts aktualisieren. Bei lokalen Änderungen, etwa an `.env`, diese zuerst separat sichern und abgleichen. Keine abweichenden Änderungen überschreiben.

```sh
git status --short
git bundle verify ../redeliste-beamer.bundle
git fetch ../redeliste-beamer.bundle redeliste-beamer
git log --oneline HEAD..FETCH_HEAD
git merge --ff-only FETCH_HEAD
```

- **ZIP.** In einen neuen Ordner entpacken, Konfiguration und lokale Anpassungen prüfen und übernehmen. Bei einem Ordnerwechsel den bisherigen Compose-Projektnamen beibehalten, damit Caddy seine Volumes wiederfindet.
- **Bei Anwendungsänderungen** genau eine Datei auswählen. Setze `file=docker-compose.yml` für A, `file=docker-compose.prod.yml` für B oder `file=compose.multi.yaml` für C. Für einen Online-Neubau im selben Terminal ausführen.

```sh
docker compose -f "$file" config -q
docker compose -f "$file" build --pull
docker compose -f "$file" up -d --force-recreate
docker compose -f "$file" ps
```

Bei einem reinen Konfigurationswechsel genügt nach der Prüfung `docker compose -f "$file" up -d --force-recreate`. Danach Anmeldung, Beamer, WebSocket-Status und Testmeldung kontrollieren. Eine frühere Codeversion kann neu gebaut werden, der bisherige Veranstaltungszustand bleibt verloren.

### Diagnose bei falschem Titel oder abgelehnter Anmeldung

Die Anwendung liest die Datei einmal beim Prozessstart. Docker erwartet über `REDELISTE_CONFIG` die Datei `/app/config.json`. Sie wird zur Laufzeit eingebunden. `.dockerignore` hält sie aus dem Image heraus. Ein Build allein ersetzt keinen laufenden Container. Beim direkten Start wird die Datei neben `main.py` gesucht. Für einen anderen Pfad `REDELISTE_CONFIG` auf eine absolute Datei setzen. JSON als UTF-8 mit oder ohne BOM speichern.

Im bisherigen Projektordner die ersten beiden Zeilen anpassen. A verwendet die gezeigten Werte, B verwendet `file=docker-compose.prod.yml` und `service=redeliste`, C verwendet `file=compose.multi.yaml` und etwa `service=group-a`. Bei älteren Installationen die tatsächlich verwendeten Namen und denselben Compose-Projektnamen verwenden. `docker compose -f "$file" config --services` zeigt Dienstnamen. Die Prüfung benötigt einen laufenden Anwendungscontainer und gibt keine Passwortwerte aus.

```sh
file=docker-compose.yml
service=redeliste
docker compose -f "$file" config -q
docker compose -f "$file" ps -a
id=$(docker compose -f "$file" ps -a -q "$service")
docker inspect --format '{{.Image}} {{.State.StartedAt}} {{.Config.WorkingDir}} {{range .Mounts}}{{if eq .Destination "/app/config.json"}}{{.Source}} -> {{.Destination}}{{end}}{{end}}' "$id"
docker compose -f "$file" exec -T "$service" python - <<'PY'
from pathlib import Path
from json import loads
from urllib.request import build_opener, ProxyHandler
from html.parser import HTMLParser

class Title(HTMLParser):
    active = False
    text = ""
    def handle_starttag(self, tag, attrs):
        self.active = tag == "title"
    def handle_endtag(self, tag):
        self.active = False
    def handle_data(self, data):
        if self.active:
            self.text += data

path = Path("/app/config.json")
print("file:", path.is_file())
try:
    values = loads(path.read_text(encoding="utf-8-sig"))
    assert isinstance(values, dict)
    print("title:", repr(values.get("title")) if isinstance(values.get("title"), str) else "-")
    for role in ("user", "admin"):
        value = values.get(role + "_password")
        print(role, "configured:", isinstance(value, str) and bool(value))
except (OSError, ValueError, AssertionError):
    raise SystemExit("config.json: invalid or inaccessible")
client = build_opener(ProxyHandler({}))
with client.open("http://127.0.0.1:5005/", timeout=5) as response:
    page = Title()
    html = response.read().decode()
    page.feed(html)
    print("live title:", repr(page.text))
    print("session.js v2:", "/static/session.js?v=2" in html)
PY
```

- Fehlender oder falscher Mount: Datei auf dem Docker-Host und Pfad relativ zur Compose-Datei prüfen. Bisherige Gruppendateien wie `./config_gruppe1.json` können weiterhin auf `/app/config.json` zeigen.
- Falscher Dateititel: falsche Datei oder veralteter Einzeldatei-Mount nach Ersetzen durch einen Editor. Korrekter Dateititel, aber anderer Live-Titel: Online-Änderung oder älterer Prozess. Zurücksetzen im Dialog verwendet nur die beim Start gelesenen Werte.
- Intern richtig, extern falsch: Domain, Caddy-Ziel, Gruppenzuordnung, Proxy-Cache und privaten Browser-Tab prüfen. Diese Version lädt `session.js?v=2`. Nur Anmeldepfad und HTTP-Status prüfen. Auch ein Proxy kann 401 senden. 404/405 deutet auf Pfad oder Versionsmix. Keine Header, Anfragedaten, HAR-Dateien oder vollständigen Konfigurationen weitergeben.
- Bei Startproblemen zuerst nur bis einschließlich `docker inspect` prüfen. Mit `docker compose -f "$file" run --rm --no-deps "$service" python -c 'import main; print("OK")'` lässt sich die Konfiguration in einem neuen Container testen. Compose verwirft Containerlogs.

**Nur außerhalb einer Veranstaltung** den betroffenen Dienst mit den oben gesetzten Variablen neu erstellen. Alle Sitzungsdaten dieser Liste gehen verloren. Beim reinen Dateiwechsel kann `--build` entfallen.

```sh
docker compose -f "$file" up -d --build --force-recreate --no-deps "$service"
```

## Entwicklung, Tests und CI

Nach Installation von Playwright und Chromium prüft `python smoke_config.py` ohne externen Testserver zwei eigene lokale Starts, beide Rollen, UTF-8, F5 und einen geänderten Titel. Es verwendet ausschließlich temporäre Testdateien.

Python 3.12 im Projektordner verwenden. Die Tests laufen ohne gestarteten Server. Für alle Prüfungen eine saubere Testkopie ohne produktive `config.json` verwenden.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
```

Für den manuellen Betrieb mit eigener Konfiguration den Uvicorn-Befehl unten ohne die vorangestellte Dateiprüfung ausführen. Für **jeden** Integrationstest eine frische, leere lokale Instanz mit Standardpasswörtern in Terminal 1 starten. Port 5005 muss frei sein. Niemals gegen eine Veranstaltung testen.

```sh
test ! -e config.json && .venv/bin/uvicorn main:app --host 127.0.0.1 --port 5005 --workers 1 --no-access-log --log-level warning
```

In Terminal 2 im gleichen Ordner den Browser-Test ausführen. Alternativ zum Chromium-Download kann `CHROMIUM` auf eine vorhandene ausführbare Datei zeigen.

```sh
. .venv/bin/activate
python -m pip install playwright
python -m playwright install chromium
python smoke.py
```

Danach Terminal 1 mit Strg+C stoppen, den Server frisch starten und in Terminal 2 `.venv/bin/python benchmark.py` ausführen. Der Benchmark erzeugt synthetische Meldungen und Reaktionen. Anschließend den Testserver beenden.

Für Änderungen an Tailwind-Klassen oder CSS mit Node.js und npm `npm ci && sh build.sh` ausführen. Die erzeugten Dateien in `static/` mitprüfen. Der Workflow [Tests](.github/workflows/test.yml) installiert auf Ubuntu die Python-Abhängigkeiten, führt pytest und `docker build .` bei Push und Pull Request aus. Browser- und Lasttests laufen separat.

Für `python smoke_beamer.py` eine eigene frische Instanz wie oben starten. Der Test benötigt die echte Document-Picture-in-Picture-API. Mit `HEADED=1 python smoke_beamer.py` lässt er sich auf einem grafischen Desktop ausführen. Geprüft mit Chromium 158 ohne grafische Oberfläche, einschließlich Größenänderung und Live-Daten bei angehaltenem Ausgangstab. Die Fensterreihenfolge über PowerPoint, Bildschirmfreigaben und andere Betriebssysteme wurden nicht geprüft.

**Prüfstand.** 21 pytest-Tests bestanden, einschließlich Prozessneustart. Starlette warnt vor dem auslaufenden httpx-Testclient. Der Chromium-Test prüfte den Einstellungsdialog, Fehler, Abbrechen, Übernehmen, Zurücksetzen, Live-Neuverbindung und F5 für beide Rollen, eigene GO- und normale Meldung, Tabtrennung, Rollenwechsel, ungültigen Token sowie Anmeldung, Meldung, Aufruf, Uhr, Flamme und Rücknahme über alle drei Ansichten. Der separate Neustarttest mit Uvicorn meldete beide Rollen ab. Mobile Fensterbreite getestet, kein physisches Handy. Bei der lokalen Messung mit 20 Einträgen, 100 Verbindungen, 25 Neuverbindungen und 30 Reaktionen betrug der Median 3,89 ms, p95 6,42 ms und das Maximum 7,99 ms bis zum Empfang durch alle. Einzelmessung auf Loopback ohne TLS. Kein Kapazitätsversprechen. Die drei YAML-Dateien wurden gegen das Compose-Schema geprüft und beide Caddy-Konfigurationen mit Caddy 2.6.2 validiert. Docker-Build, laufendes Compose, öffentliche Zertifikate, externe CI und physischer QR-Scan wurden nicht geprüft.

---

# Speakers List

[Deutsch](#redeliste) · [Privacy](PRIVACY.md) · [Changes](CHANGELOG.md)

Redeliste manages speaking requests at assemblies, conferences and meetings. FastAPI serves Jinja2 templates. Vanilla JavaScript keeps the views in sync over WebSockets. Tailwind CSS and SortableJS ship locally. Once built, the application can run on a local network without a CDN.

**Run exactly one process with one worker per list.** A restart, crash or container replacement erases the entire event. Schedule upgrades between meetings.

## Features

| View | How to use it |
|---|---|
| Participants `/` | Sign in with the participant password and enter a name. Submit a regular request or a procedural motion (GO). Withdraw either independently. |
| Chair `/admin` | Sign in with the separate admin password. Add, rename, call or remove speakers. Drag the ☰ handle with a mouse or touch to reorder. Clearing the entire list requires confirmation. |
| Projector `/beamer` | Show the current speaker, GO and topic badges, flame count and optional QR code on a second screen. Choose a floating picture-in-picture window or a normal window. |

- **Order and freeze.** Regular requests follow arrival order. GO requests take priority over waiting regular requests, behind the current speaker and earlier GO requests at the front. Freezing blocks new regular participant requests while allowing GO.
- **On topic.** Participants can flag their own request when joining and change it later. The chair can toggle the flag for anyone. The flag does not affect order.
- **Calling and advancing.** Calling an entry highlights it everywhere. Alt+N finishes the active contribution and calls the first waiting speaker. With no active speaker it calls the first entry. Alt+S moves the active or first entry to the back and activates the new first entry. Shortcuts work outside input fields in the chair view.
- **Speaking time.** After calling a speaker, press Start manually. Pause stops the clock, Start resumes, Reset restores the original allowance and +30 s adds time. GO has its own duration. Orange warns of the limit and red indicates overtime. There is no automatic advance. The server uses a monotonic clock in RAM and periodically synchronizes the displays.
- **Agenda.** The chair can optionally set one current item of up to 160 characters. All views show it. Enter a blank title or clear the queue to remove it. No history is kept.
- **Flames.** 🔥 counts reactions in the last 60 seconds. The per-client cooldown is independent and can exceed 60 seconds. A temporary client ID does not reliably identify an individual.
- **Live status.** All views follow the system color scheme. A lost connection marks the display as stale. Clients retry with increasing delays and receive a full snapshot on reconnect. Reactions travel separately. If a change is unconfirmed, wait for “Live” and check the list before trying again. Writes are never automatically replayed.

## Floating the projector over slides or shared minutes

1. Use a current desktop browser with **Document Picture-in-Picture**, such as Chrome or Edge with the API enabled. Open the site directly via HTTPS or use `http://localhost:5005` on the same computer. Plain HTTP on a LAN or VPN address generally does not qualify as a secure browser context.
2. In the chair view, participant view or directly on `/beamer`, click **Beamer im Vordergrund**. This user gesture requests a native picture-in-picture window. Drag it into place and resize it using the edges.
3. Leave the originating tab open. Switch to another tab or application. Closing, reloading or navigating away in the originating tab ends the overlay. For a projection independent of login sessions, start from a dedicated `/beamer` tab.
4. Close the picture-in-picture window or choose **Vordergrundfenster schließen** in the originating tab. When launched from `/beamer`, **Zurück zur normalen Ansicht** returns to the normal projection that remained open.

**Normales Fenster** opens an ordinary window without guaranteed foreground placement. The page indicates missing support or a blocked request. Check permissions, HTTPS and popup restrictions. The application never forces focus.

Test on the presentation display before the meeting. Exclusive fullscreen, separate virtual desktops and application-only sharing may hide or omit the floating window. Prefer a windowed PowerPoint slide show. For remote participants, share the presentation display including the overlay and check the preview. Keep private information and chair controls off that display.

[Chrome documentation](https://developer.chrome.com/docs/web-platform/document-picture-in-picture) · [MDN browser compatibility](https://developer.mozilla.org/en-US/docs/Web/API/Document_Picture-in-Picture_API)

## Privacy and operation

Requests, reactions, timer and agenda stay in RAM. No database, tracking, undo or recovery. No requests, names or passwords are written to browser storage by the application.

### Signing in within one tab

After F5 or a mobile reload the application validates a random session token with the server. Participants and chairs stay signed in for up to eight hours from login. Participants regain control of their outstanding regular and GO requests. No request is resubmitted. An independently opened tab requires a separate login.

Only the role and token enter `sessionStorage`. Browsers can copy this storage when duplicating or restoring tabs. On shared devices use a private browser window and close all private windows afterwards. Switching between participant and chair views in one tab, expiry and server restart end ownership. If storage is blocked you must sign in again on reload. Withdraw outstanding requests before switching roles if appropriate. The chair can remove orphaned entries. When upgrading from older releases, close old tabs and clear site data.

**Anyone who can reach the server can read the list via `/beamer` and `/ws`.** Passwords protect actions. The backward-compatible `/api/leave` endpoint accepts a participant password and entry ID. Restrict access to a trusted group using a VPN and firewall. HTTPS encrypts traffic. Disable access logs, traces, core dumps, swap and browser session restoration. The Compose files discard container logs. Caddy stores certificate data. Configuration and passwords live in files. See [PRIVACY.md](PRIVACY.md) for operational limits.

## Installation and setup

These commands assume a POSIX shell, Docker with Compose v2 and Git for bundle users. Use the local `redeliste-beamer` release. Extract the ZIP and enter the project directory or run the following from the directory containing the bundle.

```sh
git clone -b redeliste-beamer redeliste-beamer.bundle redeliste
cd redeliste
docker compose version
```

For A and B, create the configuration in the project directory. This preserves any existing file.

```sh
test -f config.json || cp config.example.json config.json
```

Edit `config.json` before starting. Replace both placeholders with distinct strong passwords as single-line JSON strings. Browser login supports Unicode and preserves spaces. Restrict file permissions and keep secrets out of Git. Without the file, direct Python execution uses insecure test defaults `admin` and `user`. Docker needs the file before mounting it.

```json
{
    "title": "Meine Redeliste",
    "admin_password": "dein_sicheres_admin_passwort",
    "user_password": "dein_sicheres_user_passwort",
    "flame_cooldown_seconds": 5,
    "timer_enabled": true,
    "speech_seconds": 180,
    "go_seconds": 60,
    "warning_seconds": 15,
    "participant_url": "",
    "agenda_enabled": false,
    "flames_enabled": true
}
```

| Field | Meaning |
|---|---|
| `title` | Title for participant and chair pages |
| `admin_password` / `user_password` | Chair and participant passwords |
| `flame_cooldown_seconds` | 5 seconds per client, 0 disables cooldown |
| `flames_enabled` | Enabled by default, `false` disables sending |
| `timer_enabled` | Enabled by default, `false` hides speaking time |
| `speech_seconds` / `go_seconds` | Positive numbers in seconds, 180 for regular requests and 60 for GO |
| `warning_seconds` | Warn at 15 seconds remaining |
| `participant_url` | Empty disables QR. Enter a reachable full address such as `https://list.example.org/` without credentials or tokens. The server generates the SVG locally. |
| `agenda_enabled` | Off by default, `true` enables the current agenda item |

The added fields are optional. Use unquoted JSON numbers and booleans. Check syntax with `python3 -c 'import json; json.load(open("config.json", encoding="utf-8-sig"))'`. Changes to the file take effect at process startup.

### Live settings

1. Sign in at `/admin`, wait for “Live” and open **⚙ Einstellungen** at the top. The dialog shows the current settings and keeps keyboard focus inside.
2. Edit the title, durations, cooldown, switches or participant address. **Abbrechen** (Cancel) or Escape discards the draft. **Übernehmen** (Apply) validates and applies the entire draft in one operation. Wait for confirmation from the server.
3. **Standardeinstellungen wiederherstellen** (Restore defaults) asks for confirmation and restores the values read at startup, including defaults for fields missing at that time. The server does not reread the file. The queue and sign-in remain intact.

All connected views receive changes immediately. Reloading or reconnecting retrieves the current state. Online settings live only in RAM. A process restart discards them and loads the file again. Both passwords can only be configured at startup.

| Change | Effect |
|---|---|
| Regular or GO duration | The active contribution keeps its original allowance, including on timer reset. The next contribution uses the new duration. |
| Warning threshold | Takes effect immediately, including during a speech. |
| Timer off / on | Pauses and hides the clock. The same speaker retains the remaining time. Resume manually with Start. |
| Agenda off / on | Hides and then restores the current item. Clearing the list still removes it. |
| Flames off / on | Clears the count and cooldowns. Counting starts at zero when enabled again. A new cooldown starts with the next reaction. |
| Participant address | Updates the QR code on the projector. Leave blank to remove it. |

Use 1–120 printable characters for the title. Regular and GO durations take whole seconds from 1 to 86400. The warning threshold accepts whole seconds from 0 to 86400. The cooldown accepts decimal seconds from 0 to 86400. The public HTTP(S) address is limited to 512 characters and must contain no credentials, query or fragment. The server never fetches it. Observe these limits in the startup file too. Older files without the optional fields remain supported.

If another chair changes the settings while the dialog is open, the server rejects the stale write. Close and reopen the dialog. If confirmation is missing, check the current values before retrying. Writes are never replayed automatically.

### Option A – Local network or VPN

1. Prepare the configuration as above. Port 5005 must be free. The included `docker-compose.yml` publishes it on all host interfaces. Restrict access with a firewall first. For a single machine, change the local port mapping to `"127.0.0.1:5005:5005"`.
2. Validate, build and start from the project directory.

```sh
docker compose config -q
docker compose up -d --build
docker compose ps
```

3. Open [participants](http://localhost:5005/), [chair](http://localhost:5005/admin) and [projector](http://localhost:5005/beamer). On other devices replace `localhost` with the server’s reachable VPN address. Use plain HTTP only on loopback or inside an encrypted tunnel.
4. Check a sample request across all views. Stop with `docker compose down`. For an offline meeting build the images beforehand and use `docker compose up -d --no-build --pull never` locally.

### Option B – Production with a domain and Caddy

1. Point DNS to your host. Check A and, where applicable, AAAA records. Make ports 80 and 443 available to Caddy and allow certificate validation. Public certificates require network access. Apply separate access restrictions to the application.
2. Edit the existing hidden `.env` file. Replace the placeholder with a line such as `DOMAIN=list.example.org` without scheme or path. There is no `.env.example`. If extraction omitted the file, create it with this line. Git tracks the supplied `.env`. Keep secrets out of it.
3. Prepare `config.json` as above. Set the HTTPS participant address for QR if desired. Only Caddy publishes ports. The included `Caddyfile` forwards HTTP and WebSockets internally to `redeliste:5005`.

```sh
docker compose -f docker-compose.prod.yml config -q
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

4. Check the certificate, “Live” indicator and a sample request at `https://list.example.org/`, `/admin` and `/beamer`. For troubleshooting check DNS, firewall, port conflicts and `docker compose -f docker-compose.prod.yml ps` first. Stop with `docker compose -f docker-compose.prod.yml down`. Omit `-v` to retain Caddy volumes.

### Option C – Multiple independent lists on one server

One shared Caddy binds ports 80 and 443. Use this setup instead of running B on those same ports. Each group has its own subdomain, configuration and process. Queues are independent. Configure DNS for both domains as in B.

1. Create the files outside the build context. Adjust titles, passwords and optional participant addresses separately.

```sh
mkdir -p ../groups
for group in a b; do
  file="../groups/config-$group.json"
  test -f "$file" || cp config.example.json "$file"
done
```

2. Save `compose.multi.yaml` in the project directory. Paths are relative to that directory.

```yaml
services:
  group-a:
    build: .
    restart: unless-stopped
    logging: {driver: "none"}
    volumes:
      - type: bind
        source: ../groups/config-a.json
        target: /app/config.json
        read_only: true
        bind:
          create_host_path: false
  group-b:
    build: .
    restart: unless-stopped
    logging: {driver: "none"}
    volumes:
      - type: bind
        source: ../groups/config-b.json
        target: /app/config.json
        read_only: true
        bind:
          create_host_path: false
  caddy:
    image: caddy:2-alpine
    restart: unless-stopped
    logging: {driver: "none"}
    depends_on: [group-a, group-b]
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./Caddyfile.multi:/etc/caddy/Caddyfile:ro
      - caddy_data:/data
      - caddy_config:/config
volumes:
  caddy_data: {}
  caddy_config: {}
```

3. Save `Caddyfile.multi` alongside it. Replace both example domains. Service names must match the YAML file.

```caddyfile
a.example.org {
	reverse_proxy group-a:5005
}

b.example.org {
	reverse_proxy group-b:5005
}
```

4. Validate both files and start the project.

```sh
docker compose -f compose.multi.yaml config -q
docker compose -f compose.multi.yaml run --rm --no-deps caddy caddy validate --config /etc/caddy/Caddyfile
docker compose -f compose.multi.yaml up -d --build
docker compose -f compose.multi.yaml ps
```

5. Open all three views under each domain. A request in group A must not appear in B. For each additional group add a configuration file, a uniquely named service, a `depends_on` entry and a domain block. Stop with `docker compose -f compose.multi.yaml down`.

## Updating existing instances

**Replacing a process discards its meeting.** Finish the event first. Back up only protected configuration files, domain settings and proxy settings. Read [CHANGELOG.md](CHANGELOG.md) and compare fields with `config.example.json`. Retain existing passwords unless rotation is needed.

- **First import from a different history.** Clone the bundle into a new directory as shown above. Transfer your configuration separately. Keep branches with divergent histories separate.
- **Bundle with shared history.** Inspect the history in a clean checkout and fast-forward only if appropriate. Save and reconcile local edits such as `.env` separately before continuing. Do not overwrite divergent work.

```sh
git status --short
git bundle verify ../redeliste-beamer.bundle
git fetch ../redeliste-beamer.bundle redeliste-beamer
git log --oneline HEAD..FETCH_HEAD
git merge --ff-only FETCH_HEAD
```

- **ZIP.** Extract into a new directory, review and transfer configuration and local customizations. Keep the original Compose project name when changing directories so Caddy finds its volumes.
- **For application updates** select exactly one file. Set `file=docker-compose.yml` for A, `file=docker-compose.prod.yml` for B or `file=compose.multi.yaml` for C. For an online rebuild run these commands in the same shell.

```sh
docker compose -f "$file" config -q
docker compose -f "$file" build --pull
docker compose -f "$file" up -d --force-recreate
docker compose -f "$file" ps
```

After a configuration-only change, validate and run `docker compose -f "$file" up -d --force-recreate`. Check login, projector, WebSocket status and a sample request. Rebuilding an older release cannot recover a previous meeting.

### Troubleshooting a stale title or rejected login

Startup reads the file once. Docker requires `/app/config.json` via `REDELISTE_CONFIG`. The file is mounted at runtime. `.dockerignore` excludes it from the image. Building alone does not replace a running container. Direct execution looks next to `main.py`. Set `REDELISTE_CONFIG` to an absolute path for another location. Save UTF-8 JSON with or without a BOM.

From your existing project directory adjust the first two lines below. A uses the values shown, B uses `file=docker-compose.prod.yml` with `service=redeliste`, C uses `file=compose.multi.yaml` with e.g. `service=group-a`. For customized or older deployments use the actual file, service and Compose project name. List services with `docker compose -f "$file" config --services`. The check requires a running application container and prints no password values.

```sh
file=docker-compose.yml
service=redeliste
docker compose -f "$file" config -q
docker compose -f "$file" ps -a
id=$(docker compose -f "$file" ps -a -q "$service")
docker inspect --format '{{.Image}} {{.State.StartedAt}} {{.Config.WorkingDir}} {{range .Mounts}}{{if eq .Destination "/app/config.json"}}{{.Source}} -> {{.Destination}}{{end}}{{end}}' "$id"
docker compose -f "$file" exec -T "$service" python - <<'PY'
from pathlib import Path
from json import loads
from urllib.request import build_opener, ProxyHandler
from html.parser import HTMLParser

class Title(HTMLParser):
    active = False
    text = ""
    def handle_starttag(self, tag, attrs):
        self.active = tag == "title"
    def handle_endtag(self, tag):
        self.active = False
    def handle_data(self, data):
        if self.active:
            self.text += data

path = Path("/app/config.json")
print("file:", path.is_file())
try:
    values = loads(path.read_text(encoding="utf-8-sig"))
    assert isinstance(values, dict)
    print("title:", repr(values.get("title")) if isinstance(values.get("title"), str) else "-")
    for role in ("user", "admin"):
        value = values.get(role + "_password")
        print(role, "configured:", isinstance(value, str) and bool(value))
except (OSError, ValueError, AssertionError):
    raise SystemExit("config.json: invalid or inaccessible")
client = build_opener(ProxyHandler({}))
with client.open("http://127.0.0.1:5005/", timeout=5) as response:
    page = Title()
    html = response.read().decode()
    page.feed(html)
    print("live title:", repr(page.text))
    print("session.js v2:", "/static/session.js?v=2" in html)
PY
```

- Missing or wrong mount source: check the file on the Docker host and paths relative to the Compose file. Existing group files such as `./config_group1.json` can still mount directly at `/app/config.json`.
- Wrong file title: check for a different file or stale single-file mount after an editor replaced it. Correct file title but different live title: check for a runtime override or an older process. Restoring defaults uses the startup values only.
- Correct internal title but wrong external title: check the domain, Caddy upstream, group routing, proxy cache and a private browser tab. This version uses `session.js?v=2`. Inspect only the login path and HTTP status. A proxy can also return 401. A 404/405 suggests routing or version mismatch. Never share headers, request bodies, HAR files or full configuration dumps.
- If the service cannot start, run the first part through `docker inspect`. Test the configuration in a new container with `docker compose -f "$file" run --rm --no-deps "$service" python -c 'import main; print("OK")'`. The Compose files discard container logs.

**Between meetings only**, recreate the affected service with the variables above. This discards all session data for that list. Omit `--build` for configuration-only changes.

```sh
docker compose -f "$file" up -d --build --force-recreate --no-deps "$service"
```

## Development, tests and CI

With Playwright and Chromium installed, `python smoke_config.py` runs two isolated local starts and checks both roles, UTF-8, reload and a changed title. It uses temporary test files only and needs no external test server.

Use Python 3.12 in the project directory. Unit and integration tests in pytest run without a separate server. Use a clean test copy without a production `config.json`.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
```

For manual operation with your own configuration, run the Uvicorn command below without the leading file check. For **each** standalone integration script, start a fresh empty localhost instance with default passwords in terminal 1. Port 5005 must be free. Never run these scripts against a live meeting.

```sh
test ! -e config.json && .venv/bin/uvicorn main:app --host 127.0.0.1 --port 5005 --workers 1 --no-access-log --log-level warning
```

In terminal 2 use the same directory for the browser test. Instead of downloading Chromium, point `CHROMIUM` to an existing executable.

```sh
. .venv/bin/activate
python -m pip install playwright
python -m playwright install chromium
python smoke.py
```

Stop terminal 1 with Ctrl+C, start the server afresh and run `.venv/bin/python benchmark.py` in terminal 2. The benchmark creates synthetic requests and reactions. Stop the test server afterwards.

After changing Tailwind classes or CSS run `npm ci && sh build.sh` with Node.js and npm. Review generated files in `static/`. The [Tests workflow](.github/workflows/test.yml) installs Python dependencies on Ubuntu and runs pytest and `docker build .` on pushes and pull requests. Browser and load tests are separate.

Start a fresh instance as above for `python smoke_beamer.py`. The test requires the native Document Picture-in-Picture API. Use `HEADED=1 python smoke_beamer.py` on a graphical desktop. Verified in headless Chromium 158, including resizing and live updates with the originating tab suspended. Window stacking over PowerPoint, screen sharing and other operating systems were not verified.

**Verification.** 21 pytest tests passed, including a process restart. Starlette warns about deprecated httpx TestClient support. The Chromium test exercised settings validation, cancellation, applying changes, restoring defaults, reconnecting and reloads for both roles, regular and GO ownership, tab isolation, role switching, an invalid token and login, joining, calling a speaker, starting the timer, reacting and withdrawing across all three views. A separate Uvicorn restart test signed out both roles. Mobile viewport tested, no physical phone. In the local benchmark with 20 entries, 100 connections, 25 reconnects and 30 reactions, delivery to all clients took a median 3.89 ms, p95 6.42 ms and maximum 7.99 ms. This was a single loopback measurement without TLS. Capacity will vary. All three YAML files passed Compose schema validation and Caddy 2.6.2 validated both Caddy configurations. Docker build, running Compose services, public certificates, hosted CI and a physical QR scan were not verified.
