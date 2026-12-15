# api.py
# PURPOSE: A small web service (FastAPI) that serves live network data, so the
#          dashboard (or any other tool) can ask for it over HTTP.
# ADDRESSES: /devices (router up/down + OSPF neighbours), /connectivity (site-to-
#          site pings), /drift (config differences vs golden/), /alerts (history
#          from alerts.log), and / (the dashboard page, dashboard.html).
# HOW IT WORKS: Each address runs the same kind of "docker exec" checks as
#          monitor.py, then returns the results as JSON data.
# RUN IT:  uvicorn api:app --reload --port 8000
#          then open http://127.0.0.1:8000/

import subprocess, difflib, pathlib
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="NetOps API")
app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

ROUTERS = {"hq": "10.255.0.1", "branch": "10.255.0.2", "dc": "10.255.0.3"}
PCS = {"pc-hq": "192.168.1.10", "pc-branch": "192.168.2.10", "pc-dc": "192.168.3.10"}

def run(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout

def dx(name, *cmd):
    return run("docker", "exec", f"clab-netops-{name}", *cmd)

@app.get("/devices")
def devices():
    result = []
    for name, rid in ROUTERS.items():
        _, out = run("docker", "inspect", "-f", "{{.State.Running}}", f"clab-netops-{name}")
        up = out.strip() == "true"
        full = 0
        if up:
            _, o = dx(name, "vtysh", "-c", "show ip ospf neighbor")
            full = o.count("Full")
        result.append({"name": name, "router_id": rid, "online": up,
                       "ospf_neighbours_full": full})
    return result

@app.get("/connectivity")
def connectivity():
    result = []
    for src in PCS:
        for dst, ip in PCS.items():
            if src != dst:
                code, _ = dx(src, "ping", "-c", "1", "-W", "1", ip)
                result.append({"from": src, "to": dst, "ok": code == 0})
    return result

@app.get("/drift")
def drift():
    result = []
    for name in ROUTERS:
        golden = pathlib.Path("golden") / f"{name}.cfg"
        _, current = dx(name, "vtysh", "-c", "show running-config")
        diff = list(difflib.unified_diff(golden.read_text().splitlines(),
                    current.splitlines(), "golden", "current", lineterm=""))
        result.append({"name": name, "drifted": bool(diff), "diff": diff})
    return result

@app.get("/alerts")
def alerts():
    p = pathlib.Path("alerts.log")
    lines = p.read_text().splitlines() if p.exists() else []
    return list(reversed(lines[-50:]))

from fastapi.responses import FileResponse

@app.get("/")
def home():
    return FileResponse("dashboard.html")
