"""Rewrite the move table in README.md from data/*.json (plain python, no Blender needed)."""
import os, json, glob
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for p in sorted(glob.glob(os.path.join(HERE, "data", "*.json"))):
    d = json.load(open(p))
    c = "" if d.get("contact") is None else str(d["contact"])
    rows.append(f"| `{d['name']}` | {', '.join(d.get('tags', []))} | {d['frames']} | {c} | {d.get('bone') or ''} | {d.get('note', '')} | {d['source'].replace('CMU mocap ', 'CMU ')} |")
md = open(os.path.join(HERE, "README.md")).read()
head, _, _ = md.partition("<!-- table -->")
table = ("<!-- table -->\n| Move | Kind | Frames | Contact | Lands with | What it is | Source |\n|---|---|---|---|---|---|---|\n"
         + "\n".join(rows) + "\n")
open(os.path.join(HERE, "README.md"), "w").write(head + table)
print(len(rows), "moves")
