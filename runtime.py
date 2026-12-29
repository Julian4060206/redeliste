from collections import deque
from dataclasses import dataclass, field


@dataclass
class AppState:
    """Hält die Daten einer Veranstaltung ausschließlich im Arbeitsspeicher des Prozesses."""
    queue: list = field(default_factory=list)
    client_counter: int = 1
    is_frozen: bool = False
    flame_timestamps: deque = field(default_factory=deque)
    last_flame_by_client: dict = field(default_factory=dict)
    last_flame_count: int = 0
