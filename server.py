import json, os, time
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
HIST_FILE = "chat_history.json"
HISTORY = json.load(open(HIST_FILE, encoding="utf-8")) if os.path.exists(HIST_FILE) else []
CLIENTS = []

def save_hist():
    try:
        with open(HIST_FILE, "w", encoding="utf-8") as f:
            json.dump(HISTORY[-200:], f, ensure_ascii=False)
    except Exception:
        pass

async def broadcast_online():
    msg = json.dumps({"sys": "online", "count": len(CLIENTS)})
    for c in list(CLIENTS):
        try: await c.send_text(msg)
        except Exception: pass

@app.get("/")
async def index(): return FileResponse("static/index.html")

@app.get("/api/emojis")
async def get_emojis():
    emj_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "emojis")
    os.makedirs(emj_dir, exist_ok=True)
    exts = (".png", ".gif", ".webp", ".jpg", ".jpeg", ".avif", ".svg", ".apng")
    items = []
    for fn in sorted(os.listdir(emj_dir)):
        if fn.lower().endswith(exts):
            items.append({"name": os.path.splitext(fn)[0], "file": fn})
    return {"items": items}

@app.get("/ping")
async def ping(): return {"ok": True, "online": len(CLIENTS), "ts": int(time.time())}

async def _send_all(msg_str: str):
    dead = []
    for c in list(CLIENTS):
        try:
            await c.send_text(msg_str)
        except Exception:
            dead.append(c)
    for d in dead:
        if d in CLIENTS:
            CLIENTS.remove(d)

@app.websocket("/ws")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    CLIENTS.append(ws)
    await broadcast_online()
    try:
        for m in HISTORY[-100:]:
            await ws.send_text(json.dumps(m, ensure_ascii=False))
        while True:
            data = json.loads(await ws.receive_text())
            data["ts"] = int(time.time())
            data.setdefault("id", f"{data['ts']}_{len(HISTORY)}_{os.urandom(2).hex()}")
            HISTORY.append(data)
            if len(HISTORY) > 200:
                HISTORY.pop(0)
            save_hist()
            await _send_all(json.dumps(data, ensure_ascii=False))
    except Exception:
        pass
    finally:
        if ws in CLIENTS:
            CLIENTS.remove(ws)
        await broadcast_online()
CFG_FILE = "admin_cfg.json"
ADMIN_CFG = json.load(open(CFG_FILE, encoding="utf-8")) if os.path.exists(CFG_FILE) else {"key_url": "https://aistudio.google.com/app/apikey"}

@app.get("/api/cfg")
async def get_cfg(): return ADMIN_CFG

@app.post("/api/cfg")
async def set_cfg(data: dict):
    if data.get("email", "").lower() != "trinhtuananhkg2016@gmail.com":
        return {"ok": False}
    if data.get("key_url"):
        ADMIN_CFG["key_url"] = data["key_url"].strip()
        try: json.dump(ADMIN_CFG, open(CFG_FILE, "w", encoding="utf-8"), ensure_ascii=False)
        except Exception: pass
    return {"ok": True, "cfg": ADMIN_CFG}
