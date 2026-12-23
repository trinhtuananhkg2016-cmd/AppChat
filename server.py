import json, os, time
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
HISTORY, CLIENTS = [], []

@app.get("/")
async def index(): return FileResponse("static/index.html")

@app.get("/ping")
async def ping(): return {"ok": True, "ts": int(time.time())}

@app.websocket("/ws")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    CLIENTS.append(ws)
    for m in HISTORY[-100:]: await ws.send_text(json.dumps(m, ensure_ascii=False))
    try:
        while True:
            data = json.loads(await ws.receive_text())
            data["ts"] = int(time.time())
            HISTORY.append(data)
            if len(HISTORY) > 200: HISTORY.pop(0)
            msg_str = json.dumps(data, ensure_ascii=False)
            for c in list(CLIENTS):
                try: await c.send_text(msg_str)
                except Exception: pass
    except WebSocketDisconnect:
        if ws in CLIENTS: CLIENTS.remove(ws)