# osm_xml

[![test](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml/badge.svg)](https://github.com/Ftoy99/osm_xml/actions/workflows/test.yml)

Reads OpenStreetMap files (`.osm` and `.osm.pbf`) and writes `.osm` in [Blood](https://blood-lang.org), and tells you what the tags mean for driving: lanes, speeds, turn arrows, signals, signs, crossings and turn restrictions.

It needs no access to files or the network (`caps: []`): you hand it the bytes. It depends only on Blood's own `xml` and `proto`.

## Install

```sh
blood pkg add https://github.com/Ftoy99/osm_xml --branch master
```

Needs Blood 0.0.25.

## Use

```blood
let doc = osm_xml.parse(text, osm_xml.Options {})?

// Everything with a tag.
for cafe in doc.select("amenity", .Some("cafe")).nodes {
    let name = osm_xml.value_of(cafe.tags, "name") ?? "no name"
}

// The shape and length of a way.
let index = doc.index()
if doc.coordinates(index, doc.ways[0]) is .Some(line) {
    let metres = osm_xml.length_metres(line)
}

// Roads for cars.
let found = osm_xml.read_roads(text, osm_xml.RoadOptions {})?
let road = found.roads[0]          // road.forward, road.backward: lanes; road.speed_forward: m/s

// Back to a file.
let out = osm_xml.write(doc)?
```

| Call | Gives |
|---|---|
| `parse` | the whole file: nodes, ways, relations, tags, bounds |
| `Reader` | one element at a time, from chunks of any size, for files you do not want in memory |
| `parse_pbf`, `PbfReader` | the same two for `.osm.pbf`, with raw or zlib blocks |
| `Document.index`, `select`, `value_of` | elements by id, elements by tag, the value of a tag |
| `Document.coordinates`, `bounding_box`, `length_metres`, `Way.is_closed` | geometry |
| `read_roads`, `Document.roads` | roads with lanes, widths, speeds, turn arrows, bridges, sidewalks and cycleways; signals, signs, crossings, turning circles; turn restrictions; building outlines; and a count of what was not understood |
| `Document.network`, `Network.route`, `route_between`, `reachable`, `nearest`, `largest_part`, `stats` | street networks for cars, bikes or people on foot, routes by length or time with turn restrictions, what lies within a limit, the nearest street |
| `write` | the text of a `.osm` file |

A complete program is in [`examples/`](examples/main.blood): `blood run town.main -- examples/town.osm`.

## Good to know

- Files are not trusted. Bad input gives an `Error` with a kind, the element's id and the place in the file. Size, nesting and counts are limited; `Options` holds the limits, 256 MiB for one file by default.
- A tag that cannot be read never stops `read_roads`. It is counted in `skipped`, and the road gets the default of its class. Those defaults are common European values, not measured ones; pass your own in `RoadOptions.classes`.
- Lengths are on a sphere, within 0.6 % of the true distance.
- What `write` gives reads back as the same document (but for the coordinates of deleted nodes) if it stays within the reader's limits, which `write` does not check: escaping makes values longer, and a document you built can have more than 1000 tags on one element. Raise `Options` to read such a file.
- An `&` in a value that is read and starts no XML entity or character reference is an error. A literal tab or line break in a value is read as a space, as XML says.
- Speeds such as `DE:rural` are read for the countries and road kinds the OpenStreetMap wiki gives a number for. Others are counted as unreadable.
- User names in a file are not read.
- Tested only with small invented files and damaged versions of them. No large real extract has been tried yet.
- Not here yet: writing `.osm.pbf`, areas from relations, GeoJSON. See [ROADMAP.md](ROADMAP.md).

OpenStreetMap data is © OpenStreetMap contributors, under the [ODbL](https://www.openstreetmap.org/copyright). If you use or share it, say so.

MIT licence.
