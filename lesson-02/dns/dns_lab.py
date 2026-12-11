"""Tiny authoritative DNS server for the lab zone loopback.lab (A and TXT only), standard library only.
Listens on 127.0.0.1:5300/udp and logs every query. Usage: python3 -I dns_lab.py [zone.json] [port]"""
import json, socket, struct, sys, time
from pathlib import Path
zone_file = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("zone.json")
port = int(sys.argv[2]) if len(sys.argv) > 2 else 5300
TYPES = {1: "A", 16: "TXT"}

def parse_name(msg, i):
    labels = []
    while msg[i]:
        n = msg[i]; labels.append(msg[i + 1:i + 1 + n].decode()); i += n + 1
    return ".".join(labels).lower(), i + 1

def answer(msg):
    zone = json.loads(zone_file.read_text())
    qid, flags = struct.unpack(">HH", msg[:4])
    name, end = parse_name(msg, 12)
    qtype, qclass = struct.unpack(">HH", msg[end:end + 4])
    question = msg[12:end + 4]
    rec = zone.get(name, {}).get(TYPES.get(qtype, ""))
    rcode = 0 if name in zone else 3
    rd = flags & 0x0100
    body = b""
    if rec is not None:
        if qtype == 1:
            rdata = socket.inet_aton(rec)
        else:
            txt = rec.encode()
            rdata = b"".join(bytes([len(txt[i:i + 255])]) + txt[i:i + 255] for i in range(0, len(txt), 255))
        body = b"\xc0\x0c" + struct.pack(">HHIH", qtype, qclass, 60, len(rdata)) + rdata
    hdr = struct.pack(">HHHHHH", qid, 0x8400 | rd | rcode, 1, 1 if body else 0, 0, 0)
    return hdr + question + body, name, TYPES.get(qtype, str(qtype)), rcode

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("127.0.0.1", port))
print(f"lab DNS for loopback.lab on 127.0.0.1:{port}/udp", flush=True)
while True:
    msg, addr = sock.recvfrom(512)
    try:
        resp, name, qt, rc = answer(msg)
        sock.sendto(resp, addr)
        print(f"{time.strftime('%H:%M:%S')} query {qt:<3} {name} -> {'NXDOMAIN' if rc else 'ok'}", flush=True)
    except Exception as e:
        print(f"bad query from {addr}: {e}", flush=True)
