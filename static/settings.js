// --- Einstellungen der Versammlungsleitung ---
(() => {
    const dialog = document.getElementById('settingsDialog');
    const form = document.getElementById('settingsForm');
    const error = document.getElementById('settingsError');
    const result = document.getElementById('settingsResult');
    const fields = [...form.querySelectorAll('input[name]')];
    let revision;
    let pending = false;

    // Ein Entwurf bleibt lokal. Spätere Servermeldungen überschreiben keine Eingaben.
    document.getElementById('openSettings').onclick = () => {
        if (!online || !liveSettings) {
            result.textContent = 'Bitte auf die Live-Verbindung warten.';
            return;
        }
        result.textContent = error.textContent = '';
        revision = settingsRevision;
        for (const field of fields) {
            const value = liveSettings[field.name];
            if (field.type === 'checkbox') field.checked = value;
            else field.value = value;
        }
        dialog.showModal();
        dialog.scrollTop = 0;
    };
    document.getElementById('cancelSettings').onclick = () => dialog.close();
    dialog.oncancel = event => { if (pending) event.preventDefault(); };
    dialog.onclose = () => form.reset();

    function warn(text) {
        error.textContent = text;
        error.scrollIntoView({block: 'nearest'});
    }

    // Änderungen genau einmal senden und erst nach Bestätigung Erfolg anzeigen.
    async function save(reset) {
        if (pending) return;
        if (!online) return warn('Keine Live-Verbindung. Bitte warten.');
        if (revision !== settingsRevision) return warn('Einstellungen wurden geändert. Bitte erneut öffnen.');
        if (reset && !confirm('Startwerte aus der beim Serverstart geladenen Konfiguration für alle übernehmen?')) return;
        const values = {};
        for (const field of fields) {
            values[field.name] = field.type === 'checkbox' ? field.checked :
                field.type === 'number' ? field.valueAsNumber : field.value;
        }
        pending = true;
        error.textContent = '';
        form.setAttribute('aria-busy','true');
        for (const control of form.elements) control.disabled = true;
        try {
            const response = await fetch('/api/admin/settings' + (reset ? '/reset' : ''), {
                method: reset ? 'POST' : 'PATCH',
                headers: {'X-Admin-Token': token, 'Content-Type':'application/json', 'If-Match':String(revision)},
                body: reset ? undefined : JSON.stringify(values),
                signal: AbortSignal.timeout(10000)
            });
            if (response.status === 401) return invalidateSession();
            const data = await response.json();
            if (!response.ok) return warn(typeof data.detail === 'string' ? data.detail : 'Eingaben prüfen.');
            dialog.close();
            result.textContent = reset ? 'Startwerte wiederhergestellt.' : 'Einstellungen übernommen.';
        } catch {
            warn('Keine Bestätigung. Bitte den aktuellen Stand prüfen, bevor du erneut speicherst.');
        } finally {
            pending = false;
            form.removeAttribute('aria-busy');
            for (const control of form.elements) control.disabled = false;
        }
    }
    form.onsubmit = event => { event.preventDefault(); save(false); };
    document.getElementById('resetSettings').onclick = () => save(true);
})();
