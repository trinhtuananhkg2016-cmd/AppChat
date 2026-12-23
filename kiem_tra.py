try:
    import ctypes; ctypes.windll.kernel32.SetConsoleMode(ctypes.windll.kernel32.GetStdHandle(-11), 7)
except Exception:
    pass
import ast, asyncio, json, os, re, sys
from datetime import datetime

base = r"D:\AppChat"
os.chdir(base)
loi = []

# ==============================================================================
# PHAN 1: KIEM TRA CHUAN - THUA - THIEU CODE (PYTHON, HTML, CSS, JS, JSON)
# ==============================================================================
spec = json.load(open(os.path.join(base, "Tính năng AppChat.json"), encoding="utf-8"))
for fn, cfg in spec.items():
    if fn == "Kich_Ban_Gia_Lap_Bat_Buoc": continue
    p = os.path.join(base, fn)
    if not os.path.exists(p):
        loi.append(f"[THIEU FILE] Khong tim thay {fn}")
        continue
    src = open(p, encoding="utf-8").read()
    if fn.endswith(".py"):
        try:
            tree = ast.parse(src, filename=p)
            used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
            for n in ast.walk(tree):
                if isinstance(n, ast.Import):
                    for a in n.names:
                        nm = a.asname or a.name.split(".")[0]
                        if nm not in used:
                            loi.append(f"[THUA CODE] Thua import '{nm}' trong {fn}")
        except Exception as e:
            loi.append(f"[LOI CU PHAP] {fn}: {e}")
    for ten, code in cfg.get("Tinh_Nang_Hoat_Dong", {}).items():
        if code not in src:
            loi.append(f"[THIEU CODE] {fn} mat tinh nang '{ten}'")
    for bad in cfg.get("Cam_Code_Cu_Xung_Dot", []):
        if bad in src:
            loi.append(f"[THUA/XUNG DOT] {fn} dinh code cam: {bad}")

for jf in [r"static\dict.json", r"static\manifest.json"]:
    try:
        json.load(open(os.path.join(base, jf), encoding="utf-8"))
    except Exception as e:
        loi.append(f"[LOI JSON] {jf}: {e}")

d = json.load(open(os.path.join(base, r"static\dict.json"), encoding="utf-8"))
if len(d) < 1000:
    loi.append(f"[THIEU TU DIEN] Chi co {len(d)} tu (yeu cau >= 1000)")

html_src = open(os.path.join(base, r"static\index.html"), encoding="utf-8").read()
if len(re.findall(r"<script", html_src, re.I)) != len(re.findall(r"</script>", html_src, re.I)):
    loi.append("[LOI CU PHAP HTML] The <script> mo va dong khong khop nhau!")

# Kiem tra bien JS khai bao trung (const/let)
decls = re.findall(r"\b(?:const|let)\s+([a-zA-Z0-9_$]+)\s*=", html_src)
seen_d = set()
for var_name in decls:
    if var_name in seen_d and var_name in ("HK", "ADMIN_MAIL", "CID", "DICT", "I18N", "EMJS"):
        loi.append(f"[THUA/TRUNG CODE] Bien '{var_name}' bi khai bao trung trong index.html!")
    seen_d.add(var_name)

# ==============================================================================
# PHAN 2: GIA LAP TRAI NGHIEM TUNG TINH NANG TU DAU TOI CUOI
# ==============================================================================
sys.path.insert(0, base)
try:
    import server as srv_mod
except Exception as e:
    loi.append(f"[LOI KHOI DONG SERVER] {e}")
    srv_mod = None

# 1. Gia lap Man hinh cho & Dang nhap
for el_id in ["bootLoader", "loginGate", "topAvBtn"]:
    if f'id="{el_id}"' not in html_src and f"id='{el_id}'" not in html_src:
        loi.append(f"[TRAI NGHIEM 1 - DANG NHAP] Thieu phan tu #{el_id}")

# 2. Gia lap Thanh chat, Phim Enter & Nut gui
for el_id in ["inp", "btnSend", "chat"]:
    if f'id="{el_id}"' not in html_src and f"id='{el_id}'" not in html_src:
        loi.append(f"[TRAI NGHIEM 2 - CHAT] Thieu phan tu #{el_id}")
bm = re.search(r'<button[^>]*id=["\']btnSend["\'][^>]*>', html_src)
if bm and 'type="button"' not in bm.group(0) and "type='button'" not in bm.group(0):
    loi.append("[TRAI NGHIEM 2 - CHAT] Nut #btnSend thieu type='button' (de bi ket khi bam Enter)")
if "Enter" not in html_src or "sendMsg()" not in html_src:
    loi.append("[TRAI NGHIEM 2 - CHAT] Thieu bat phim Enter hoac ham sendMsg()")

# 3. Gia lap Bam Emoji
if 'id="emjBox"' not in html_src or "toggleEmj()" not in html_src or "EMJS" not in html_src:
    loi.append("[TRAI NGHIEM 3 - EMOJI] Khung chon Emoji (#emjBox) hoac ham toggleEmj() bi hong")

# 4. Gia lap Gui Anh HD / Video (Cloudinary)
if 'id="fup"' not in html_src or "upMedia(" not in html_src or "cloudinary" not in html_src:
    loi.append("[TRAI NGHIEM 4 - GUI ANH/VIDEO] Nut chon file (#fup) hoac ham upload Cloudinary bi thieu")

