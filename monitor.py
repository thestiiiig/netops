# monitor.py
# PURPOSE: One-off health check of the whole network, printed to the screen.
# CHECKS:  1) Are the routers running?
#          2) Does each router have both OSPF neighbours (is routing healthy)?
#          3) Can every site's PC reach every other site's PC?
#          4) Has any router's config drifted from its golden copy?
# OUTPUT:  Any problem is printed as an ALERT and appended, with a timestamp,
#          to alerts.log (which the dashboard displays).
# RUN IT:  python3 monitor.py

import subprocess, difflib, pathlib, datetime

ROUTERS = ["hq", "branch", "dc"]
PCS = {"pc-hq": "192.168.1.10", "pc-branch": "192.168.2.10", "pc-dc": "192.168.3.10"}
alerts = []
online = []

def run(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout

def dx(name, *cmd):
    return run("docker", "exec", f"clab-netops-{name}", *cmd)

print("== Device status ==")
for r in ROUTERS:
    _, out = run("docker", "inspect", "-f", "{{.State.Running}}", f"clab-netops-{r}")
    up = out.strip() == "true"
    print(f"{r}: {'ONLINE' if up else 'OFFLINE'}")
    if up:
        online.append(r)
    else:
        alerts.append(f"{r} is OFFLINE")

print("\n== OSPF neighbours ==")
for r in online:
    _, out = dx(r, "vtysh", "-c", "show ip ospf neighbor")
    full = out.count("Full")
    print(f"{r}: {full}/2 neighbours Full")
    if full < 2:
        alerts.append(f"{r} has only {full}/2 OSPF neighbours")

print("\n== Site-to-site connectivity ==")
for src in PCS:
    for dst, ip in PCS.items():
        if src == dst:
            continue
        code, _ = dx(src, "ping", "-c", "1", "-W", "1", ip)
        ok = code == 0
        print(f"{src} -> {dst}: {'OK' if ok else 'FAIL'}")
        if not ok:
            alerts.append(f"{src} cannot reach {dst}")

print("\n== Config drift ==")
for r in online:
    golden = pathlib.Path("golden") / f"{r}.cfg"
    if not golden.exists():
        print(f"{r}: no golden config, skipped")
        continue
    _, current = dx(r, "vtysh", "-c", "show running-config")
    diff = list(difflib.unified_diff(
        golden.read_text().splitlines(), current.splitlines(),
        "golden", "current", lineterm=""))
    if diff:
        print(f"{r}: DRIFT DETECTED")
        print("\n".join(diff))
        alerts.append(f"Config drift on {r}")
    else:
        print(f"{r}: matches golden config")

print("\n== Summary ==")
if alerts:
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("alerts.log", "a") as f:
        for a in alerts:
            print(f"ALERT: {a}")
            f.write(f"{stamp} | {a}\n")
else:
    print("All checks passed.")
