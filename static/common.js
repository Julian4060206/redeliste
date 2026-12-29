// Namen als Text behandeln, auch wenn die Liste anschließend per innerHTML entsteht.
function escapeName(name) {
    const span = document.createElement('span');
    span.textContent = name;
    return span.innerHTML;
}
// Beim Zurückblättern kann der Browser eine veraltete Seite aus dem Speicher anzeigen.
window.addEventListener('pageshow', event => {
    if (event.persisted) location.reload();
});

// --- Gemeinsame WebSocket-Verbindung der jeweiligen Ansicht ---
function subscribe(render) {
    let delay = 400;
    let instance;
    function open() {
        const url = new URL('/ws?compact=1', location.href);
        url.protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
        const socket = new WebSocket(url);
        let watchdog;
        // Bleiben auch die Lebenszeichen aus, gilt der angezeigte Stand als veraltet.
        function refresh() {
            clearTimeout(watchdog);
            watchdog = setTimeout(() => { statusLive(false); socket.close(); }, 18000);
        }
        refresh();
        socket.onmessage = event => {
            refresh();
            const message = JSON.parse(event.data);
            // Nach einem Serverneustart können dieselben IDs zu anderen Meldungen gehören.
            if (message.instance) {
                if (instance && instance !== message.instance) return location.reload();
                instance = message.instance;
            }
            if (message.settings) applySettings(message.settings, message.revision);
            if ("agenda" in message) document.getElementById("agenda").textContent = message.agenda;
            if ("timer" in message) syncClock(message.timer);
            if (!message.heartbeat) render(message);
            statusLive(true);
            delay = 400;
        };
        socket.onclose = () => {
            clearTimeout(watchdog);
            statusLive(false);
            // Die zufällige Verzögerung verteilt gleichzeitige Verbindungsversuche.
            setTimeout(open, delay + Math.random() * 400);
            delay = Math.min(12000, delay * 2);
        };
    }
    open();
}

let online = false;
// --- Verbindungsstatus und Änderungen an der Liste ---
function statusLive(ready) {
    online = ready;
    if (!ready) clearInterval(tick);
    const label = document.getElementById('live');
    label.textContent = ready ? '● Live' : '⚠ Verbindung unterbrochen · Anzeige veraltet';
    label.style.color = ready ? '#16a34a' : '#dc2626';
}

// Bei einem Timeout kann die Aktion bereits ausgeführt sein. Keine automatische Wiederholung.
async function post(url, options) {
    if (!online) {
        alert('Offline – bitte auf Live-Verbindung warten.');
        throw new Error('offline');
    }
    let response;
    try {
        response = await fetch(url, {...options, signal: AbortSignal.timeout(10000)});
        if (!response.ok && response.status !== 401 &&
            !(response.status === 403 && url === '/api/join') &&
            !(response.status === 429 && url.endsWith('/flame'))) throw new Error();
    } catch (error) {
        alert('Änderung nicht bestätigt. Bitte den aktuellen Stand prüfen.');
        throw error;
    }
    if (response.status === 401) {
        invalidateSession();
        throw new Error("expired");
    }
    return response;
}

let tick;
// --- Redezeit zwischen zwei Servermeldungen anzeigen ---
function syncClock(timer) {
    clearInterval(tick);
    const controls = document.getElementById('timerControls');
    if (controls) controls.hidden = !timer;
    const clock = document.getElementById('clock');
    clock.textContent = '';
    if (!timer) return;
    // Die lokale Uhr überbrückt nur die Zeit bis zur nächsten Synchronisierung.
    const start = performance.now();
    function draw() {
        const left = timer.seconds - (timer.running ? (performance.now()-start)/1000 : 0);
        const seconds = Math.ceil(Math.abs(left));
        const label = left < 0 ? 'Überzeit +' : timer.running ? 'Redezeit ' : 'Pause ';
        clock.style.color = left < 0 ? '#dc2626' : left <= timer.warning ? '#d97706' : '';
        clock.textContent = label + Math.floor(seconds/60) + ':' + String(seconds%60).padStart(2,'0');
    }
    draw();
    tick = setInterval(draw, 200);
}

// --- Öffentliche Einstellungen nach Anmeldung, Änderungen und Neuverbindung ---
let liveSettings;
let settingsRevision = -1;
function applySettings(values, revision) {
    if (revision <= settingsRevision) return;
    const previous = liveSettings;
    liveSettings = values;
    settingsRevision = revision;
    const admin = document.getElementById('adminSection');
    const heading = document.querySelector('h1');
    heading.textContent = (admin ? 'Admin: ' : '') + values.title;
    document.title = (admin ? 'Admin - ' : '') + values.title;

    const agendaButton = document.getElementById('agendaButton');
    if (agendaButton) agendaButton.hidden = !values.agenda_enabled;
    const qr = document.getElementById('participantQr');
    if (qr && previous?.participant_url !== values.participant_url) {
        qr.hidden = !values.participant_url;
        // Der Browser lädt nur das lokal erzeugte Bild, niemals die eingetragene Adresse.
        if (values.participant_url) qr.src = '/participant.svg?v=' + revision;
        else qr.removeAttribute('src');
    }
    document.dispatchEvent(new CustomEvent('settingschange', {detail: {previous, values}}));
}
