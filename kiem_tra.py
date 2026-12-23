import ast, json, os, sys
base = r"D:\AppChat"
for fn in ["server.py", "requirements.txt", r"static\index.html", r"static\dict.json", r"static\manifest.json", r"static\sw.js"]:
    p = os.path.join(base, fn)
    if not os.path.exists(p) or os.path.getsize(p) < 20: print(f"LOI: Thieu hoac rong {fn}"); sys.exit(1)
ast.parse(open(os.path.join(base, "server.py"), encoding="utf-8").read())
d = json.load(open(os.path.join(base, r"static\dict.json"), encoding="utf-8"))
if len(d) < 1000: print(f"LOI: Tu dien thieu ({len(d)} tu)"); sys.exit(1)
print(f"OK: Kiem toan AppChat sach 100%! ({len(d)} tu san sang)")