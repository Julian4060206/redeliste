"""Öffentliche Einstellungen der laufenden Veranstaltung."""
import re
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, TypeAdapter, field_validator


class Settings(BaseModel):
    """Nur hier ausdrücklich aufgeführte Felder dürfen die Anwendung verlassen."""
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, allow_inf_nan=False)

    title: str = Field(default="Redeliste", min_length=1, max_length=120)
    speech_seconds: int = Field(default=180, ge=1, le=86400)
    go_seconds: int = Field(default=60, ge=1, le=86400)
    warning_seconds: int = Field(default=15, ge=0, le=86400)
    flame_cooldown_seconds: float = Field(default=5.0, ge=0, le=86400)
    timer_enabled: bool = True
    flames_enabled: bool = True
    agenda_enabled: bool = False
    participant_url: str = Field(default="", max_length=512)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        if not value.strip() or not value.isprintable():
            raise ValueError("Ungültiger Titel")
        return value.strip()

    @field_validator("participant_url")
    @classmethod
    def check_url(cls, value):
        """Der QR-Code ist öffentlich. Keine Zugangsdaten oder URL-Parameter zulassen."""
        if not value:
            return value
        if (not value.startswith(("https://", "http://")) or not value.isprintable()
                or re.search(r'[\s\\?#]|%(?![a-fA-F0-9]{2})', value)):
            raise ValueError("Ungültige Adresse")
        url = urlsplit(value)
        if (not url.hostname or "@" in url.netloc or "%" in url.netloc
                or url.netloc.endswith(":") or url.port == 0):
            raise ValueError("Ungültiger Server")
        parsed = TypeAdapter(HttpUrl).validate_python(value)
        if not parsed.host.startswith("[") and any(
            not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", part)
            for part in parsed.host.rstrip(".").split(".")
        ):
            raise ValueError("Ungültiger Hostname")
        return value


def public_values(config):
    """Filtert vor der Verarbeitung auch unbekannte private Konfigurationsschlüssel aus."""
    return {name: config.get(name, field.default) for name, field in Settings.model_fields.items()}
