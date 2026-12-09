"""Generate a fictional firewall log (documentation IP ranges, made-up hosts) to measure tokens per byte.

Fixed seed: the same N always gives the same file.
Usage: python3 gen_log.py [lines] > fw.log
"""
import random
import sys

random.seed(42)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
acts = ["BLOCK", "ALLOW", "AUDIT"]
protos = ["TCP", "UDP"]
hosts = ["fw-edge-01", "fw-edge-02", "fw-dc-01"]

for i in range(n):
    src = f"{random.choice(['203.0.113', '198.51.100', '192.0.2'])}.{random.randint(1, 254)}"
    dst = f"10.20.{random.randint(0, 9)}.{random.randint(1, 254)}"
    p = random.choice(protos)
    print(
        f"<134>Dec  8 14:{random.randint(0, 59):02d}:{random.randint(0, 59):02d} {random.choice(hosts)} "
        f"kernel: [UFW {random.choice(acts)}] IN=eth0 OUT= MAC=02:42:ac:11:00:{random.randint(0, 99):02d} "
        f"SRC={src} DST={dst} LEN={random.randint(40, 1500)} TOS=0x00 PROTO={p} "
        f"SPT={random.randint(1024, 65535)} DPT={random.choice([22, 53, 80, 443, 3389, 8080])}"
        + (f" WINDOW={random.randint(1024, 65535)} SYN" if p == "TCP" else "")
    )
