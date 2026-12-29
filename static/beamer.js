// --- Beamer im nativen Bild-in-Bild-Fenster ---
(() => {
    const controls = document.getElementById('beamerControls');
    if (!controls || window.top !== window) return;
    const button = document.getElementById('beamerOverlay');
    const normal = document.getElementById('beamerNormal');
    const notice = document.getElementById('beamerNotice');
    const direct = location.pathname === '/beamer';
    const api = window.documentPictureInPicture;
    const url = new URL('/beamer', location.href).href;
    let overlay;
    controls.hidden = false;
    normal.hidden = direct;

    // Ein gewöhnliches Fenster bietet keine feste Vordergrundposition.
    normal.addEventListener('click', event => {
        event.preventDefault();
        window.open(url, '_blank', 'popup,noopener,width=350,height=800,left=100,top=100');
    });

    if (!window.isSecureContext || typeof api?.requestWindow !== 'function') {
        button.disabled = true;
        notice.textContent = !window.isSecureContext
            ? 'Vordergrundfenster benötigt HTTPS oder localhost.'
            : 'Dieser Browser unterstützt kein Dokument-Bild-in-Bild. Bitte Desktop-Chrome oder Edge verwenden.';
        return;
    }

    function closed() {
        overlay = null;
        button.setAttribute('aria-pressed', 'false');
        button.textContent = 'Beamer im Vordergrund';
        notice.textContent = '';
    }

    button.addEventListener('click', async () => {
        if (overlay && !overlay.closed) {
            overlay.close();
            closed();
            return;
        }
        button.disabled = true;
        try {
            // Kein asynchroner Zwischenschritt vor der Anfrage: Der Browser prüft die Nutzergeste.
            const pip = await api.requestWindow({width: 350, height: 600});
            overlay = pip;
            pip.addEventListener('pagehide', () => {
                if (overlay === pip) closed();
            }, {once: true});
            const doc = pip.document;
            doc.documentElement.lang = 'de';
            doc.title = 'Redeliste';
            doc.body.style.cssText = 'margin:0;overflow:hidden';
            // Die öffentliche Beamerseite hat ihre eigene Live-Verbindung und lokale Stile.
            const frame = doc.createElement('iframe');
            frame.title = 'Live-Redeliste';
            frame.style.cssText = 'display:block;border:0;width:100vw;height:100vh';
            // Auch der Fenstertitel folgt den Live-Einstellungen der Beamerseite.
            frame.addEventListener('load', () => {
                const title = frame.contentDocument?.querySelector('title');
                if (!title) return;
                const sync = () => { doc.title = title.textContent; };
                sync();
                const observer = new MutationObserver(sync);
                observer.observe(title, {childList: true, characterData: true, subtree: true});
                frame.contentWindow.addEventListener('pagehide', () => observer.disconnect(), {once: true});
            });
            frame.src = url;
            doc.body.appendChild(frame);
            button.setAttribute('aria-pressed', 'true');
            button.textContent = direct ? 'Zurück zur normalen Ansicht' : 'Vordergrundfenster schließen';
            notice.textContent = 'Bild-in-Bild geöffnet. Diesen Tab geöffnet lassen.';
        } catch {
            if (overlay && !overlay.closed) overlay.close();
            closed();
            notice.textContent = 'Bild-in-Bild konnte nicht geöffnet werden. Browserberechtigung prüfen und erneut klicken.';
        } finally {
            button.disabled = false;
        }
    });
})();
