# Roadmap

No dates. What is there today is in the [README](../README.md). The names in brackets are tools that can do it already. The list comes from a look at about 50 OpenStreetMap projects in C++, Python, Java, Kotlin, Go, Rust, JavaScript, C#, R and Julia in December 2026.

## Next

- **Larger maps:** tags that `roads` skips in a whole city, and less memory.
- **Matched tracks** tried on real recordings, and directions on foot and by bike compared with other tools (OSRM, Valhalla).

## Later

**Files**
- Read, write and build areas on all cores (osmium). It works, about four times as fast, but Blood then refuses the package in every project that does not grant it `.Scheduler`. So it needs a package of its own.
- `.osm.pbf` blocks packed with lz4 or zstd, and way positions stored in the file (osmium).
- Keep a map up to date from the minutely, hourly or daily change files, given their bytes (pyosmium, Osmosis).
- Changeset files (osmium, paulmach/osm).

**Networks and routes**
- The outline of what can be reached in 10 minutes (Valhalla, GraphHopper).
- Several nodes of one big junction as one (OSMnx, osm2streets).
- Heights and slopes from heights you hand in (OSMnx, Valhalla).
- Turn restrictions with conditions, such as only at certain hours (Valhalla).
- The best order for several stops (OSRM, Valhalla).
- Much faster routes on a whole country, with work done ahead (OSRM).
- Lanes and junctions as shapes, not only as numbers (osm2streets).

**Places**
- Buildings in 3D from their parts, heights and roof shapes (OSM2World).

**Shapes**
- Shapes across the 180th meridian in `cut` and GeoJSON.
- Vector tiles (tilemaker, Planetiler).

## Not planned here

- **Downloading maps.** It needs network access, which this package does without. That would be a package of its own.
- **Drawing maps** (OSMnx, Mapsforge).
- **Databases** (osm2pgsql, GeoDesk).
- **Big tables from elsewhere:** address formats and public holidays of every country (OpenCage, opening-hours-rs), the names and icons of tags (iD, osmfeatures). They change often and have licences of their own. You can hand holidays in.
- **General geometry,** such as buffers and unions (Turf, GEOS).
