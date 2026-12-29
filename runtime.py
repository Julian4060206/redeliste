from collections import deque
from dataclasses import dataclass, field


@dataclass
class AppState:
    """Hält die Daten einer Veranstaltung ausschließlich im Arbeitsspeicher des Prozesses."""
    settings_revision: int = 0
    sessions: dict = field(default_factory=dict)
    agenda: str = ""
    timer: "Timer" = field(default_factory=lambda: Timer())
    queue: list = field(default_factory=list)
    client_counter: int = 1
    is_frozen: bool = False
    flame_timestamps: deque = field(default_factory=deque)
    last_flame_by_client: dict = field(default_factory=dict)
    last_flame_count: int = 0


@dataclass
class Timer:
    """Verwaltet die verbleibende Redezeit des aktiven Beitrags."""
    speaker: int | None = None
    allowance: float = 0
    remaining: float = 0
    started: float | None = None

    def sync(self, queue, config, now, action=None):
        """Verarbeitet die Zeitsteuerung und berechnet die Restzeit für alle Ansichten."""
        active = next((p for p in queue if p["active"]), None)
        if not active:
            self.speaker = self.started = None
            self.remaining = 0
            return None
        # Ein Sprecherwechsel setzt die Uhr auf die reguläre Redezeit oder die GO-Zeit.
        if self.speaker != active["id"]:
            self.speaker = active["id"]
            self.allowance = config.get("go_seconds", 60) if active["is_go"] else config.get("speech_seconds", 180)
            self.remaining = self.allowance
            self.started = None
        # Beim Ausblenden pausieren. Auch ein Reset nutzt das Budget dieses Beitrags.
        if not config.get("timer_enabled", True):
            if self.started is not None:
                self.remaining -= now - self.started
                self.started = None
            return None
        if action == "reset":
            self.remaining = self.allowance
            self.started = None
        if action == "start" and self.started is None:
            self.started = now
        elif action == "pause" and self.started is not None:
            self.remaining -= now - self.started
            self.started = None
        elif action == "extend":
            self.remaining += 30
        # Negative Restzeit zeigt die Überziehung an. Die Leitung entscheidet über den Wechsel.
        running = self.started is not None
        return dict(seconds=self.remaining - (now-self.started if running else 0),
                    running=running, warning=config.get("warning_seconds", 15))
