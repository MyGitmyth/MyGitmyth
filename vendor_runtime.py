"""Copy only Pyodide core and the sqlite3 package from the official release archive."""
import json
import shutil
from pathlib import Path
import sys
source=Path(sys.argv[1])
dest=Path("site/runtime")
dest.mkdir(parents=True,exist_ok=True)
for name in ("pyodide.js","pyodide.asm.js","pyodide.asm.wasm","python_stdlib.zip","pyodide-lock.json"):
    shutil.copy2(source/name,dest/name)
for p in source.glob("*LICENSE*"): 
    if p.is_file(): shutil.copy2(p,dest/p.name)
packages=json.loads((source/"pyodide-lock.json").read_text())["packages"]
seen=set()
def copy_package(name):
    if name in seen: return
    seen.add(name)
    info=packages[name]
    shutil.copy2(source/info["file_name"],dest/info["file_name"])
    for dep in info.get("depends",[]): copy_package(dep)
copy_package("sqlite3")
print("Vendored local Python package dependencies:",sorted(seen))
