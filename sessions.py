"""Verwaltet die zeitlich begrenzten Sitzungen im Arbeitsspeicher."""
import secrets
import time
from dataclasses import dataclass, field

from fastapi import HTTPException

LIFETIME = 8 * 60 * 60


@dataclass
class Session:
    """Trennt die Berechtigung für normale Meldungen, GO-Anträge und den Reaktionszähler."""
    role: str
    expires: float
    normal: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    go: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    client: str = field(default_factory=lambda: secrets.token_urlsafe(24))


def expire(room):
    """Entfernt abgelaufene Sitzungen aus dem Arbeitsspeicher."""
    now = time.monotonic()
    for key in [k for k, s in room.sessions.items() if s.expires <= now]:
        del room.sessions[key]


def lookup(room, key, role):
    """Prüft Rolle und Ablaufzeit auch zwischen zwei Bereinigungsläufen."""
    session = room.sessions.get(key)
    if session and session.role == role and session.expires > time.monotonic():
        return session
    return None


def describe(room, key, role):
    """Gibt nur die noch offenen eigenen Meldungen und die Restlaufzeit zurück."""
    session = lookup(room, key, role)
    if not session:
        raise HTTPException(401, "Sitzung ungültig")
    # Die Zuordnung erfolgt über Besitz-Tokens. Gleiche Namen sind zulässig.
    owned = [
        {k: row[k] for k in ("id", "is_go", "owner_token")}
        for row in room.queue
        if row.get("owner_token") in (session.normal, session.go)
    ]
    return dict(token=key, owned=owned, remaining=max(0, session.expires - time.monotonic()))


def create(room, role):
    """Erzeugt einen zufälligen Sitzungstoken mit fester Gültigkeitsdauer."""
    expire(room)
    if len(room.sessions) >= 10000:
        raise HTTPException(503, "Sitzungslimit erreicht")
    key = secrets.token_urlsafe(32)
    room.sessions[key] = Session(role, time.monotonic() + LIFETIME)
    return describe(room, key, role)
