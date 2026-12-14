# NetOps: Network Automation & Monitoring Lab

A simulated 3-site enterprise network with Python automation, configuration
drift detection, fault monitoring and a live web dashboard.

## Architecture

    pc-hq ---- [HQ router] =========== [DC router] ---- pc-dc
                     \                   /
                      \                 /
                       [Branch router]
                             |
                         pc-branch

    Browser dashboard -> FastAPI (api.py) -> Python checks -> docker exec / vtysh -> FRR routers

## What's in it

- **Network:** 3 FRRouting routers (HQ, Branch, DC) built with Containerlab on Docker,
  linked in a triangle, running OSPF area 0, with one LAN and PC per site.
- **backup.py:** saves a timestamped copy of every router's running config.
- **monitor.py:** checks devices are up, OSPF neighbours are healthy, every site can
  reach every other site, and no router has drifted from its golden config.
  Problems are written to alerts.log.
- **api.py:** FastAPI service exposing /devices, /connectivity, /drift and /alerts.
- **dashboard.html:** single-page live dashboard (auto-refreshes every 10s).
- **measure.py:** measures packet loss during a link failure.

## Results

- **Link failure:** cut the HQ-DC link 3 times while sending 20 pings/second.
  0 of 200 pings were lost in each run (no outage detectable at 50 ms resolution).
  Traffic rerouted via the Branch router.
- **Fault detection:** unplugging a link shows OSPF neighbours dropping to 1/2 on the
  dashboard and in alerts.log, even while site-to-site traffic keeps working.
- **Config drift:** an unauthorised change on HQ was detected and shown as a diff.

## Run it

1. Install Docker Desktop. Start the Containerlab shell:

        docker run --rm -it --privileged --network host \
          -v /var/run/docker.sock:/var/run/docker.sock \
          -v /var/run/netns:/var/run/netns \
          -v /var/lib/docker/containers:/var/lib/docker/containers \
          --pid=host -v $(pwd):$(pwd) -w $(pwd) ghcr.io/srl-labs/clab bash

2. Inside that shell: containerlab deploy -t netops.clab.yml
3. In a normal terminal: python3 backup.py, then copy the backups into golden/
4. python3 -m venv .venv && source .venv/bin/activate && pip install fastapi uvicorn
5. uvicorn api:app --port 8000 and open http://127.0.0.1:8000/

## Limitations and next steps

- Routers are managed via docker exec and vtysh, not SSH/Netmiko.
- No SNMP, VLANs or ACLs yet.
- Dashboard is plain HTML, not React.