# 5. Gia lap Sua Ho So
for el_id in ["profModal", "pNm", "pDob", "pGen", "pChar", "pBio"]:
    if f'id="{el_id}"' not in html_src:
        loi.append(f"[TRAI NGHIEM 5 - HO SO] Thieu o nhap ho so #{el_id}")
if "saveProf()" not in html_src or "upAvatar(" not in html_src:
    loi.append("[TRAI NGHIEM 5 - HO SO] Thieu ham luu ho so saveProf() hoac doi avatar")

# 6. Gia lap Vao Cai Dat (Ngon ngu, Key Gemini, Xoa lich su 500 tin)
for el_id in ["modal", "cfgName", "cfgLang", "kpInp", "btnClrHist"]:
    if f'id="{el_id}"' not in html_src:
        loi.append(f"[TRAI NGHIEM 6 - CAI DAT] Thieu phan tu cai dat #{el_id}")
if "saveCfg()" not in html_src or "confirmKey()" not in html_src or "clearLocalHist()" not in html_src:
    loi.append("[TRAI NGHIEM 6 - CAI DAT] Thieu ham luu cai dat / luu Key / xoa lich su")

# 7. Gia lap Luong Gui & Nhan Tin Nhan + Gui Anh qua WebSocket Server & API Admin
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

async def _e2e_server_sim():
    old_hist = list(srv_mod.HISTORY)
    test_msgs = [
        json.dumps({"name": "TestUser", "lang": "vi", "orig": "__E2E_TEXT__", "tr": "__E2E_TEXT__", "mode": "0-AI"}),
        json.dumps({"name": "TestUser", "lang": "vi", "orig": "Anh HD", "tr": "", "mode": "HD", "media": "https://cloudinary.com", "mtype": "image"})
    ]
    fws = _FakeWS(test_msgs)
    await srv_mod.ws_chat(fws)
    srv_mod.HISTORY[:] = old_hist
    srv_mod.save_hist()
    ok_txt = any("__E2E_TEXT__" in x for x in fws.outbox)
    ok_img = any("cloudinary.com" in x for x in fws.outbox)
    if not ok_txt:
        loi.append("[TRAI NGHIEM 7 - SERVER WS] Ket: Gui tin nhan chu khong phan hoi!")
    if not ok_img:
        loi.append("[TRAI NGHIEM 7 - SERVER WS] Ket: Gui goi tin Anh HD khong phan hoi!")

if srv_mod:
    try:
        asyncio.run(_e2e_server_sim())
    except Exception as e:
        loi.append(f"[TRAI NGHIEM 7 - SERVER WS] Loi khi chay gia lap: {e}")

# ==============================================================================
# KET LUAN & GHI NHAT KY
# ==============================================================================

# 8. Gia lap Chong do man hinh cho (#bootLoader) & Kiem tra may chu Render that
if "getElementById('bootLoader');if(l)l.style.display='none';" not in html_src:
    loi.append("[TRAI NGHIEM 8 - CHONG DO] Thieu co che tu mo khoa man hinh cho #bootLoader sau 1.5s!")
try:
    import urllib.request as _ur
    _url = open(os.path.join(base, "linkwed.txt"), encoding="utf-8").read().strip().rstrip("/") + "/ping"
    _res = _ur.urlopen(_url, timeout=15).read().decode("utf-8", "ignore")
    if '"ok":true' not in _res.replace(" ", ""):
        loi.append(f"[TRAI NGHIEM 8 - RENDER] May chu phan hoi bat thuong: {_res[:80]}")
except Exception as _re_err:
    loi.append(f"[TRAI NGHIEM 8 - RENDER] Khong ket noi duoc may chu that: {_re_err}")


if "http://w3.org" not in html_src:
    loi.append("[TRAI NGHIEM 1 - AVATAR] Anh dai dien mac dinh SVG thieu namespace chuan!")


# 9. Kiem tra kha nang bam nut & lop phu che khuat
if 'id="topAvBtn"' not in html_src or "toggleAvDrop" not in html_src or "z-index:50" not in html_src:
    loi.append("[TRAI NGHIEM 9 - BAM NUT] Nut Avatar #topAvBtn thieu su kien bam hoac bi lop khac de!")

now_s = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
log_p = os.path.join(base, "LICH_SU_LAM_VIEC.txt")
if loi:
    print("\033[91m[THẤT BẠI] PHÁT HIỆN LỖI KHI KIỂM TRA & GIẢ LẬP:\n - " + "\n - ".join(loi) + "\033[0m")
    if os.path.exists(log_p):
        open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THẤT BẠI] {'; '.join(loi)}")
    sys.exit(1)

msg_ok = f"Kiểm toán code & giả lập trải nghiệm 7 tính năng AppChat sạch 100%! ({len(d)} từ sẵn sàng)"
print(f"\033[92m[THÀNH CÔNG] {msg_ok}\033[0m")
if os.path.exists(log_p):
    open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THÀNH CÔNG] {msg_ok}")
qr_p = os.path.join(base, "Quy tắc powershell.txt")
if os.path.exists(qr_p):
    head_q = open(qr_p, encoding="utf-8").read().split("3. DANH SÁCH FILE")[0].rstrip()
    ds_f = [f"- {fn} ({datetime.fromtimestamp(os.path.getmtime(os.path.join(base, fn))).strftime('%d/%m %H:%M')})" for fn in sorted(os.listdir(base))]
    open(qr_p, "w", encoding="utf-8").write(head_q + "\n\n3. DANH SÁCH FILE HIỆN CÓ TRONG D:\\AppChat:\n" + "\n".join(ds_f) + "\n")
