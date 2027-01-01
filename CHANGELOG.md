# Changelog

What changed for people who use the package, newest first. How versions work: [README](README.md#versions).

## 0.2.2, 2027-01-01

For Blood 0.0.24 to 0.0.30. Code written for 0.2.1 works as it is.

- The name search no longer uses `std.crypto`, which nobody has audited. The answers are the same. Building a `NameIndex` takes about 9 % longer.
- Tested on Blood 0.0.27, 0.0.28, 0.0.29 and 0.0.30 too. 0.2.1 also works there.

## 0.2.1, 2026-12-29

For Blood 0.0.24, 0.0.25 and 0.0.26. Code written for 0.2.0 works as it is.

- **Fixed:** the package works on Blood 0.0.26, and still on 0.0.24 and 0.0.25. 0.2.0 does not compile on 0.0.26.

## 0.2.0, 2026-12-27

For Blood 0.0.24 and 0.0.25. Apart from the names below, everything from 0.1.0 is still there.

- **Changes your code:** speeds are in km/h everywhere, and the names say so. `RoadClass.speed` is now `RoadClass.kmh`. `Road.speed_forward` and `Road.speed_backward`, which were in m/s, are now `Road.kmh_forward` and `Road.kmh_backward`: drop your `* 3.6`.
- **Changes your code:** distances, times and widths have their unit in the name. The numbers are the same.
  - `length` of `NetworkEdge`, `NetworkStats`, `Route` and `Reach`, and `Snap.distance`, are now `metres`; `NetworkStats.street_length` is `street_metres`.
  - `time` of `NetworkEdge`, `Route` and `Reach` is now `seconds`.
  - `width` of `RoadClass` and `Road` is now `width_metres`.
- **Changes the answers:** a route turns back only at a dead end, or where a restriction says so. Before, it could turn round at any junction and so get past a forbidden turn. A coordinate on a junction can be reached and left by any of its streets.
- **Changes the answers:** `next_change` of opening hours looks 3000 days ahead, not 400. `Jan-` and a comma after days alone (`Mo,10:00-12:00`) are refused.
- **Search:** `NameIndex` finds places, streets and addresses by name, without a server. It knows common short forms, forgives a typing mistake and says the town of each result. `AreaIndex` tells which areas a point is in, the smallest first.
- **Routes:** `Network.directions` turns a route into steps: turns, forks, merges, roundabout exits, names, metres and seconds. `Network.match_track` finds the streets a recorded GPS track went along.
- **Files:** read and write OSM JSON (`parse_json`, `write_json`), OPL (`parse_opl`, `write_opl`) and `.poly` outlines (`parse_poly`, `write_poly`, and `Document.cut_poly` to cut with one).
- **Large maps:** `TagSieve` and `CutSieve` filter and cut while reading, for files larger than memory.
- **Opening hours:** open ends (`17:00+`, answered with `Unknown`), weekdays of the month (`Su[1]`), rules after `||`, lists of days, years, week numbers, Easter, and sunrise, sunset, dawn and dusk (with `OpeningHours.with_place`). Values with these gave an error before.
- **Faster:** reading and writing `.osm.pbf`, areas and routes take about half the time.
- **Fixed:** a building with two corners at the same spot stopped the program in `Document.areas`. If you use 0.1.0 for areas, update.

## 0.1.0, 2026-12-27

The first version, for Blood 0.0.24 and 0.0.25.

- **Files:** read and write `.osm` and `.osm.pbf`; read, write, apply and make change files (`.osc`); GeoJSON output.
- **Map:** places near a point, addresses, buildings, areas with holes, opening hours, public transport.
- **Streets:** roads for cars with lanes, speeds, signs and turn restrictions; networks for cars, bikes and people on foot; routes, distance tables, GraphML.
- **Tools:** filter, cut to a box or shape, merge, check references, sort, renumber, count tags.
