# backup.py
# PURPOSE: Saves a copy of every router's settings (its "running config"),
#          like a safety net you take before making changes.
# HOW IT WORKS: For each router (hq, branch, dc) it asks the router to print
#          its configuration using "docker exec ... vtysh", then saves the text
#          to backups/<router>_<timestamp>.cfg.
# RUN IT:  python3 backup.py
# NOTE:    The golden/ folder holds known-good copies of these backups.
#          monitor.py and api.py compare live configs against them.

import subprocess, datetime, pathlib

DEVICES = ["hq", "branch", "dc"]

out_dir = pathlib.Path("backups")
out_dir.mkdir(exist_ok=True)
stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")

for name in DEVICES:
    result = subprocess.run(
        ["docker", "exec", f"clab-netops-{name}", "vtysh", "-c", "show running-config"],
        capture_output=True, text=True,
    )
    path = out_dir / f"{name}_{stamp}.cfg"
    path.write_text(result.stdout)
    print(f"Saved {name} -> {path} ({len(result.stdout.splitlines())} lines)")
