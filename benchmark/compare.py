"""Times osm_xml against Python tools on the same map file.

    blood build --release bench.main -o build/bench
    curl -LO https://download.geofabrik.de/europe/monaco-250101.osm.pbf
    uv run --no-project --python 3.12 --with osmium --with osmnx --with pyrosm \
        --with opening-hours-py --with leuvenmapmatching --with rtree \
        python benchmark/compare.py build/bench monaco-250101.osm.pbf

That map has a date, so it is the same for everybody. Its SHA-256 is
27ef6e03d3792f43beb319a5bca7b4ac494e8a62c2ace4bf89c68e5a52b00bd9. Any other map works too, `.osm` as well. To measure a
change to osm_xml itself, `blood bench benchmark` is quicker and needs neither Python nor a map.

Every run is a process of its own. The tools take turns, and the fastest of RUNS counts. For osm_xml the time is that of the
whole process. For Python it starts after the imports, which favours Python. A job without a Python tool has only our own time.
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
    "write": {"osmium": osmium_write},
    "filter": {"osmium": osmium_filter},
    "areas": {"osmium": osmium_areas},
    "network": {"osmnx": osmnx_network, "pyrosm": pyrosm_network},
    "routes": {"osmnx": osmnx_routes},
    "table": {"osmnx": osmnx_table},
    "match": {"leuven": leuven_match},
    "hours": {"opening-hours-py": opening_hours},
    "roads": {},
    "search": {},
    "transit": {},
    "json": {},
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
        for path in files:
            with open(TRACK, "w") as out:
                subprocess.run([binary, "track", path], stdout=out, check=True)
            for job, tools in JOBS.items():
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
