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
