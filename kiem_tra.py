import ast, json, os, sys
from datetime import datetime
base = r"D:\AppChat"; loi = []
spec = json.load(open(os.path.join(base, "Tính năng AppChat.json"), encoding="utf-8"))
for fn, cfg in spec.items():
    if fn == "Kich_Ban_Gia_Lap_Bat_Buoc": continue
    p = os.path.join(base, fn)
    if not os.path.exists(p): loi.append(f"Thieu tep {fn}"); continue
    src = open(p, encoding="utf-8").read()
    if fn.endswith(".py"):
        try: ast.parse(src, filename=p)
        except Exception as e: loi.append(f"Loi cu phap {fn}: {e}")
    for ten, code in cfg.get("Tinh_Nang_Hoat_Dong", {}).items():
        if code not in src: loi.append(f"{fn} [MAT tinh nang '{ten}']")
    for bad in cfg.get("Cam_Code_Cu_Xung_Dot", []):
        if bad in src: loi.append(f"{fn} [CHAN code cu xung dot]: {bad}")
d = json.load(open(os.path.join(base, r"static\dict.json"), encoding="utf-8"))
if len(d) < 1000: loi.append(f"Thieu tu dien ({len(d)} tu)")
now_s = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
log_p = os.path.join(base, "LICH_SU_LAM_VIEC.txt")
if loi:
    print("\033[91m[THẤT BẠI] PHÁT HIỆN LỖI:\n - " + "\n - ".join(loi) + "\033[0m")
    if os.path.exists(log_p): open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THẤT BẠI] {'; '.join(loi)}")
    sys.exit(1)
msg_ok = f"Rà soát & kiểm toán AppChat sạch 100%! ({len(d)} từ sẵn sàng)"
print(f"\033[92m[THÀNH CÔNG] {msg_ok}\033[0m")
if os.path.exists(log_p): open(log_p, "a", encoding="utf-8").write(f"\n- **[{now_s}]:** [THÀNH CÔNG] {msg_ok}")
qr_p = os.path.join(base, "Quy tắc powershell.txt")
if os.path.exists(qr_p):
    head_q = open(qr_p, encoding="utf-8").read().split("3. DANH SÁCH FILE")[0].rstrip()
    ds_f = [f"- {fn} ({datetime.fromtimestamp(os.path.getmtime(os.path.join(base, fn))).strftime('%d/%m %H:%M')})" for fn in sorted(os.listdir(base))]
    open(qr_p, "w", encoding="utf-8").write(head_q + "\n\n3. DANH SÁCH FILE HIỆN CÓ TRONG D:\\AppChat:\n" + "\n".join(ds_f) + "\n")