import base64, json, os, threading, time, urllib.request
from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
HIST_FILE, MEM_FILE, CFG_FILE = "chat_history.json", "members.json", "admin_cfg.json"
HISTORY = json.load(open(HIST_FILE, encoding="utf-8")) if os.path.exists(HIST_FILE) else []
MEMBERS = json.load(open(MEM_FILE, encoding="utf-8")) if os.path.exists(MEM_FILE) else {}
ADMIN_CFG = json.load(open(CFG_FILE, encoding="utf-8")) if os.path.exists(CFG_FILE) else {"key_url": "https://google.com"}
import base64
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from pywebpush import webpush

VAPID_FILE, SUBS_FILE = "vapid_keys.json", "push_subs.json"
def _load_vapid():
    if os.path.exists(VAPID_FILE):
        return json.load(open(VAPID_FILE, encoding="utf-8"))
    pk = ec.generate_private_key(ec.SECP256R1())
    priv = base64.urlsafe_b64encode(pk.private_numbers().private_value.to_bytes(32, "big")).rstrip(b"=").decode()
    pub_raw = pk.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    pub = base64.urlsafe_b64encode(pub_raw).rstrip(b"=").decode()
    d = {"pub": pub, "priv": priv}
    json.dump(d, open(VAPID_FILE, "w", encoding="utf-8"))
    return d

VAPID = _load_vapid()
SUBS = json.load(open(SUBS_FILE, encoding="utf-8")) if os.path.exists(SUBS_FILE) else {}

def _send_web_push(msg_data):
    sender = (msg_data.get("name") or "").strip().lower()
    body = "📷 Đã gửi ảnh/video" if msg_data.get("media") else (msg_data.get("tr") or msg_data.get("orig") or "Tin nhắn mới")
    payload = json.dumps({"title": msg_data.get("name") or "AppChat ARGMU", "body": body[:120], "icon": "/static/icon-192.png"}, ensure_ascii=False)
    dead = []
    for ep, info in list(SUBS.items()):
        if msg_data.get("_ep") and ep == msg_data.get("_ep"): continue
        try:
            webpush(subscription_info=info["sub"], data=payload, vapid_private_key=VAPID["priv"], vapid_claims={"sub": "mailto:trinhtuananhkg2016@gmail.com"}, ttl=3600)
        except Exception as ex:
            if "410" in str(ex) or "404" in str(ex): dead.append(ep)
    if dead:
        for k in dead: SUBS.pop(k, None)
        try: json.dump(SUBS, open(SUBS_FILE, "w", encoding="utf-8")); threading.Thread(target=_sync_gh_file, args=(SUBS_FILE, SUBS), daemon=True).start()
        except Exception: pass
CLIENTS = {}
_LOCK = threading.Lock()

def _sync_gh_file(fn, data_obj):
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if not tok: return
    repo = os.environ.get("GITHUB_REPO", "trinhtuananhkg2016-cmd/AppChat").strip()
    url = f"https://https://https://github.com{repo}/contents/{fn}"
    hdr = {"Authorization": f"Bearer {tok}", "User-Agent": "AppChat"}
    with _LOCK:
        try:
            sha = None
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=10) as r:
                    sha = json.loads(r.read().decode()).get("sha")
            except Exception: pass
            body = {"message": f"chore: sync {fn}", "content": base64.b64encode(json.dumps(data_obj, ensure_ascii=False).encode()).decode()}
            if sha: body["sha"] = sha
            urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode(), headers={**hdr, "Content-Type": "application/json"}, method="PUT"), timeout=10).close()
        except Exception: pass
def _sync_gh():
    tok = os.environ.get("GITHUB_TOKEN", "").strip()
    if not tok:
        return
    repo = os.environ.get("GITHUB_REPO", "trinhtuananhkg2016-cmd/AppChat").strip()
    url = f"https://https://https://github.com{repo}/contents/{MEM_FILE}"
    hdr = {"Authorization": f"Bearer {tok}", "User-Agent": "AppChat"}
    with _LOCK:
        try:
            sha = None
            try:
                req_g = urllib.request.Request(url, headers=hdr)
                with urllib.request.urlopen(req_g, timeout=10) as r:
                    sha = json.loads(r.read().decode()).get("sha")
            except Exception:
                pass
            raw = json.dumps(MEMBERS, ensure_ascii=False).encode()
            body = {"message": "chore: members", "content": base64.b64encode(raw).decode()}
            if sha:
                body["sha"] = sha
            h2 = {**hdr, "Content-Type": "application/json"}
            req_p = urllib.request.Request(url, data=json.dumps(body).encode(), headers=h2, method="PUT")
            urllib.request.urlopen(req_p, timeout=10).close()
        except Exception:
            pass

