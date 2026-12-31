import copy
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from bridge import Bridge, MAX_BYTES, MAX_AGE, MAX_SEEN, read_policy, settings

NOW = 1780000000
def msg(kind="new", rid="demo-1", **overrides):
    after={"id":rid,"camera":"demo_camera","start_time":NOW-10,"severity":"alert",
           "data":{"zones":["owner_zone","unapproved"],"objects":["person","car","unknown"],
                   "sub_labels":["PRIVATE NAME"],"audio":["PRIVATE AUDIO"]},
           "thumb_path":"/secret/image.jpg"}
    after.update(overrides)
    return {"type":kind,"after":after}
def raw(m): return json.dumps(m).encode()

class Tests(unittest.TestCase):
    def setUp(self):
        self.b=Bridge({"demo_camera":frozenset({"owner_zone"})})
    def test_minimal_output(self):
        e=self.b.ingest(raw(msg()),NOW)
        self.assertEqual(e,{"schema":"ariadne.frigate.review.v1","camera":"demo_camera",
                            "zones":["owner_zone"],"objects":["car","person"],
                            "minute_utc":int((NOW-10)//60)*60,"status":"operator_review_required"})
        for x in ("PRIVATE","/secret","demo-1","unapproved","unknown"):
            self.assertNotIn(x,json.dumps(e))
    def test_dedupe(self):
        self.assertIsNotNone(self.b.ingest(raw(msg()),NOW))
        for k in ("new","update","end"):
            self.assertIsNone(self.b.ingest(raw(msg(k)),NOW))
    def test_upgrade(self):
        self.assertIsNone(self.b.ingest(raw(msg(severity="detection")),NOW))
        self.assertIsNotNone(self.b.ingest(raw(msg("update")),NOW))
    def test_end_after_gap(self):
        self.assertIsNotNone(self.b.ingest(raw(msg("end")),NOW))
    def test_wrong_topic(self):
        self.assertIsNone(self.b.ingest(raw(msg()),NOW,topic="frigate/events"))
    def test_retained(self):
        self.assertIsNone(self.b.ingest(raw(msg()),NOW,retained=True))
    def test_unknown_camera(self):
        self.assertIsNone(self.b.ingest(raw(msg(camera="outside")),NOW))
    def test_invalid_camera(self):
        for v in (None,[],{},1):
            self.assertIsNone(self.b.ingest(raw(msg(camera=v)),NOW))
    def test_invalid_id(self):
        for v in (None,"../../abc","a"*97,[],{"x":1}):
            self.assertIsNone(self.b.ingest(raw(msg(rid=v)),NOW))
    def test_wrong_zone(self):
        self.assertIsNone(self.b.ingest(raw(msg(data={"zones":["street"],"objects":["person"]})),NOW))
    def test_namespaces(self):
        for v in ([],["person"],["owner_zone extra"],["OWNER_ZONE"]):
            self.assertIsNone(self.b.ingest(raw(msg(data={"zones":v,"objects":["person"]})),NOW))
    def test_unknown_objects(self):
        self.assertIsNone(self.b.ingest(raw(msg(data={"zones":["owner_zone"],"objects":["PRIVATE_NAME"]})),NOW))
    def test_malformed_data(self):
        for v in (None,[],{"zones":"owner_zone","objects":["person"]},{"zones":[{}],"objects":["person"]}):
            self.assertIsNone(self.b.ingest(raw(msg(data=v)),NOW))
    def test_stale_future(self):
        for v in (NOW-MAX_AGE-1,NOW+31,True,"2026",float("nan"),float("inf"),10**400):
            self.assertIsNone(self.b.ingest(raw(msg(start_time=v)),NOW))
    def test_invalid_json(self):
        for x in (b"",b"[]",b"null",b"{",b"\xff",b"["*2000+b"]"*2000,b"x"*(MAX_BYTES+1)):
            self.assertIsNone(self.b.ingest(x,NOW))
    def test_missing_type(self):
        m=msg();del m["type"]
        self.assertIsNone(self.b.ingest(raw(m),NOW))
    def test_in_memory_cap(self):
        self.b.seen={("demo_camera",str(i)):NOW for i in range(MAX_SEEN)}
        self.assertIsNone(self.b.ingest(raw(msg()),NOW))
        self.assertEqual(self.b.dropped,1)
        self.assertIsNotNone(self.b.ingest(raw(msg(start_time=NOW+MAX_AGE+1)),NOW+MAX_AGE+1))
    def test_policy(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"p.json";p.write_text('{"demo_camera":["owner_zone"]}')
            self.assertEqual(read_policy(p),{"demo_camera":frozenset({"owner_zone"})})
            for v in ({},{"all":[]},{"camera":["*"]},{"bad/zone":["zone"]},{"camera":"zone"}):
                p.write_text(json.dumps(v))
                with self.assertRaises(ValueError):read_policy(p)
    def test_network_policy(self):
        for v in ("8.8.8.8","0.0.0.0","169.254.1.1","example.org","::1","100.64.1.1"):
            with patch.dict(os.environ,{"ARIADNE_MQTT_HOST":v},clear=True):
                with self.assertRaises(ValueError):settings()
    def test_credentials_required(self):
        with patch.dict(os.environ,{"ARIADNE_MQTT_HOST":"192.168.1.9"},clear=True):
            with self.assertRaises(ValueError):settings()
    def test_cli_replay(self):
        cmd=[sys.executable,"bridge.py","--policy","policy.example.json","replay","--at",str(NOW)]
        result=subprocess.run(cmd,input=b"X"*(MAX_BYTES*2)+b"\n"+raw(msg())+b"\n"+raw(msg())+b"\n",
                              capture_output=True,check=True)
        self.assertEqual(len(result.stdout.splitlines()),1)
        self.assertEqual(json.loads(result.stdout)["status"],"operator_review_required")
        self.assertEqual(result.stderr,b"")
    def test_randomized_invalid_fields(self):
        rng=random.Random(261230)
        values={
            "camera":[None,False,[],{},"unexpected",1,["x"],"x"*1000],
            "id":[None,False,[],{},"../invalid",1,["x"],"x"*1000],
            "start_time":[None,False,[],{},"unexpected",1,["x"],"x"*1000],
            "severity":[None,False,[],{},"unexpected",1,["x"],"x"*1000],
            "data":[None,False,[],{},"unexpected",1,["x"],{"objects":[]}],
        }
        for i in range(10000):
            m=msg(rid=f"case-{i}")
            field=rng.choice(list(values))
            m["after"][field]=rng.choice(values[field])
            self.assertIsNone(self.b.ingest(raw(m),NOW),(field,m))
    def test_cli_missing_policy(self):
        res=subprocess.run([sys.executable,"bridge.py","--policy","missing.json","replay"],input=b"",
                           capture_output=True)
        self.assertEqual(res.returncode,1)
        self.assertNotIn(b"Traceback",res.stderr)
if __name__=="__main__":unittest.main()
