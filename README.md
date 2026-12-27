# osm_xml

[![test](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml/badge.svg)](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml)

Work with [OpenStreetMap](https://www.openstreetmap.org) data in [Blood](https://blood-lang.org): read map files, find places, measure areas, plan routes, and get the roads with their lanes, speeds and signs.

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
| **Write** | `write` gives `.osm`, `to_geojson` and `Area.geojson` give GeoJSON |
| **Find** | `Document.index` by id, `select` by tag, `places` with `PlaceIndex` for what is near a point or in a box, `address` and `building` for the usual tags |
| **Measure** | `coordinates`, `length_metres`, `bounding_box`, and `areas` with holes and islands: `square_metres`, `contains`, `center` |
| **Roads for cars** | `Document.roads` or `read_roads`: lanes, widths, speeds, turn arrows, bridges, sidewalks and cycleways; signals, signs and crossings; turn restrictions; building outlines; and a count of what was not understood |
| **Routes** | `Document.network` for cars, bikes or people on foot; `route` and `route_between` by length or time, with turn restrictions; `reachable`, `nearest`, `largest_part`, `stats` |
| **Change** | `parse_changes` and `write_changes` for `.osc`, `apply`, `changes_between` two documents, `merge`, `cut` to a box, `at_time` for history files |

Every public name has a comment that says what it does and where its limits are.

## Good to know

- **Files are not trusted.** Bad input gives an `Error` with a kind, the element's id and the place in the file. `Options` holds the limits on size, nesting and counts: 256 MiB for one file by default, and a `.pbf` file may unpack to four times that.
- **Tags are full of typos.** One that cannot be read never stops `roads`: it is counted in `skipped`, and the road gets the default of its class. The defaults are common European values, not measured ones; pass your own in `RoadOptions.classes`. Speeds such as `DE:rural` are read for the countries the OpenStreetMap wiki gives a number for.
- **Written files read back as the same document**, but for the coordinates of deleted nodes, if they stay within the reader's limits, which `write` does not check.
- **Lengths** are on a sphere, within 0.6 % of the true distance.
- **The 180th meridian:** `cut` and GeoJSON do not split a shape there. An area around a pole is reported, not computed.
- **User names** in a file are not read.
- **How far it is tested:** with invented, random and damaged files, and with Monaco as `.osm` and `.osm.pbf`: nothing was lost by reading and writing, and the areas agree with those Python's Shapely computes. No country or large city has been tried yet.
- **Not here:** writing `.osm.pbf`, downloading maps, drawing them. See [ROADMAP.md](ROADMAP.md).

Found a mistake? Open an issue, best with a few lines of `.osm` that show it.

## Licence

The code is under the [MIT licence](LICENSE). OpenStreetMap data is © OpenStreetMap contributors, under the [ODbL](https://www.openstreetmap.org/copyright): if you use or share it, say so.