def save_members(push_git=False):
    try:
        json.dump(MEMBERS, open(MEM_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    except Exception:
        pass
    if push_git:
        threading.Thread(target=_sync_gh, daemon=True).start()

for m in HISTORY:
    u = (m.get("email") or m.get("name") or "").strip().lower()
    if u and u not in MEMBERS:
        MEMBERS[u] = {
            "uid": u,
            "name": m.get("name") or u.split("@")[0],
            "avatar": m.get("avatar") or m.get("av") or "",
            "char": m.get("char") or "",
            "last_seen": m.get("ts") or 0
        }

def save_hist():
    try:
        json.dump(HISTORY[-200:], open(HIST_FILE, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass

def get_member_list():
    on_u = {v.get("uid") for v in CLIENTS.values() if v.get("uid")}
    arr = []
    seen_on = set()
    for k, v in MEMBERS.items():
        seen_on.add(k)
        arr.append({
            "uid": k,
            "name": v.get("name") or "Thành viên",
            "avatar": v.get("avatar") or "",
            "char": v.get("char") or "", "dob": v.get("dob") or "", "gender": v.get("gender") or "", "bio": v.get("bio") or "",
            "online": k in on_u,
            "last_seen": v.get("last_seen", 0)
        })
    for info in CLIENTS.values():
        uid_c = info.get("uid")
        if uid_c and uid_c not in seen_on:
            arr.append({"uid": uid_c, "name": info.get("name") or uid_c, "avatar": "", "char": "", "online": True, "last_seen": int(time.time())})
    arr.sort(key=lambda x: (0 if x["online"] else 1, -x["last_seen"], x["name"].lower()))
    return arr

async def broadcast_online():
    ml = get_member_list()
    cnt = sum(1 for x in ml if x["online"]) or len(CLIENTS)
    msg = json.dumps({"sys": "online", "count": cnt, "members": ml}, ensure_ascii=False)
    for c in list(CLIENTS.keys()):
        try:
            await c.send_text(msg)
        except Exception:
            pass

@app.get("/")
async def index():
    return FileResponse("static/index.html")

@app.get("/api/emojis")
async def get_emojis():
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "emojis")
    os.makedirs(d, exist_ok=True)
    exts = (".png", ".gif", ".webp", ".jpg", ".jpeg", ".avif", ".svg", ".apng")
    items = [{"name": os.path.splitext(f)[0], "file": f} for f in sorted(os.listdir(d)) if f.lower().endswith(exts)]
    return {"items": items}

@app.get("/api/members")
async def api_members():
    return {"members": get_member_list()}


@app.get("/.well-known/assetlinks.json")
async def assetlinks():
    return [{"relation": ["delegate_permission/common.handle_all_urls"], "target": {"namespace": "android_app", "package_name": "com.onrender.appchat_vct4.twa", "sha256_cert_fingerprints": ["59:22:16:F3:2C:89:20:85:32:DD:CA:0A:A5:37:9A:A9:9C:FA:9B:57:75:7E:02:21:1F:20:42:96:C2:69:F0:FB", "BE:5F:8A:FE:1A:C5:67:DF:A3:CA:D2:A5:70:DE:41:1F:05:47:CA:88:B5:AA:92:09:6D:11:17:21:B1:73:96:33", "F2:E5:1C:C1:4A:13:5B:8D:8E:26:D1:03:C9:C4:3D:01:9F:22:22:50:2F:AF:38:2B:2F:73:A1:31:D8:E2:A4:9C"]}}]

@app.get("/api/vapid_pub")
async def get_vapid_pub():
    return {"pub": VAPID["pub"]}

@app.post("/api/push_sub")
async def save_push_sub(d: dict):
    sub = d.get("sub")
    if sub and sub.get("endpoint"):
        SUBS[sub["endpoint"]] = {"sub": sub, "name": d.get("name") or ""}
        try: json.dump(SUBS, open(SUBS_FILE, "w", encoding="utf-8")); threading.Thread(target=_sync_gh_file, args=(SUBS_FILE, SUBS), daemon=True).start()
        except Exception: pass
    return {"ok": True}

@app.post("/api/push_test")
async def push_test(d: dict):
    _send_web_push({"name": "AppChat Test", "tr": "Thông báo chạy ngầm đã hoạt động chuẩn!"})
    return {"ok": True, "subs": len(SUBS)}

@app.get("/ping")
async def ping():
    return {"ok": True, "online": len(CLIENTS), "ts": int(time.time())}

async def _send_all(s: str):
    for c in list(CLIENTS.keys()):
        try:
            await c.send_text(s)
        except Exception:
            CLIENTS.pop(c, None)

@app.websocket("/ws")
async def ws_chat(ws: WebSocket):
    await ws.accept()
    CLIENTS[ws] = {"uid": "", "name": ""}
    await broadcast_online()
    try:
        for m in HISTORY[-100:]:
            await ws.send_text(json.dumps(m, ensure_ascii=False))
        while True:
            d = json.loads(await ws.receive_text())
            if d.get("sys") == "hello":
                u = (d.get("email") or d.get("name") or "").strip().lower()
                if u:
                    nm_low = (d.get("name") or "").strip().lower()
                    for k_old in list(MEMBERS.keys()):
                        if k_old != u and "@" not in k_old and (MEMBERS[k_old].get("name") or "").strip().lower() == nm_low:
                            MEMBERS.pop(k_old, None)
                    CLIENTS[ws] = {"uid": u, "name": d.get("name") or ""}
                    o = MEMBERS.get(u, {})
                    nr = {
                        "uid": u,
                        "name": (d.get("name") or o.get("name") or u.split("@")[0]).strip(),
                        "avatar": (d.get("avatar") or o.get("avatar") or "").strip(),
                        "char": (d.get("char") or o.get("char") or "").strip(), "dob": (d.get("dob") or o.get("dob") or "").strip(), "gender": (d.get("gender") or o.get("gender") or "").strip(), "bio": (d.get("bio") or o.get("bio") or "").strip(),
                        "last_seen": int(time.time())
                    }
                    chg = (u not in MEMBERS or any(o.get(k) != nr[k] for k in ("name", "avatar", "char", "dob", "gender", "bio")))
                    is_bot = (not u or "robottest" in u or nr["name"].strip().lower() in ("", "khách", "robottest"))
                    if not is_bot:
                        MEMBERS[u] = nr
                    if not is_bot: save_members(push_git=chg)
                    await broadcast_online()
                continue
            if d.get("avatar") and d.get("name"):
                for k_m, v_m in MEMBERS.items():
                    if v_m.get("name","").lower() == d["name"].lower() and v_m.get("avatar") != d["avatar"]:
                        v_m["avatar"] = d["avatar"]
                        save_members(push_git=True)
            d["ts"] = int(time.time())
            d.setdefault("id", f"{d['ts']}_{len(HISTORY)}_{os.urandom(2).hex()}")
            HISTORY.append(d)
            if len(HISTORY) > 200:
                HISTORY.pop(0)
            save_hist()
            await _send_all(json.dumps(d, ensure_ascii=False)); threading.Thread(target=_send_web_push, args=(d,), daemon=True).start()
    except Exception:
        pass
    finally:
        CLIENTS.pop(ws, None)
        await broadcast_online()

@app.get("/api/cfg")
async def get_cfg():
    return ADMIN_CFG

@app.post("/api/cfg")
async def set_cfg(d: dict):
    if d.get("email", "").lower() != "trinhtuananhkg2016@gmail.com":
        return {"ok": False}
    if d.get("key_url"):
        ADMIN_CFG["key_url"] = d["key_url"].strip()
        try:
            json.dump(ADMIN_CFG, open(CFG_FILE, "w", encoding="utf-8"), ensure_ascii=False)
        except Exception:
            pass
    return {"ok": True, "cfg": ADMIN_CFG}
