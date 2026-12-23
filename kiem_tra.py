import ast, ctypes, json, os, re, socket, sys, threading, time
from datetime import datetime

base = r"D:\AppChat"
os.chdir(base)
loi = []

def _cprint(txt, col):
    try:
        h = ctypes.windll.kernel32.GetStdHandle(-11)
        ctypes.windll.kernel32.SetConsoleTextAttribute(h, col)
        print(txt)
        ctypes.windll.kernel32.SetConsoleTextAttribute(h, 7)
    except Exception:
        print(txt)

# ==============================================================================
# TANG 1: KIEM TOAN MA NGUON CHUAN - THUA - THIEU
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

d = json.load(open(os.path.join(base, r"static\dict.json"), encoding="utf-8"))
if len(d) < 1000:
    loi.append(f"[THIEU TU DIEN] Chi co {len(d)} tu (yeu cau >= 1000)")

# ==============================================================================
# TANG 2: DUNG MAY CHU WEB THAT & CHO TRINH DUYET CHROMIUM BAM THAT TUNG NUT
# ==============================================================================
sys.path.insert(0, base)
try:
    import uvicorn
    import server as srv_mod
    from playwright.sync_api import sync_playwright
except Exception as e:
    loi.append(f"[LOI MOI TRUONG GIA LAP] {e}")
    srv_mod = None

if srv_mod and not loi:
    old_hist = list(srv_mod.HISTORY)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    cfg_uv = uvicorn.Config(srv_mod.app, host="127.0.0.1", port=port, log_level="error")
    uv_srv = uvicorn.Server(cfg_uv)
    th = threading.Thread(target=uv_srv.run, daemon=True)
    th.start()
    time.sleep(1.2)

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 412, "height": 820})
            page = context.new_page()
            js_errs = []
            page.on("pageerror", lambda err: js_errs.append(str(err)))

            # Gia lap da dang nhap Google de vao thang phong chat
            page.add_init_script("""
                localStorage.setItem('appchat_g_email', 'test@gmail.com');
                localStorage.setItem('appchat_cfg', JSON.stringify({name:'RobotTest',lang:'vi',cloud:'nc8qmax0',preset:'appchat'}));
            """)
            page.goto(f"http://127.0.0.1:{port}/", wait_until="domcontentloaded", timeout=15000)

            # 1. Kiem tra man hinh cho tu tat
            try:
                page.wait_for_selector("#bootLoader", state="hidden", timeout=4000)
            except Exception:
                loi.append("[GIA LAP THAT 1 - MAN HINH CHO] Bi do o man hinh cho #bootLoader qua 4 giay!")

            # 2. Kiem tra Avatar goc trai hien anh & chuot bam that mo menu
            av_ok = page.evaluate("() => { const i = document.getElementById('topAvBtn'); return i && i.complete && i.naturalWidth > 0; }")
            if not av_ok:
                loi.append("[GIA LAP THAT 2 - AVATAR] Vong tron Avatar #topAvBtn bi trong, khong tai duoc hinh!")
            try:
                page.click("#topAvBtn", timeout=2500)
                if not page.locator("#avDrop.show").is_visible():
                    loi.append("[GIA LAP THAT 2 - AVATAR] Bam vao #topAvBtn nhung menu #avDrop khong mo ra!")
            except Exception as e:
                loi.append(f"[GIA LAP THAT 2 - AVATAR] Khong bam chuot duoc vao #topAvBtn (bi lop khac che): {str(e).splitlines()[0]}")

            # 3. Kiem tra mo & luu Ho So
            try:
                page.locator("#avDrop .avd-item").first.click(timeout=2000)
                page.fill("#pChar", "DK - RobotTest", timeout=2000)
                page.click("#btnSaveProf", timeout=2000)
                if page.locator("#profModal.show").is_visible():
                    loi.append("[GIA LAP THAT 3 - HO SO] Bam Luu ho so nhung bang khong dong!")
            except Exception as e:
                loi.append(f"[GIA LAP THAT 3 - HO SO] Loi thao tac Ho so: {str(e).splitlines()[0]}")

            # 4. Kiem tra mo Cai Dat & doi ngon ngu
            try:
                page.click("#topAvBtn", timeout=2000)
                page.locator("#avDrop .avd-item").nth(1).click(timeout=2000)
                page.click("#fbEs", timeout=2000)
                page.click("#fbVi", timeout=2000)
                page.click("#btnKeyOpen", timeout=2000)
                if not page.locator("#keyModal.show").is_visible():
                    loi.append("[GIA LAP THAT 4 - CAI DAT] Khong mo duoc o nhap Key Gemini!")
                page.click("#btnKeyCancel", timeout=2000)
                page.click("#btnSaveCfg", timeout=2000)
            except Exception as e:
                loi.append(f"[GIA LAP THAT 4 - CAI DAT] Loi thao tac Cai dat: {str(e).splitlines()[0]}")

            # 5. Kiem tra bam nut Emoji & chon 1 bieu tuong
            try:
                page.click(".btn-emj", timeout=2000)
                if page.locator("#emjBox span").count() < 10:
                    loi.append("[GIA LAP THAT 5 - EMOJI] Bang Emoji bi rong, khong co bieu tuong!")
                else:
                    page.locator("#emjBox span").first.click(timeout=2000)
                    if not page.input_value("#inp"):
                        loi.append("[GIA LAP THAT 5 - EMOJI] Bam chon Emoji nhung khong nhay vao o chat!")
                    if "??" in page.locator("#emjBox").inner_text(): loi.append("[GIA LAP THAT 5 - EMOJI] Loi font dau ?? trong bang Emoji!")
                    page.locator(".emj-tab").nth(1).click(timeout=2000)
            except Exception as e:
                loi.append(f"[GIA LAP THAT 5 - EMOJI] Loi thao tac Emoji: {str(e).splitlines()[0]}")

            # 6. Kiem tra go chu & bam phim Enter gui tin nhan that
            try:
                page.fill("#inp", "__ROBOT_CHAT_OK__", timeout=2000)
                page.press("#inp", "Enter", timeout=2000)
                page.wait_for_selector("#chat .msg:has-text('__ROBOT_CHAT_OK__')", timeout=4000)
            except Exception as e:
                loi.append(f"[GIA LAP THAT 6 - CHAT ENTER] Go chu bam Enter khong gui/hien tin nhan: {str(e).splitlines()[0]}")

            # 8. Kiem tra mo Danh sach thanh vien
            try:
                page.evaluate("() => { if(window._syncMeNow) _syncMeNow(); openMemModal(); }"); page.wait_for_timeout(800)
                page.wait_for_selector("#memModal.show", timeout=2000)
                if not page.locator("#memList .mem-dot").first.is_visible():
                    loi.append("[GIA LAP THAT 8 - DANH SACH THANH VIEN] Thieu cham xanh online!")
                page.click("#memModal .mem-close", timeout=2000)
            except Exception as e:
                loi.append(f"[GIA LAP THAT 8 - DANH SACH THANH VIEN] {str(e).splitlines()[0]}")

            # 7. Kiem tra loi JS ngam trong Console trinh duyet
            for je in js_errs:
                loi.append(f"[GIA LAP THAT 7 - LOI JS CONSOLE] {je}")

            browser.close()
    finally:
        uv_srv.should_exit = True
        srv_mod.HISTORY[:] = old_hist
        srv_mod.save_hist()

