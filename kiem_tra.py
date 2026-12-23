import ast, builtins, json, os, sys
from datetime import datetime
base = r"D:\AppChat"; os.chdir(base); loi = []
spec = json.load(open(os.path.join(base, "Tính năng AppChat.json"), encoding="utf-8"))
for fn, cfg in spec.items():
    if fn == "Kich_Ban_Gia_Lap_Bat_Buoc": continue
    p = os.path.join(base, fn)
    if not os.path.exists(p): loi.append(f"Thieu tep {fn}"); continue
    src = open(p, encoding="utf-8").read()
    if fn.endswith(".py"):
        try:
            tree = ast.parse(src, filename=p)
            used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
            for n in ast.walk(tree):
                if isinstance(n, ast.Import):
                    for a in n.names:
                        nm = a.asname or a.name.split(".")[0]
                        if nm not in used: loi.append(f"Thua import '{nm}' trong {fn}")
        except Exception as e: loi.append(f"Loi cu phap {fn}: {e}")
    for ten, code in cfg.get("Tinh_Nang_Hoat_Dong", {}).items():
        if code not in src: loi.append(f"{fn} [MAT tinh nang '{ten}']")
    for bad in cfg.get("Cam_Code_Cu_Xung_Dot", []):
        if bad in src: loi.append(f"{fn} [CHAN code cu xung dot]: {bad}")
for jf in [r"static\dict.json", r"static\manifest.json"]:
    try: json.load(open(os.path.join(base, jf), encoding="utf-8"))
    except Exception as e: loi.append(f"Loi JSON {jf}: {e}")
sys.path.insert(0, base)
try:
    import server as srv_mod
    if not hasattr(srv_mod, "broadcast_online"): loi.append("Thieu ham broadcast_online")
except Exception as e: loi.append(f"Loi gia lap server.py: {e}")
d = json.load(open(os.path.join(base, r"static\dict.json"), encoding="utf-8"))
if len(d) < 1000: loi.append(f"Thieu tu dien ({len(d)} tu)")

import asyncio, re as _re
html_src = open(os.path.join(base, r"static\index.html"), encoding="utf-8").read()
for _nm, _pt in [("O nhap #inp", r'id=["\']inp["\']'), ("Phim Enter", r'Enter'), ("Nut gui #btnSend", r'id=["\']btnSend["\']'), ("Ham sendMsg", r'function\s+sendMsg')]:
    if not _re.search(_pt, html_src): loi.append(f"Gia lap UI: Thieu {_nm}")
_bm = _re.search(r'<button[^>]*id=["\']btnSend["\'][^>]*>', html_src)
if _bm and 'type="button"' not in _bm.group(0) and "type='button'" not in _bm.group(0):
    loi.append("Gia lap UI: Nut #btnSend thieu type='button'")

class _FakeWS:
    def __init__(self, msgs):
        self.inbox = list(msgs)
        self.outbox = []
    async def accept(self): pass
    async def send_text(self, t): self.outbox.append(t)
    async def receive_text(self):
        if not self.inbox:
            raise srv_mod.WebSocketDisconnect(1000)
        return self.inbox.pop(0)

async def _run_ws_sim():
    old_hist = list(srv_mod.HISTORY)
    fws = _FakeWS([json.dumps({"name": "SimBot", "lang": "vi", "orig": "__SIM_TEST__", "tr": "__SIM_TEST__", "mode": "0-AI"})])
    await srv_mod.ws_chat(fws)
    srv_mod.HISTORY[:] = old_hist
    srv_mod.save_hist()
    return any("__SIM_TEST__" in x for x in fws.outbox)

try:
    if not asyncio.run(_run_ws_sim()):
        loi.append("Gia lap WS: Gui tin nhan khong nhan duoc phan hoi!")
except Exception as _se:
    loi.append(f"Loi gia lap chat WS: {_se}")

now_s = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
log_p = os.path.join(base, "LICH_SU_LAM_VIEC.txt")
if loi:
    print("\033[91m[THẤT BẠI] PHÁT HIỆN LỖI:\n - " + "\n - ".join(loi) + "\033[0m")
    if os.path.exists(log_p): open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THẤT BẠI] {'; '.join(loi)}")
    sys.exit(1)
msg_ok = f"Rà soát & kiểm toán 5 lớp AppChat sạch 100%! ({len(d)} từ sẵn sàng)"
print(f"\033[92m[THÀNH CÔNG] {msg_ok}\033[0m")
if os.path.exists(log_p): open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THÀNH CÔNG] {msg_ok}")
qr_p = os.path.join(base, "Quy tắc powershell.txt")
if os.path.exists(qr_p):
    head_q = open(qr_p, encoding="utf-8").read().split("3. DANH SÁCH FILE")[0].rstrip()
    ds_f = [f"- {fn} ({datetime.fromtimestamp(os.path.getmtime(os.path.join(base, fn))).strftime('%d/%m %H:%M')})" for fn in sorted(os.listdir(base))]
    open(qr_p, "w", encoding="utf-8").write(head_q + "\n\n3. DANH SÁCH FILE HIỆN CÓ TRONG D:\\AppChat:\n" + "\n".join(ds_f) + "\n")