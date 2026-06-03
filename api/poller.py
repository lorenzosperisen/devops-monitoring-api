import asyncio
import httpx
from api.models import Server

async def poll_server(server_id: int, url: str, store: dict[int, Server]) -> None:
    if server_id not in store:
        return
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{url}/health")
            if response.status_code == 200:
                store[server_id].status = "UP"
            else:
                store[server_id].status = "DEGRADED"
    except httpx.RequestException:
        store[server_id].status = "DOWN"

async def run_poll_loop(store: dict[int, Server], interval: int = 10) -> None:
    while True:
        if store:
            tasks = [
                poll_server(server_id, server.base_url(), store)
                for server_id, server in store.items()
            ]
            await asyncio.gather(*tasks)
        await asyncio.sleep(interval)