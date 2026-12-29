# Smokies offline topo maps

Download [topo.mbtiles](https://github.com/jmaddington/smokies-map-data/releases/latest/download/topo.mbtiles)
and [map.json](https://github.com/jmaddington/smokies-map-data/releases/latest/download/map.json)
from the latest release. The JSON contains the integer version, file length in bytes and SHA-256 digest.
Use `shasum -a 256 topo.mbtiles` to verify the file.

These public-domain topographic tiles come from the [USGS National Map](https://www.usgs.gov/programs/national-geospatial-program/national-map).
The package covers Great Smoky Mountains National Park at zoom levels 6–15 with additional zoom 16
coverage near trails. Coverage varies by zoom. This independent project has no USGS or NPS endorsement.

## Rebuild

Use Python 3.9 or newer. Run `python3 fetch_tiles.py` to fetch missing tiles from the
[USGS Topo service](https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer).
The coverage file contains one XYZ coordinate per line in zoom, column, row order.
The builder converts rows to the MBTiles TMS convention. Start with a fresh directory for a full refresh.
USGS updates and SQLite storage order can change the file checksum.

Run `python3 prepare.py 2` with the next unused positive integer to verify coverage and write map.json.
Commit any coverage changes before publishing. Publish both assets together using
`gh release create v2 topo.mbtiles map.json --title "Smokies topo v2" --notes "USGS The National Map"`.
Keep previous releases available for clients that already read their manifests.
