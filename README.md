<p align="center"><img src="docs/banner.png" alt="osm_xml: OpenStreetMap for Blood. A street map of Monaco, and two benchmarks: reading a map takes 23 ms against 378 ms with osmium in Python, building its street network 29 ms against 1,124 ms with OSMnx." width="100%"></p>

# osm_xml

[![test](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml/badge.svg)](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

**OpenStreetMap in [Blood](https://blood-lang.org). Reads a map 16× faster than `osmium` in Python, and builds its street network 38× faster than OSMnx.**

Read and write map files, find places, measure areas, plan routes, and get the roads with their lanes, speeds and signs.

It needs no access to files or the network (`caps: []`): you hand it the bytes and get plain data back. It depends only on Blood's own `xml` and `proto`.

## Install

```sh
blood pkg add github:Ftoy99/osm_xml@v0.1.0
```

Needs Blood 0.0.25.

Why not just `osm`? That name is left free in case Blood gets an official package for it. This one is made by the community and does more than XML, despite its name.

## Use

```blood
let doc = osm_xml.parse(text, osm_xml.Options {})?          // or parse_pbf(bytes, ...)

// Everything with a tag.
for cafe in doc.select("amenity", .Some("cafe")).nodes {
    let name = osm_xml.value_of(cafe.tags, "name") ?? "no name"
}

// The five nearest shops, whether drawn as a point or as a building.
let areas = doc.areas()
let shops = osm_xml.PlaceIndex.new(doc.places(areas, "shop", []))
let near = shops.nearest(osm_xml.LatLon { lat: 52.5, lon: 13.4 }, 5)

// The quickest way by bike.
let net = doc.network(osm_xml.NetworkOptions { mode: .Bicycle })
let way = net.route_between(osm_xml.LatLon { lat: 52.5, lon: 13.4 }, osm_xml.LatLon { lat: 52.501, lon: 13.4 }, .Time)

// Roads for cars, as a simulator or a map renderer needs them.
let found = doc.roads(osm_xml.RoadOptions {})?
```

A complete program is in [`examples/`](examples/main.blood). Run it in a clone of this repository:

```sh
blood run town.main -- examples/town.osm
```

## What is in it

| | |
|---|---|
| **Read** | `parse` for `.osm`, `parse_pbf` for `.osm.pbf` (raw or zlib blocks). `Reader` and `PbfReader` give one element at a time from chunks of any size, for files you do not want in memory |
| **Write** | `write` gives `.osm`, `write_pbf` gives `.osm.pbf`, `to_geojson` and `Area.geojson` give GeoJSON |
| **Find** | `Document.index` by id, `select` by tag, `places` with `PlaceIndex` for what is near a point or in a box, `address` and `building` for the usual tags |
| **Measure** | `coordinates`, `length_metres`, `bounding_box`, and `areas` with holes and islands: `square_metres`, `contains`, `center` |
| **Roads for cars** | `Document.roads` or `read_roads`: lanes, widths, speeds, turn arrows, bridges, sidewalks and cycleways; signals, signs and crossings; turn restrictions; building outlines; and a count of what was not understood |
| **Routes** | `Document.network` for cars, bikes or people on foot; `route` and `route_between` by length or time, with turn restrictions; `routes` for several to choose from, `table` from many to many, `reachable`, `nearest`, `largest_part`, `stats`, `bearing`, and `graphml` for other tools |
| **Opening hours** | `OpeningHours.parse`, then `state` (open at this local time?) and `next_change`. What it does not know, such as sunrise or a year, it says so instead of guessing |
| **Public transport** | `Document.transit`: lines with their number, operator and colour, stops in order, and shape |
| **Sort out** | `filter` and `with_ids` with everything they refer to, `cut` to a box, `cut_polygon`, `cut_area`, `parents`, `missing_refs`, `sort`, `renumber`, `tag_counts`, `summary` |
| **Change** | `parse_changes` and `write_changes` for `.osc`, `apply`, `changes_between` two documents, `merge`, `at_time` for history files |

Every public name has a comment that says what it does and where its limits are.

## How fast

All of Monaco, 48,636 map elements, on a Ryzen 9 7900. Best of ten runs.

| Job | osm_xml | Python | |
|---|---|---|---|
| Read everything into memory | **23 ms**, 13 MB | osmium 378 ms, 51 MB | **16×** |
| Build the walking network | **29 ms**, 17 MB | OSMnx 1,124 ms, 1,216 MB | **38×** |
| | | pyrosm 1,344 ms, 257 MB | **45×** |
| Network and 200 routes | **47 ms**, 20 MB | OSMnx 1,688 ms, 1,216 MB | **35×** |
| Build all areas | **39 ms**, 15 MB | osmium 64 ms, 33 MB | **1.6×** |

Two things to know when reading it. `osmium` is C++ inside: it is slow when Python handles every element, and quick when C++ does the work, as for the areas. And the tools do not agree on what a walking network is, so their numbers of junctions differ (4,703 here, 3,345 in OSMnx, 3,956 in pyrosm).

The results were compared as well: all 2,318 areas have the same size as in `osmium` (which makes 56 more, as it also counts closed lines whose tags do not mean an area), and 200 routes the same length as `networkx` finds on the same network.

Run it on your own map, for example one from [Geofabrik](https://download.geofabrik.de):

```sh
blood build --release bench.main -o build/bench
uv run --no-project --python 3.12 --with osmium --with osmnx --with pyrosm \
    python benchmark/compare.py build/bench monaco-latest.osm.pbf
```

## Good to know

- **Files are not trusted.** Bad input gives an `Error` with a kind, the element's id and the place in the file. `Options` holds the limits on size, nesting and counts: 256 MiB for one file by default, and a `.pbf` file may unpack to four times that.
- **Tags are full of typos.** One that cannot be read never stops `roads`: it is counted in `skipped`, and the road gets the default of its class. The defaults are common European values, not measured ones; pass your own in `RoadOptions.classes`. Speeds such as `DE:rural` are read for the countries the OpenStreetMap wiki gives a number for.
- **Written files read back as the same document**, but for the coordinates of deleted nodes, if they stay within the reader's limits, which `write` does not check.
- **Lengths** are on a sphere, within 0.6 % of the true distance.
- **The 180th meridian:** `cut` and GeoJSON do not split a shape there. An area around a pole is reported, not computed.
- **User names** in a file are not read.
- **How far it is tested:** with invented, random and damaged files, and with Monaco as `.osm` and `.osm.pbf`: nothing was lost by reading and writing, and the areas agree with those Python's Shapely computes. No country or large city has been tried yet.
- **Not here:** downloading maps and drawing them. See [the roadmap](docs/ROADMAP.md).

## Working on it

| Folder | |
|---|---|
| `src/` | the data model and `Document` |
| `src/format/` | `.osm`, `.osm.pbf`, `.osc`, GeoJSON |
| `src/map/` | areas, places, map tools, opening hours, public transport |
| `src/streets/` | roads, networks, routes |
| `tests/` | named after the file they test; `readme_tests` runs the code on this page |
| `examples/`, `benchmark/` | programs of their own, not part of the package |

`blood check`, `blood lint` and `blood test` must pass; GitHub runs them on every push.

Found a mistake? Open an issue, best with a few lines of `.osm` that show it.

## Licence

The code is under the [MIT licence](LICENSE). OpenStreetMap data is © OpenStreetMap contributors, under the [ODbL](https://www.openstreetmap.org/copyright): if you use or share it, say so.
