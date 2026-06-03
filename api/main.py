import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect, status
from api.metrics import get_system_metrics
from api.models import Server, ServerIn, ServerOut
from api.auth import verify_api_key
from api.poller import run_poll_loop, poll_server

_store: dict[int, Server] = {}
_counter: int = 0
_background_task: asyncio.Task | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _background_task
    _background_task = asyncio.create_task(run_poll_loop(_store))
    yield
    if _background_task:
        _background_task.cancel()
        try:
            await _background_task
        except asyncio.CancelledError:
            pass

app = FastAPI(title="DevOps Monitoring API", version="1.0", lifespan=lifespan)

@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}

@app.get("/metrics")
async def metrics() -> dict:
    return get_system_metrics()

@app.websocket("/ws/metrics")
async def ws_metrics(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        while True:
            payload = get_system_metrics()
            await websocket.send_json(payload)
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass

@app.post("/servers", response_model=ServerOut, status_code=status.HTTP_201_CREATED)
async def register_server(server_in: ServerIn, token: str = Depends(verify_api_key)) -> Server:
    global _counter
    _counter += 1
    server = Server(
        id=_counter,
        name=server_in.name,
        host=server_in.host,
        port=server_in.port,
        status="unknown"
    )
    _store[_counter] = server
    return server

@app.get("/servers", response_model=list[ServerOut])
async def list_servers(status: str | None = None) -> list[Server]:
    servers = list(_store.values())
    if status:
        servers = [s for s in servers if s.status == status]
    return servers

@app.get("/servers/{server_id}", response_model=ServerOut)
async def get_server(server_id: int) -> Server:
    if server_id not in _store:
        raise HTTPException(status_code=404, detail="Server not found")
    return _store[server_id]

@app.delete("/servers/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_server(server_id: int, token: str = Depends(verify_api_key)) -> None:
    if server_id not in _store:
        raise HTTPException(status_code=404, detail="Server not found")
    del _store[server_id]

@app.post("/servers/{server_id}/check", response_model=ServerOut)
async def trigger_check(server_id: int) -> Server:
    if server_id not in _store:
        raise HTTPException(status_code=404, detail="Server not found")
    server = _store[server_id]
    await poll_server(server_id, server.base_url(), _store)
    return _store[server_id]