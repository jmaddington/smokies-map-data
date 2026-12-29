#!/usr/bin/env python3
"""Build topo.mbtiles from the public-domain USGS Topo tile cache.
Zooms 6-12 reach well past the park so zooming out never shows blank paper; 13-15 cover the trail area; zoom 16 covers a strip about 2.5 km around every trail. Safe to re-run: resumes."""
import concurrent.futures as cf, http.client, json, math, pathlib, sqlite3, sys, threading, time

HOST, PATH = "basemap.nationalmap.gov", "/arcgis/rest/services/USGSTopo/MapServer/tile/%d/%d/%d"
WORKERS, RING, MARGIN, WIDE = 12, 5, 0.04, 0.9

ROOT = pathlib.Path(__file__).resolve().parent

def wanted():
    return {tuple(map(int, line.split())) for line in (ROOT / "coverage.txt").read_text().splitlines()}

local = threading.local()
def get(t):
    z, x, y = t
    for attempt in range(6):
        try:
            if not getattr(local, "c", None): local.c = http.client.HTTPSConnection(HOST, timeout=30)
            local.c.request("GET", PATH % (z, y, x), headers={"User-Agent": "offline-map-builder/1.0"})
            r = local.c.getresponse(); b = r.read()
            if r.status == 200 and b[:3] in (b"\xff\xd8\xff", b"\x89PN"): return t, b
            if r.status == 404: return t, None
        except Exception: pass
        local.c = None; time.sleep(2 ** attempt)
    return t, None

def main():
    want = wanted()
    db = sqlite3.connect(ROOT / "topo.mbtiles")
    db.executescript("""CREATE TABLE IF NOT EXISTS metadata(name TEXT PRIMARY KEY, value TEXT);
      CREATE TABLE IF NOT EXISTS tiles(zoom_level INT, tile_column INT, tile_row INT, tile_data BLOB,
      PRIMARY KEY(zoom_level, tile_column, tile_row)) WITHOUT ROWID;""")
    have = {(z, x, 2 ** z - 1 - y) for z, x, y in db.execute("SELECT zoom_level,tile_column,tile_row FROM tiles")}
    todo = sorted(want - have); print(len(want), "wanted,", len(todo), "to fetch", flush=True)
    failed = []; start = time.time()
    with cf.ThreadPoolExecutor(WORKERS) as ex:
        for i, ((z, x, y), b) in enumerate(ex.map(get, todo), 1):
            if b: db.execute("INSERT OR REPLACE INTO tiles VALUES(?,?,?,?)", (z, x, 2 ** z - 1 - y, b))
            else: failed.append((z, x, y))
            if i % 1000 == 0: db.commit(); print(i, f"{time.time() - start:.0f}s", len(failed), "failed", flush=True)
    for kv in {"name": "Smokies USGS Topo", "format": "jpg", "minzoom": "6", "maxzoom": "16", "type": "baselayer",
               "bounds": '-83.98306,35.39851,-83.00499,35.82502', "attribution": "USGS The National Map"}.items():
        if db.execute("SELECT value FROM metadata WHERE name=?", (kv[0],)).fetchone() == (kv[1],): continue
        db.execute("INSERT OR REPLACE INTO metadata VALUES(?,?)", kv)
    db.commit()
    print("done", db.execute("SELECT count(*), sum(length(tile_data))/1000000 FROM tiles").fetchone(), "failed", len(failed), failed[:5])
    sys.exit(bool(failed))

main()
