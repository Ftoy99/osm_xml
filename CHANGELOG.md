# Changelog

What changed for people who use the package, newest first. How versions work: [README](README.md#versions).

## 0.2.0, not released yet

- **Changes your code:** speeds are in km/h everywhere, and the names say so. `RoadClass.speed` is now `RoadClass.kmh`. `Road.speed_forward` and `Road.speed_backward`, which were in m/s, are now `Road.kmh_forward` and `Road.kmh_backward`: drop your `* 3.6`.
- **Changes your code:** distances, times and widths have their unit in the name. The numbers are the same.
  - `length` of `NetworkEdge`, `NetworkStats`, `Route` and `Reach`, and `Snap.distance`, are now `metres`; `NetworkStats.street_length` is `street_metres`.
  - `time` of `NetworkEdge`, `Route` and `Reach` is now `seconds`.
  - `width` of `RoadClass` and `Road` is now `width_metres`.

## 0.1.0, 2026-12-27

The first version, for Blood 0.0.24 and 0.0.25.

- **Files:** read and write `.osm` and `.osm.pbf`; read, write, apply and make change files (`.osc`); GeoJSON output.
- **Map:** places near a point, addresses, buildings, areas with holes, opening hours, public transport.
- **Streets:** roads for cars with lanes, speeds, signs and turn restrictions; networks for cars, bikes and people on foot; routes, distance tables, GraphML.
- **Tools:** filter, cut to a box or shape, merge, check references, sort, renumber, count tags.
