"""Times osm_xml against Python tools on the same map file.

    blood build --release bench.main -o build/bench
    uv run --no-project --python 3.12 --with osmium --with osmnx --with pyrosm \
        python benchmark/compare.py build/bench MAP.osm.pbf [MAP.osm]

Every run is a process of its own. The tools take turns and the fastest of RUNS counts, so that
other work on the machine disturbs the result least. For osm_xml the time is that of the
whole process. For Python it starts after the imports, which favours Python.
"""
import json
import re
import subprocess
import sys
import time

RUNS = 10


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


def pyrosm_network(path):
    import pyrosm

    def work():
        osm = pyrosm.OSM(path)
        nodes, edges = osm.get_network("walking", nodes=True)
        return f"{len(osm.to_graph(nodes, edges, graph_type='networkx', retain_all=True))} junctions"
    return work


JOBS = {
    "read": {"osmium": osmium_read},
    "areas": {"osmium": osmium_areas},
    "network": {"osmnx": osmnx_network, "pyrosm": pyrosm_network},
    "routes": {"osmnx": osmnx_routes},
}


def child(job, tool, path):
    import resource
    work = JOBS[job][tool](path)
    start = time.perf_counter()
    result = work()
    seconds = time.perf_counter() - start
    print("RESULT" + json.dumps([seconds, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, result]))


def ours(binary, job, path):
    start = time.perf_counter()
    done = subprocess.run(["/usr/bin/time", "-f", "%M", binary, job, path], capture_output=True, text=True, check=True)
    return [time.perf_counter() - start, int(done.stderr.split()[-1]) / 1024, done.stdout.strip()]


def python(job, tool, path):
    done = subprocess.run([sys.executable, "-W", "ignore", __file__, "--child", job, tool, path], capture_output=True, text=True)
    line = re.search(r"RESULT(.*)", done.stdout)
    return json.loads(line[1]) if line else done.stderr.strip().splitlines()[-1]


def report(name, runs, base):
    if isinstance(runs[0], str):
        print(f"  {name:8} failed: {runs[0]}")
        return base
    seconds = min(r[0] for r in runs)
    print(f"  {name:8} {seconds * 1000:7.0f} ms  {max(r[1] for r in runs):5.0f} MB  {seconds / (base or seconds):5.1f}x  {runs[0][2]}")
    return base or seconds


def main():
    if sys.argv[1:2] == ["--child"]:
        return child(*sys.argv[2:])
    binary, *files = sys.argv[1:]
    for path in files:
        for job, tools in JOBS.items():
            print(f"{job} {path.split('/')[-1]}")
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
