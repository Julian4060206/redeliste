import asyncio
import json
from contextlib import suppress


class ConnectionManager:
    """Versendet den Listenstand in derselben Reihenfolge an alle verbundenen Ansichten."""
    def __init__(self, snapshot):
        self.snapshot = snapshot
        self.clients = set()
        # Dieselbe Sperre schützt den ersten Listenstand und alle folgenden Aktualisierungen.
        self.order = asyncio.Lock()

    async def send(self, ws, text):
        """Begrenzt die Sendezeit und trennt nicht erreichbare Clients."""
        try:
            await asyncio.wait_for(ws.send_text(text), timeout=2)
        except Exception:
            self.disconnect(ws)
            with suppress(Exception):
                await asyncio.wait_for(ws.close(code=1013), timeout=1)

    async def connect(self, ws):
        """Verschickt beim Verbindungsaufbau zuerst den vollständigen Listenstand."""
        await ws.accept()
        async with self.order:
            self.clients.add(ws)
            await self.send(ws, json.dumps(self.snapshot()))

    def disconnect(self, ws):
        self.clients.discard(ws)

    async def broadcast(self, flame_pulse=False, reaction=False):
        """Verteilt Änderungen und berücksichtigt ältere Clients ohne Kurzformat."""
        async with self.order:
            compact = None
            if reaction:
                compact = json.dumps(self.snapshot(flame_pulse, reaction=True))
            # Nur Clients mit compact=1 können eine Flamme ohne vollständige Liste verarbeiten.
            legacy = [ws for ws in self.clients if ws.query_params.get("compact") != "1"]
            full = json.dumps(self.snapshot(flame_pulse)) if legacy or not reaction else None
            await self.batch(legacy, full)
            await self.batch(self.clients.difference(legacy), compact or full)

    async def batch(self, clients, text):
        """Begrenzt die Zahl gleichzeitiger Sendevorgänge auf 64."""
        clients = list(clients)
        for i in range(0, len(clients), 64):
            await asyncio.gather(*(self.send(ws, text) for ws in clients[i:i+64]))

    async def heartbeat(self, timer):
        """Sendet im Kurzformat ein Lebenszeichen mit der aktuellen Redezeit."""
        async with self.order:
            await self.batch([ws for ws in self.clients if ws.query_params.get("compact") == "1"], json.dumps({"heartbeat": True, "timer": timer}))
