# Roadmap

In order of use to most people. No dates.

**Done:** read and write `.osm`, look up and pick elements, shape and length of ways, roads for cars.

## Next

- **Try real extracts**, small town to large city: speed, memory, and what `read_roads` does not understand there.
- **Tests on GitHub** at every push.

## Later

- **`.osm.pbf`**, the compact format most large extracts come in, with the same element types.
- **Areas:** closed ways and multipolygon relations with holes; size, centre, contains a point.
- **Places:** shops, stops, addresses; the nearest ones and all within a distance.
- **Networks** for cars, bikes and people on foot, with oneway rules and turn restrictions.
- **Routes:** shortest by length or time, and everything reachable within a limit.
- **Change files** (`.osc`): read, write, apply, compare two documents. History files.
- **Merge** documents, **cut** one to a box.
- **GeoJSON** output.

## Not planned here

- Downloading maps: it needs network access, which this package does without. That would be a package of its own.
- Drawing maps.
