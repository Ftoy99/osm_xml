"""Times osm_xml against Python tools on the same map file.

    blood build --release bench.main -o build/bench
    curl -LO https://download.geofabrik.de/europe/monaco-250101.osm.pbf
    uv run --no-project --python 3.12 --with osmium --with osmnx --with pyrosm \
        --with opening-hours-py --with leuvenmapmatching --with rtree --with rapidfuzz \
        python benchmark/compare.py build/bench monaco-250101.osm.pbf

That map has a date, so it is the same for everybody. Its SHA-256 is
27ef6e03d3792f43beb319a5bca7b4ac494e8a62c2ace4bf89c68e5a52b00bd9. Any other map works too, `.osm` as well. To measure a
change to osm_xml itself, `blood bench benchmark` is quicker and needs neither Python nor a map.

Every run is a process of its own. The tools take turns, and the fastest of RUNS counts. For osm_xml the time is that of the
whole process. For Python it starts after the imports, which favours Python. Where no Python package does
the job, it is written with osmium.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

RUNS = int(os.environ.get("RUNS", 10))


def osmium_read(path):
    import osmium

    def work():
        nodes, ways, relations = [], [], []
        for o in osmium.FileProcessor(path):
            tags = {t.k: t.v for t in o.tags}
            if o.is_node():
                nodes.append((o.id, o.lat, o.lon, tags))
            elif o.is_way():
                ways.append((o.id, [n.ref for n in o.nodes], tags))
            elif o.is_relation():
                relations.append((o.id, [(m.type, m.ref, m.role) for m in o.members], tags))
        return f"{len(nodes)} nodes, {len(ways)} ways, {len(relations)} relations"
    return work


def osmium_areas(path):
    import osmium

    def work():
        return f"{sum(1 for o in osmium.FileProcessor(path).with_areas() if o.is_area())} areas"
    return work


def osmium_write(path):
    import osmium

    def work():
        with osmium.SimpleWriter(OUT, overwrite=True) as out:
            for o in osmium.FileProcessor(path):
                out.add(o)
        return "written"
    return work


def osmium_filter(path):
    import osmium

    def work():
        with osmium.BackReferenceWriter(OUT, ref_src=path, overwrite=True) as out:
            for o in osmium.FileProcessor(path).with_filter(osmium.filter.KeyFilter("building")):
                out.add(o)
        return "written"
    return work


def osmium_cut(path):
    import osmium

    def work():
        nodes = [(o.lat, o.lon) for o in osmium.FileProcessor(path, osmium.osm.NODE)]
        lats, lons = sorted(p[0] for p in nodes), sorted(p[1] for p in nodes)
        low, high = len(nodes) // 4, len(nodes) * 3 // 4
        south, north, west, east = lats[low], lats[high], lons[low], lons[high]
        inside = set()
        with osmium.BackReferenceWriter(OUT, ref_src=path, overwrite=True) as out:
            for o in osmium.FileProcessor(path, osmium.osm.NODE | osmium.osm.WAY):
                if o.is_node():
                    if south <= o.lat <= north and west <= o.lon <= east:
                        inside.add(o.id)
                        out.add(o)
                elif any(n.ref in inside for n in o.nodes):
                    out.add(o)
        return f"{len(inside)} nodes inside"
    return work


def osmium_geojson(path):
    import osmium

    def work():
        shape = osmium.geom.GeoJSONFactory()
        out = []
        for o in osmium.FileProcessor(path).with_areas():
            if o.is_area():
                out.append({"type": "Feature", "geometry": json.loads(shape.create_multipolygon(o)), "properties": dict(o.tags)})
        text = json.dumps({"type": "FeatureCollection", "features": out})
        with open(OUT, "w") as file:
            file.write(text)
        return f"{len(text)} bytes"
    return work


def osmium_json(path):
    import osmium

    def work():
        elements = []
        for o in osmium.FileProcessor(path):
            e = {"type": o.type_str(), "id": o.id, "tags": dict(o.tags)}
            if o.is_node():
                e.update(type="node", lat=o.lat, lon=o.lon)
            elif o.is_way():
                e.update(type="way", nodes=[n.ref for n in o.nodes])
            else:
                e.update(type="relation", members=[{"type": m.type, "ref": m.ref, "role": m.role} for m in o.members])
            elements.append(e)
        back = json.loads(json.dumps({"version": 0.6, "elements": elements}))
        return f"{sum(e['type'] == 'node' for e in back['elements'])} nodes"
    return work


def osmium_transit(path):
    """The lines with the names of their stops and the shapes of their ways."""
    import osmium
    kinds = {"bus", "trolleybus", "tram", "train", "subway", "light_rail", "monorail", "ferry"}

    def work():
        names, shapes, lines = {}, {}, []
        for o in osmium.FileProcessor(path).with_locations():
            if o.is_node():
                if "name" in o.tags:
                    names[o.id] = o.tags["name"]
            elif o.is_way():
                shapes[o.id] = [(n.lat, n.lon) for n in o.nodes if n.location.valid()]
            elif o.tags.get("type") == "route" and o.tags.get("route") in kinds:
                stops = [names.get(m.ref, "") for m in o.members if m.type == "n"]
                shape = [p for m in o.members if m.type == "w" and not m.role.startswith("platform") for p in shapes.get(m.ref, [])]
                lines.append((o.tags.get("ref"), stops, shape))
        return f"{len(lines)} routes"
    return work


def rapidfuzz_search(path):
    """Names and addresses, compared as text only."""
    import osmium
    from rapidfuzz import fuzz, process, utils

    def work():
        names = set()
        for o in osmium.FileProcessor(path):
            if "name" in o.tags:
                names.add(o.tags["name"])
            if "addr:street" in o.tags:
                names.add(o.tags["addr:street"] + " " + o.tags.get("addr:housenumber", ""))
        names = [utils.default_process(n) for n in names]
        found = 0
        for _ in range(250):
            for text in ["casino", "avenue de la costa 5", "bulevard albert", "plage"]:
                found += len(process.extract(text, names, scorer=fuzz.WRatio, limit=10, score_cutoff=80))
        return f"{found} places"
    return work


def osmnx_roads(path):
    """Streets for cars with their speeds; lanes stay as tagged, signs are not read."""
    import osmnx
    osmnx.settings.log_console = False

    def work():
        graph = osmnx.graph.graph_from_pbf(path, network_type="drive", retain_all=True)
        return f"{osmnx.routing.add_edge_speeds(graph).number_of_edges()} edges"
    return work


def opening_hours(path):
    import datetime
    import opening_hours as oh
    import osmium

    def work():
        when = datetime.datetime(2025, 1, 8, 10)
        is_open = changes = 0
        for o in osmium.FileProcessor(path, osmium.osm.NODE).with_filter(osmium.filter.KeyFilter("opening_hours")):
            try:
                hours = oh.OpeningHours(o.tags["opening_hours"])
            except oh.ParserError:
                continue
            is_open += hours.is_open(when)
            changes += hours.next_change(when) is not None
        return f"{is_open} open, {changes} change"
    return work


def osmnx_graph(path):
    import osmnx
    osmnx.settings.log_console = False
    if path.endswith(".pbf"):
        return lambda: osmnx.graph.graph_from_pbf(path, network_type="walk", retain_all=True)
    return lambda: osmnx.graph.graph_from_xml(path, retain_all=True)


def osmnx_network(path):
    build = osmnx_graph(path)
    return lambda: f"{len(build())} junctions"


def osmnx_routes(path):
    import osmnx
    build = osmnx_graph(path)

    def work():
        graph = osmnx.truncate.largest_component(build(), strongly=True)
        ids = sorted(graph)
        n = len(ids)
        ends = [(ids[i * 7919 % n], ids[(i * 104729 + 13) % n]) for i in range(200)]
        found = osmnx.routing.shortest_path(graph, [a for a, _ in ends], [b for _, b in ends], weight="length", cpus=1)
        return f"{sum(r is not None for r in found)} routes"
    return work


def osmnx_table(path):
    import networkx
    import osmnx
    build = osmnx_graph(path)

    def work():
        graph = osmnx.truncate.largest_component(build(), strongly=True)
        ids = sorted(graph)
        ends = [ids[i * 7919 % len(ids)] for i in range(50)]
        total = 0
        for a in ends:
            far = networkx.single_source_dijkstra_path_length(graph, a, weight="length")
            total += sum(far[b] for b in ends)
        return f"{total} m"
    return work


def leuven_match(path):
    from leuvenmapmatching.map.inmem import InMemMap
    from leuvenmapmatching.matcher.distance import DistanceMatcher
    build = osmnx_graph(path)
    track = [tuple(map(float, line.split())) for line in open(TRACK) if line.strip()]

    def work():
        graph = build()
        streets = InMemMap("map", use_latlon=True, use_rtree=True, index_edges=True)
        for n, d in graph.nodes(data=True):
            streets.add_node(n, (d["y"], d["x"]))
        for a, b in graph.edges():
            streets.add_edge(a, b)
        _, last = DistanceMatcher(streets, max_dist=50, obs_noise=10, non_emitting_states=True).match(track)
        return f"{last + 1} of {len(track)} points"
    return work


def pyrosm_network(path):
    import pyrosm

    def work():
        osm = pyrosm.OSM(path)
        nodes, edges = osm.get_network("walking", nodes=True)
        return f"{len(osm.to_graph(nodes, edges, graph_type='networkx', retain_all=True))} junctions"
    return work


JOBS = {
    "read": {"osmium": osmium_read},
    "read_osm": {"osmium": osmium_read},
    "write": {"osmium": osmium_write},
    "filter": {"osmium": osmium_filter},
    "cut": {"osmium": osmium_cut},
    "areas": {"osmium": osmium_areas},
    "network": {"osmnx": osmnx_network, "pyrosm": pyrosm_network},
    "routes": {"osmnx": osmnx_routes},
    "table": {"osmnx": osmnx_table},
    "match": {"leuven": leuven_match},
    "hours": {"opening-hours-py": opening_hours},
    "roads": {"osmnx": osmnx_roads},
    "search": {"rapidfuzz": rapidfuzz_search},
    "transit": {"osmium": osmium_transit},
    "json": {"osmium": osmium_json},
    "geojson": {"osmium": osmium_geojson},
}
# Where the jobs write, and the walk that both sides match.
OUT, TRACK = os.environ.get("BENCH_OUT", ""), os.environ.get("BENCH_TRACK", "")


def child(job, tool, path):
    import resource
    work = JOBS[job][tool](path)
    start = time.perf_counter()
    result = work()
    seconds = time.perf_counter() - start
    print("RESULT" + json.dumps([seconds, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, result]))


def ours(binary, job, path):
    start = time.perf_counter()
    done = subprocess.Popen([binary, job, path, OUT], stdout=subprocess.PIPE, text=True)
    told = done.stdout.read()
    _, status, used = os.wait4(done.pid, 0)
    seconds = time.perf_counter() - start
    if status:
        sys.exit(f"{binary} {job} {path} failed")
    return [seconds, used.ru_maxrss / 1024, told.strip()]


def python(job, tool, path):
    done = subprocess.run([sys.executable, "-W", "ignore", __file__, "--child", job, tool, path], capture_output=True, text=True)
    line = re.search(r"RESULT(.*)", done.stdout)
    return json.loads(line[1]) if line else done.stderr.strip().splitlines()[-1]


def report(name, runs, base):
    if isinstance(runs[0], str):
        print(f"  {name:16} failed: {runs[0]}")
        return base
    seconds = min(r[0] for r in runs)
    print(f"  {name:16} {seconds * 1000:7.0f} ms  {max(r[1] for r in runs):5.0f} MB  {seconds / (base or seconds):5.1f}x  {runs[0][2]}")
    return base or seconds


def main():
    if sys.argv[1:2] == ["--child"]:
        return child(*sys.argv[2:])
    global OUT, TRACK
    binary, *files = sys.argv[1:]
    with tempfile.TemporaryDirectory() as folder:
        OUT, TRACK = os.path.join(folder, "out.osm.pbf"), os.path.join(folder, "track")
        os.environ.update(BENCH_OUT=OUT, BENCH_TRACK=TRACK)
        for given in files:
            with open(TRACK, "w") as out:
                subprocess.run([binary, "track", given], stdout=out, check=True)
            for job, tools in JOBS.items():
                path = given
                if job == "read_osm":  # The same map as text.
                    path = os.path.join(folder, "map.osm")
                    subprocess.run([binary, "to_osm", given, path], stdout=subprocess.DEVNULL, check=True)
                print(f"{job} {path.split('/')[-1]}", flush=True)
                names = [t for t in tools if t != "pyrosm" or path.endswith(".pbf")]
                runs = {name: [] for name in ["osm_xml", *names]}
                for _ in range(RUNS):
                    runs["osm_xml"].append(ours(binary, job, path))
                    for name in names:
                        runs[name].append(python(job, name, path))
                base = None
                for name in runs:
                    base = report(name, runs[name], base)


if __name__ == "__main__":
    main()
