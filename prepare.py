"""Validate map coverage and produce a versioned release manifest."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

version = int(sys.argv[1])
path = Path("topo.mbtiles")
size = path.stat().st_size
if version < 1 or not 0 < size < 2**31:
    raise SystemExit("Invalid version or release size")
db = sqlite3.connect("file:topo.mbtiles?mode=ro", uri=True)
if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
    raise SystemExit("Invalid SQLite file")
expected = {tuple(map(int, line.split())) for line in Path("coverage.txt").read_text().splitlines()}
actual = {(z, x, 2**z - 1 - y) for z, x, y in db.execute(
    "SELECT zoom_level, tile_column, tile_row FROM tiles WHERE length(tile_data)>0")}
if not expected or actual != expected:
    raise SystemExit("Map does not match coverage.txt")
digest = hashlib.sha256()
with path.open("rb") as source:
    for chunk in iter(lambda: source.read(1024 * 1024), b""):
        digest.update(chunk)
manifest = dict(version=version, bytes=size, sha256=digest.hexdigest())
Path("map.json").write_text(json.dumps(manifest, indent=2) + "\n")
