# Roadmap

No dates. What is there today is in the [README](../README.md). The names in brackets are tools that can do it already.

## Next

- Larger maps, a city and a country: speed, memory, and which tags `roads` does not understand there.
- Read a file in parallel, one block per core (osmium).
- Work on a map larger than memory: filter and cut while reading (osmium).

## Later

**Files**
- `.osm.pbf` blocks packed with lz4 or zstd (osmium), and way positions stored in the file (osmium).
- The `.o5m` and `.opl` formats (osmium).
- Polygon files (`.poly`) to cut with (osmium).
- Keep a map up to date from the minutely, hourly or daily change files, given their bytes (pyosmium).

**Networks and routes**
- Heights and slopes from an elevation grid you hand in (OSMnx).
- Turn restrictions with conditions, such as only at certain hours.
- Much faster routes on a whole country, with work done ahead (OSRM).
- Match a recorded track to streets (OSRM, Valhalla).

**Places**
- Search by name and address, offline (Nominatim).
- The rest of `opening_hours`: years, sunrise and sunset, week numbers, Easter (opening_hours.js).
- Buildings in 3D from their parts, heights and roof shapes (pyrosm, OSM Buildings).

**Shapes**
- Shapes across the 180th meridian in `cut` and GeoJSON.
- Vector tiles (tilemaker, Planetiler).

## Not planned here

- Downloading maps: it needs network access, which this package does without. That would be a package of its own.
- Drawing maps.
