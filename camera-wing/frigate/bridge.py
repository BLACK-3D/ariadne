"""Ariadne's read-only, local Frigate review metadata boundary."""
import argparse
import ipaddress
import json
import math
import os
import re
import ssl
import sys
import time
from pathlib import Path

MAX_BYTES = 32768
MAX_SEEN = 4096
MAX_AGE = 3600
NAME = re.compile(r"[a-zA-Z0-9_-]{1,64}\Z")
IDENT = re.compile(r"[a-zA-Z0-9_.-]{1,96}\Z")
LABELS = frozenset({"person", "car", "dog", "cat", "bicycle"})
TOPIC = "frigate/reviews"

def read_policy(path):
    with open(path, "rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("oversize policy")
    p = json.loads(raw)
    if not isinstance(p, dict) or not p or len(p) > 32:
        raise ValueError("policy must list 1–32 approved cameras")
    out = {}
    for camera, zones in p.items():
        if not NAME.fullmatch(camera) or not isinstance(zones, list) or not 1 <= len(zones) <= 32:
            raise ValueError("invalid camera or zones")
        if any(not isinstance(z, str) or not NAME.fullmatch(z) for z in zones):
            raise ValueError("invalid zone name")
        out[camera] = frozenset(zones)
    return out

def is_time(value):
    return type(value) in (float, int) and 0 <= value < 4102444800 and math.isfinite(value)

def string_list(value):
    return isinstance(value, list) and len(value) <= 128 and all(isinstance(x, str) for x in value)

class Bridge:
    def __init__(self, policy):
        self.policy = policy
        self.seen = {}
        self.dropped = 0

    def ingest(self, payload, now=None, retained=False, topic=TOPIC):
        now = time.time() if now is None else now
        if retained or topic != TOPIC or not isinstance(payload, bytes) or len(payload) > MAX_BYTES:
            return None
        try:
            item = json.loads(payload)
            if not isinstance(item, dict) or item.get("type") not in ("new", "update", "end"):
                return None
            r = item.get("after")
            if not isinstance(r, dict) or r.get("severity") != "alert":
                return None
            camera, rid, start = r.get("camera"), r.get("id"), r.get("start_time")
            if not isinstance(camera, str) or camera not in self.policy:
                return None
            if not isinstance(rid, str) or not IDENT.fullmatch(rid):
                return None
            if not is_time(start) or not now - MAX_AGE <= start <= now + 30:
                return None
            data = r.get("data")
            if not isinstance(data, dict):
                return None
            zones, labels = data.get("zones"), data.get("objects")
            if not string_list(zones) or not string_list(labels):
                return None
            accepted_zones = sorted(self.policy[camera].intersection(zones))
            accepted_labels = sorted(LABELS.intersection(labels))
            if not accepted_zones or not accepted_labels:
                return None
            # Never emit labels ascribed to a specific person or vehicle; only generic
            # object categories and explicitly approved camera/zone IDs.
            key = (camera, rid)
            self.seen = {k:v for k,v in self.seen.items() if v >= now-MAX_AGE}
            if key in self.seen:
                return None
            if len(self.seen) >= MAX_SEEN:
                self.dropped += 1
                return None
            self.seen[key] = now
            # No event IDs, image paths, face/plate labels, audio, or raw input leave the bridge.
            return {"schema": "ariadne.frigate.review.v1",
                    "camera": camera, "zones": accepted_zones, "objects": accepted_labels,
                    "minute_utc": int(start//60)*60, "status": "operator_review_required"}
        except (ValueError, TypeError, OverflowError, RecursionError, UnicodeError):
            return None

def emit(event):
    if event is not None:
        print(json.dumps(event, separators=(",",":")), flush=True)

def replay(bridge, stream, now=None):
    while True:
        line = stream.readline(MAX_BYTES+1)
        if not line:
            return
        if len(line) > MAX_BYTES:
            while not line.endswith(b"\n") and line:
                line = stream.readline(MAX_BYTES+1)
            continue
        emit(bridge.ingest(line, now=now))

def settings():
    host=os.environ.get("ARIADNE_MQTT_HOST","")
    try:
        ip=ipaddress.ip_address(host)
    except ValueError:
        raise ValueError("broker must be an explicitly chosen private IPv4 address") from None
    local=ip.is_loopback or any(ip in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
    if ip.version != 4 or not local:
        raise ValueError("broker must be an explicitly chosen private IPv4 address")
    user=os.environ.get("ARIADNE_MQTT_USER","")
    password=os.environ.get("ARIADNE_MQTT_PASSWORD","")
    ca=os.environ.get("ARIADNE_MQTT_CA","")
    if not user or not password or not ca or not Path(ca).is_file():
        raise ValueError("configure broker credentials and trusted CA certificate")
    return host,user,password,ca

def listen(bridge):
    host,user,password,ca=settings()
    import paho.mqtt.client as mqtt
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv311)
    client.username_pw_set(user,password)
    ctx=ssl.create_default_context(cafile=ca)
    ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    client.tls_set_context(ctx)
    failed = False
    def connected(c, userdata, flags, reason_code, properties):
        nonlocal failed
        if reason_code.is_failure:
            failed = True
            print("Broker rejected connection",file=sys.stderr)
            c.disconnect()
            return
        rc, _mid = c.subscribe(TOPIC,qos=1)
        if rc != mqtt.MQTT_ERR_SUCCESS:
            failed = True
            c.disconnect()
    def subscribed(c, userdata, mid, reason_codes, properties):
        nonlocal failed
        if not reason_codes or any(x.is_failure for x in reason_codes):
            failed = True
            print("Broker rejected review subscription",file=sys.stderr)
            c.disconnect()
    def received(c, userdata, msg):
        emit(bridge.ingest(msg.payload,retained=msg.retain,topic=msg.topic))
    client.on_connect=connected
    client.on_subscribe=subscribed
    client.on_message=received
    # Subscribe only; no application publishes, actuation, camera control or video fetch.
    if client.connect(host,8883,keepalive=30) != mqtt.MQTT_ERR_SUCCESS:
        raise OSError("connection failed")
    rc=client.loop_forever()
    if failed or rc != mqtt.MQTT_ERR_SUCCESS:
        raise OSError("connection or subscription failed")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy",required=True)
    sub=p.add_subparsers(dest="mode",required=True)
    demo=sub.add_parser("replay")
    demo.add_argument("--at",type=float,help="fixed timestamp for synthetic replay only")
    sub.add_parser("listen")
    args=p.parse_args()
    try:
        bridge=Bridge(read_policy(args.policy))
        if args.mode=="replay":
            if args.at is not None and not is_time(args.at):
                raise ValueError("invalid replay time")
            replay(bridge,sys.stdin.buffer,args.at)
        else:
            listen(bridge)
    except (ValueError,OSError,ImportError,ssl.SSLError):
        print("Configuration or local connection failed; check policy, TLS, and dependencies.",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
