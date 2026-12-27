<p align="center"><img src="docs/banner.png" alt="osm_xml: OpenStreetMap for Blood. A street map of Monaco, and two benchmarks: reading a map takes 23 ms against 378 ms with osmium in Python, building its street network 29 ms against 1,124 ms with OSMnx." width="100%"></p>

# osm_xml

[![test](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml/badge.svg)](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml)
[![licence: MIT](https://img.shields.io/badge/licence-MIT-blue)](LICENSE)

**OpenStreetMap in [Blood](https://blood-lang.org). Reads a map 16× faster than `osmium` in Python, and builds its street network 38× faster than OSMnx.**

Read and write map files, search by name, find places, measure areas, plan routes with directions, check opening hours, and get the roads with their lanes, speeds and signs. No access to files or network (`caps: []`): you hand it bytes and get plain data back. Its only dependencies are Blood's own `xml` and `proto`.

[Start](#start) · [Recipes](#recipes) · [What is in it](#what-is-in-it) · [How fast](#how-fast) · [Good to know](#good-to-know) · [Versions](#versions) · [Roadmap](docs/ROADMAP.md)

## Start

> This page describes the coming 0.2.0, which renames some fields. The line below installs 0.1.0: for that, read [its own README](https://github.com/Ftoy99/osm_xml/blob/v0.1.0/README.md).

```sh
blood pkg add github:Ftoy99/osm_xml@v0.1.0
```

It needs Blood 0.0.24 or newer. Get a map, for example [Monaco from Geofabrik](https://download.geofabrik.de/europe/monaco.html), and put this into `main.blood` of a project named `app`:

```blood
namespace app

pub fn main() needs { std.sys.Fs, std.sys.Stdio } fails { std.sys.IoError, osm_xml.Error } {
    let doc = osm_xml.parse_pbf(std.sys.Fs.read("monaco-latest.osm.pbf")?, osm_xml.Options {})?
    let casino = osm_xml.LatLon { lat: 43.7392, lon: 7.4283 }
    let palace = osm_xml.LatLon { lat: 43.7314, lon: 7.4202 }

    // The three cafés nearest to the casino.
    let cafes = osm_xml.PlaceIndex.new(doc.places(doc.areas(), "amenity", ["cafe"]))
    for found in cafes.nearest(casino, 3) {
        std.sys.Stdio.write_out("${found.place.name}: ${std.f64.round(found.metres)} m\n")?
    }

    // The way to the palace, on foot.
    let streets = doc.network(osm_xml.NetworkOptions { mode: .Foot })
    if streets.route_between(casino, palace, .Time) is .Some(way) {
        std.sys.Stdio.write_out("Palace: ${std.f64.round(way.metres)} m, ${std.f64.round(way.seconds / 60.0)} min\n")?
    }
}
```

```console
$ blood run
Café de Paris: 56.0 m
Veuve Clicquot Lounge Solaire: 182.0 m
Le Palace Café: 285.0 m
Palace: 1709.0 m, 22.0 min
```

Without a map at hand, clone this repository and run the examples, which bring an invented one:

| Run | Shows |
|---|---|
| `blood run town.main` | [what is in a file](examples/main.blood), its streets and a walk |
| `blood run town.places.main` | [the nearest cafés](examples/places.blood), and which are open |
| `blood run town.route.main` | [the same trip](examples/route.blood) by car and on foot |
| `blood run town.shapes.main` | [parks as GeoJSON](examples/shapes.blood) for a web map |

## Recipes

Roads for cars, with lanes, speeds, signs and turn restrictions:

```blood
let found = doc.roads(osm_xml.RoadOptions {})?
for road in found.roads {
    let lanes = road.forward + road.backward + road.both_ways
    let kmh = road.kmh_forward
}
```

Is it open on Monday, 4 January 2027, at 12:30?

```blood
let hours = osm_xml.OpeningHours.parse("Mo-Fr 09:00-12:00,14:00-18:00; PH off")?
let when = osm_xml.LocalTime { year: 2027, month: 1, day: 4, hour: 12, minute: 30 }
let state = hours.state(when, osm_xml.Holidays {})       // .Some(.Closed)
```

Search by name or address, and tell in which town the result is:

```blood
let names = osm_xml.NameIndex.new(doc)
let towns: Vec<osm_xml.Area> = []
for area in doc.areas().areas {
    if osm_xml.value_of(area.tags, "boundary") == .Some("administrative") {
        towns.push(area.clone())
    }
}
let borders = osm_xml.AreaIndex.new(towns)
for hit in names.find("12 rue du nord", 5) {
    for i in borders.at(hit.at) {                        // the smallest first
        let town = osm_xml.value_of(towns[i].tags, "name")
    }
}
```

What to tell the driver:

```blood
let streets = doc.network(osm_xml.NetworkOptions {})
if streets.route_between(here, there, .Time) is .Some(way) && streets.directions(way) is .Some(steps) {
    for step in steps {
        // step.maneuver (.Left, .Roundabout { exit }, ...), step.name, step.metres, step.seconds
    }
}
```

Every park as a shape for a web map:

```blood
let shapes: Vec<str> = []
for area in doc.areas().areas {
    if osm_xml.value_of(area.tags, "leisure") == .Some("park") && area.geojson() is .Some(shape) {
        shapes.push(shape)
    }
}
let geojson = osm_xml.feature_collection(shapes)
```

Only the buildings, with the nodes they need, as a new file:

```blood
let buildings = doc.filter({ _, _, tags => osm_xml.value_of(tags, "building") is .Some(_) }, true)
let bytes = osm_xml.write_pbf(buildings)?
```

### Larger maps

To protect your program from harmful files, a reader stops at 10 million elements (tags and node references count too) and 256 MiB. A city or a country can have more. Then you get an `Error` of kind `Limit`, and can allow more:

```blood
let doc = osm_xml.parse_pbf(bytes, osm_xml.Options { max_elements: 50_000_000 })?
```

| Map from Geofabrik, December 2026 | Elements | Reading it | Memory |
|---|---|---|---|
| Luxembourg, 48 MB | 14.5 million | 2 s | 0.8 GB |
| Berlin, 101 MB | 32.5 million | 5 s | 1.8 GB |

If you need only a part of a large map, `TagSieve` and `CutSieve` filter and cut it while reading. All railways of Berlin took 14 s and 175 MB that way, the file itself included.

## What is in it

| To | Use |
|---|---|
| **Read** | `parse` for `.osm`, `parse_pbf` for `.osm.pbf`, `parse_json` for answers of Overpass and the OpenStreetMap API, `parse_opl`; `Reader` and `PbfReader` for one element at a time, from files you do not want in memory |
| **Write** | `write` for `.osm`, `write_pbf` for `.osm.pbf`, `write_json`, `write_opl`, `to_geojson` and `Area.geojson` |
| **Find** | `NameIndex` by name and address; `AreaIndex` for the areas a point is in; `places` with `PlaceIndex`; `select`, `value_of`, `index`; `address`, `building` |
| **Measure** | `areas` with holes and islands: `square_metres`, `contains`, `center`; `coordinates`, `length_metres`, `bounding_box` |
| **Drive** | `roads`: lanes, widths, speeds, turn arrows, bridges, sidewalks, cycleways, signals, signs, crossings, turn restrictions |
| **Route** | `network` for cars, bikes or people on foot; `route_between`, `routes`, `table`, `reachable`, `nearest`; `directions`; `match_track` for a recorded GPS track; `stats`, `largest_part`, `bearing`, `graphml` |
| **Visit** | `OpeningHours`: `state`, `next_change`, `with_place` for sunrise and sunset; `transit`: bus, tram and train lines with stops and shape |
| **Cut and tidy** | `filter`, `with_ids`, `cut`, `cut_polygon`, `cut_area`, `TagSieve` and `CutSieve` for files larger than memory, `parse_poly` and `write_poly` for outlines, `parents`, `missing_refs`, `sort`, `renumber`, `tag_counts`, `summary` |
| **Update** | `parse_changes`, `write_changes`, `apply`, `changes_between`, `merge`, `at_time` |

Every one of them has a comment in the source that says what it does and where its limits are.

## How fast

All of Monaco, 48,636 map elements, on a Ryzen 9 7900. Best of ten runs.

| Job | osm_xml | Python | |
|---|---|---|---|
| Read everything into memory | **23 ms**, 13 MB | osmium 378 ms, 51 MB | **16×** |
| Build the walking network | **29 ms**, 17 MB | OSMnx 1,124 ms, 1,216 MB | **38×** |
| | | pyrosm 1,344 ms, 257 MB | **45×** |
| Network and 200 routes | **47 ms**, 20 MB | OSMnx 1,688 ms, 1,216 MB | **35×** |
| Build all areas | **39 ms**, 15 MB | osmium 64 ms, 33 MB | **1.6×** |

**Is that fair?** `osmium` is C++ inside. It is slow when Python handles every element, and quick when C++ does the work, as for the areas. The tools also differ in what they call a walking network: 4,703 junctions here, 3,345 in OSMnx, 3,956 in pyrosm.

**Are the results right?** All 2,318 areas have the same size as in `osmium`, which makes 56 more because it also counts closed lines whose tags do not mean an area. 200 routes have the same length as `networkx` finds on the same network.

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
- **Opening hours** it does not understand, such as an open end (`17:00+`), give an error, never a guess.
- **Tested** with invented, random and damaged files, and with Monaco, Luxembourg and Berlin, which come back the same after writing and reading. Directions and matched tracks have not been compared with those of other tools, and systems other than Linux have not been tried yet.
- **The name:** `osm` is left free in case Blood gets an official package. This one is made by the community, and does more than XML.

## Versions

| osm_xml | Tested with Blood |
|---|---|
| 0.1 | 0.0.24, 0.0.25 |

Before its own 1.0, a new Blood may break older code. So a new Blood can need a new osm_xml, and osm_xml stays at `0.x` until then. Your project's Blood counts, not the one this repository uses. Every change is tested on all versions in the table, and every night on the newest Blood.

`0.1.1` only fixes. `0.2.0` adds something or may ask you to change your code. The [changelog](CHANGELOG.md) says what. Published versions never change, so if a new one does not suit your Blood, stay on the last one that does. Fixes go into the newest version only.

## Working on it

| Folder | |
|---|---|
| `src/` | the data model and `Document` |
| `src/format/` | `.osm`, `.osm.pbf`, `.osc`, JSON, OPL, `.poly`, GeoJSON |
| `src/map/` | areas, places, search, map tools, opening hours, public transport |
| `src/streets/` | roads, networks, routes, directions, matched tracks |
| `tests/` | named after the file they test; `readme_tests` runs the recipes above |
| `examples/`, `benchmark/` | programs of their own, not part of the package |

`blood check`, `blood lint` and `blood test` must pass. How to release: [docs/RELEASING.md](docs/RELEASING.md).

Found a mistake, or want to help? See [CONTRIBUTING.md](CONTRIBUTING.md). How the parts fit together: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Licence

The code is under the [MIT licence](LICENSE). OpenStreetMap data is © OpenStreetMap contributors, under the [ODbL](https://www.openstreetmap.org/copyright): if you use or share it, say so.
