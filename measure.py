import subprocess, time, re

CNT, GAP = 200, 0.05   # 200 pings, one every 0.05s = about 10 seconds

def dx(name, *cmd):
    return subprocess.run(["docker", "exec", f"clab-netops-{name}", *cmd],
                          capture_output=True, text=True)

outages = []
for run in range(1, 4):
    p = subprocess.Popen(
        ["docker", "exec", "clab-netops-pc-hq", "ping", "-c", str(CNT),
         "-i", str(GAP), "192.168.3.10"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    time.sleep(3)                                # let pings flow normally first
    dx("hq", "ip", "link", "set", "eth2", "down")  # cut the HQ-DC link mid-stream
    out, _ = p.communicate()                     # wait for all pings to finish
    dx("hq", "ip", "link", "set", "eth2", "up")  # restore the link
    m = re.search(r"(\d+) packets transmitted, (\d+) (?:packets )?received", out)
    if not m:
        print("Could not read ping output:\n", out)
        break
    sent, got = int(m.group(1)), int(m.group(2))
    outage = (sent - got) * GAP
    outages.append(outage)
    print(f"Run {run}: {sent - got} of {sent} pings lost, outage about {outage:.2f}s")
    print("  waiting 45s for OSPF to settle...")
    time.sleep(45)

if outages:
    print(f"\nAverage outage during failover: {sum(outages)/len(outages):.2f}s")
