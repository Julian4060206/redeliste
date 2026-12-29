"""Lasttest nur auf einer leeren lokalen Instanz mit den Testpasswörtern ausführen."""
import asyncio
import json
import time
import httpx
import websockets


async def receive(ws):
    """Überspringt Lebenszeichen, damit nur die eigentlichen Nutzdaten gemessen werden."""
    while (msg := json.loads(await ws.recv())).get("heartbeat"):
        pass
    return msg


async def connect():
    """Prüft nach jedem Verbindungsaufbau den vollständigen Ausgangsstand."""
    ws = await websockets.connect("ws://127.0.0.1:5005/ws?compact=1", proxy=None)
    assert len((await receive(ws))["list"]) == 20
    return ws


async def run():
    """Misst die Zeit vom Senden der Flamme bis zum Empfang bei allen Testclients."""
    async with httpx.AsyncClient(trust_env=False, base_url="http://127.0.0.1:5005", headers={"X-User-Token":"user"}) as c:
        for i in range(20):
            (await c.post("/api/join", json={"name":f"Test{i}"})).raise_for_status()
        sockets = await asyncio.gather(*(connect() for _ in range(100)))
        times = []
        for i in range(30):
            # Nach der Hälfte der Messungen ein Viertel der Verbindungen neu aufbauen.
            if i == 15:
                await asyncio.gather(*(ws.close() for ws in sockets[:25]))
                sockets[:25] = await asyncio.gather(*(connect() for _ in range(25)))
            start = time.perf_counter()
            (await c.post("/api/reaction/flame", headers={"X-Client-Id":str(i)})).raise_for_status()
            messages = await asyncio.gather(*(receive(ws) for ws in sockets))
            assert all("list" not in m and m["flames_60s"] == i+1 for m in messages)
            times.append((time.perf_counter()-start)*1000)
        print("ms median, p95, max", *(sorted(times)[i] for i in (14,28,29)))
        await asyncio.gather(*(ws.close() for ws in sockets))


asyncio.run(asyncio.wait_for(run(),60))