# ==============================================================================
# KET LUAN & GHI NHAT KY
# ==============================================================================
now_s = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
log_p = os.path.join(base, "LICH_SU_LAM_VIEC.txt")
if loi:
    _cprint("[THẤT BẠI] ROBOT GIẢ LẬP PHÁT HIỆN LỖI THỰC TẾ:\n - " + "\n - ".join(loi), 12)
    if os.path.exists(log_p):
        open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THẤT BẠI] {'; '.join(loi)}")
    sys.exit(1)

msg_ok = f"Robot trình duyệt thật đã test sạch 100% toàn bộ 7 tính năng AppChat! ({len(d)} từ sẵn sàng)"
_cprint(f"[THÀNH CÔNG] {msg_ok}", 10)
if os.path.exists(log_p):
    open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THÀNH CÔNG] {msg_ok}")
qr_p = os.path.join(base, "Quy tắc powershell.txt")
if os.path.exists(qr_p):
    head_q = open(qr_p, encoding="utf-8").read().split("3. DANH SÁCH FILE")[0].rstrip()
    ds_f = [f"- {fn} ({datetime.fromtimestamp(os.path.getmtime(os.path.join(base, fn))).strftime('%d/%m %H:%M')})" for fn in sorted(os.listdir(base))]
    open(qr_p, "w", encoding="utf-8").write(head_q + "\n\n3. DANH SÁCH FILE HIỆN CÓ TRONG D:\\AppChat:\n" + "\n".join(ds_f) + "\n")
