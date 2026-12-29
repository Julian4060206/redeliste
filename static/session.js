// --- Anmeldung und Sitzungsprüfung im aktuellen Tab ---
let login;
let invalidateSession;
// Im Sitzungsspeicher stehen nur Rolle und Token. Die Zuordnung der Meldungen kennt der Server.
function initSession(role, section, accepted) {
    const storageKey = 'redeliste.session';
    const input = document.getElementById('pwInput');
    const panel = document.getElementById('loginSection');
    const status = document.getElementById('live');
    let current;
    let busy = false;

    // Auch bei gesperrtem Sitzungsspeicher soll die Anmeldung im offenen Fenster funktionieren.
    function forget() {
        try { sessionStorage.removeItem(storageKey); } catch {}
    }

    function request(method, target, headers, body) {
        return fetch('/api/session/' + target, {
            method, headers, body, cache: 'no-store', signal: AbortSignal.timeout(8000)
        });
    }

    // Nach Ablauf oder Zurückweisung keine weiteren Änderungen mit dem alten Token senden.
    invalidateSession = () => {
        if (!current) return;
        current = null;
        forget();
        document.getElementById(section).classList.add('hidden');
        statusLive(false);
        location.reload();
    };

    // Nach F5 die vorhandene Sitzung prüfen. Nur eine neue Anmeldung benötigt das Passwort.
    async function authenticate(saved) {
        if (busy || current || (!saved && !input.value)) return;
        busy = true;
        panel.inert = true;
        const secret = input.value;
        input.value = '';
        try {
            const res = saved
                ? await request('GET', role, {'X-Session': saved})
                : await request('POST', role, {'Content-Type': 'application/json'},
                    JSON.stringify({password: secret}));
            if (res.status === 401) {
                // Eine vorgeschaltete Zugriffssperre kann ebenfalls HTTP 401 zurückgeben.
                const detail = (await res.json().catch(() => null))?.detail;
                if (saved && detail === 'Sitzung ungültig') {
                    forget();
                    status.textContent = 'Sitzung beendet. Bitte neu anmelden.';
                } else if (!saved && detail === 'Falsches Passwort') {
                    status.textContent = 'Falsches Passwort!';
                } else {
                    status.textContent = 'Zugriff verweigert. Server und Proxy prüfen.';
                }
                return;
            }
            if (!res.ok) throw new Error();
            const data = await res.json();
            current = data.token;
            try { sessionStorage.setItem(storageKey, role + ':' + current); }
            catch { alert('Sitzungsspeicher gesperrt. Nach Neuladen bitte erneut anmelden.'); }
            setTimeout(invalidateSession, Math.ceil(data.remaining * 1000));
            panel.classList.add('hidden');
            document.getElementById(section).classList.remove('hidden');
            accepted(data);
        } catch {
            status.textContent = 'Anmeldung nicht bestätigt. Verbindung prüfen und Seite neu laden.';
        } finally {
            busy = false;
            panel.inert = false;
        }
    }

    login = () => authenticate(null);
    status.textContent = 'Bitte anmelden';
    let saved;
    try {
        // Veraltete Schlüssel älterer Versionen aus diesem Tab entfernen.
        for (const key of ['adminToken','userToken','myNormalId','myGoId','ownerTokens','myName']) {
            sessionStorage.removeItem(key);
        }
        saved = sessionStorage.getItem(storageKey);
    } catch {}
    if (!saved) return;
    const [previous, key] = saved.split(':');
    if (!/^(user|admin):[A-Za-z0-9_-]{43}$/.test(saved)) return forget();
    // Beim Rollenwechsel den alten Token lokal entfernen und auf dem Server widerrufen.
    if (previous !== role) {
        forget();
        request('DELETE', previous, {'X-Session': key}).catch(() => {});
        return;
    }
    status.textContent = 'Sitzung wird geprüft …';
    authenticate(key);
}
