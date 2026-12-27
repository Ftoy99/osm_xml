# How it fits together

Everything starts with bytes, becomes a `Document`, and goes on from there:

```text
.osm      -> parse                -+             +-> areas   -> places, GeoJSON
.osm.pbf  -> parse_pbf            -+-> Document -+-> roads      (lanes, speeds, signs)
.osc      -> parse_changes, apply -+             +-> network -> routes, tables, GraphML
                                                 +-> transit
                                                 +-> filter, cut, merge -> write, write_pbf
```

| Folder | Holds | May use |
|---|---|---|
| `src/types.blood`, `src/document.blood` | the data model, lookup by id, geometry of ways | nothing else |
| `src/format/` | one file per direction of a format | the data model |
| `src/map/` | areas, places, search, tools, opening hours, transport | the data model |
| `src/streets/` | roads, networks, routes, directions, matched tracks | the data model |

The last column is the aim. Blood does not check it, as all files share the namespace `osm_xml`. GeoJSON, for one, needs areas.

## Things to know

- **Two ways to read.** `parse` and `parse_pbf` give the whole map. `Reader` and `PbfReader` give one element at a time. The first are built on the second, so a fix in a reader helps both.
- **`Document` is plain data.** You may change it. An `Index`, `Areas` or `Network` made from it does not follow: make it again.
- **`Index` gives positions, not elements,** so that nothing is copied.
- **`roads` and `network` answer different questions.** `roads` says what a road for cars looks like: lanes, widths, signs. `network` says how to get from one place to another, by car, bike or on foot. `network` reads `oneway` and `maxspeed` with the code of `roads`, so both agree.
- **Errors.** A file that cannot be read gives an `Error` with the element and the place in the file. An opening hours text is one tag, without a file or an element, so `OpeningHours.parse` has a small error of its own, `HoursError`. A single odd tag is no error: `roads` counts it in `skipped`.
- **Names.** Since all files share one namespace, give new private names a prefix of their file, such as `pbf_` or `net_`. Tests share it too.
