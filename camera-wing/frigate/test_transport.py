"""Transport contract tested with a fake broker client, no real camera or network."""
import contextlib
import io
import json
import ssl
import sys
import time
import types
import unittest
from unittest.mock import patch
from bridge import Bridge, TOPIC, listen
from test_bridge import msg, raw

class FakeClient:
    def __init__(self, reject=False):
        self.reject=reject
        self.calls=[]
    def username_pw_set(self,u,p):self.calls.append(("auth",u,p))
    def tls_set_context(self,ctx):self.calls.append(("tls",ctx))
    def connect(self,h,p,keepalive):
        self.calls.append(("connect",h,p,keepalive));return 0
    def subscribe(self,topic,qos):
        self.calls.append(("subscribe",topic,qos));return 0,1
    def disconnect(self):self.calls.append(("disconnect",))
    def loop_forever(self):
        self.on_connect(self,None,None,types.SimpleNamespace(is_failure=False),None)
        self.on_subscribe(self,None,1,[types.SimpleNamespace(is_failure=self.reject)],None)
        if not self.reject:
            payload=raw(msg(start_time=time.time()-1))
            for retained,topic in [(True,TOPIC),(False,"frigate/events"),(False,TOPIC),(False,TOPIC)]:
                self.on_message(self,None,types.SimpleNamespace(payload=payload,retain=retained,topic=topic))
        return 0

class Transport(unittest.TestCase):
    def run_client(self, reject=False):
        c=FakeClient(reject)
        client_module=types.ModuleType("paho.mqtt.client")
        client_module.Client=lambda *a,**k:c
        client_module.CallbackAPIVersion=types.SimpleNamespace(VERSION2=2)
        client_module.MQTTv311=4
        client_module.MQTT_ERR_SUCCESS=0
        mqtt=types.ModuleType("paho.mqtt");mqtt.client=client_module
        paho=types.ModuleType("paho");paho.mqtt=mqtt
        paths=ssl.get_default_verify_paths()
        out=io.StringIO()
        with patch.dict(sys.modules,{"paho":paho,"paho.mqtt":mqtt,"paho.mqtt.client":client_module}):
            with patch("bridge.settings",return_value=("127.0.0.1","test","test",paths.cafile)):
                with contextlib.redirect_stdout(out),contextlib.redirect_stderr(io.StringIO()):
                    if reject:
                        with self.assertRaises(OSError):
                            listen(Bridge({"demo_camera":{"owner_zone"}}))
                    else:
                        listen(Bridge({"demo_camera":{"owner_zone"}}))
        return c,out.getvalue()
    def test_subscription_and_tls(self):
        c,o=self.run_client()
        self.assertEqual([x for x in c.calls if x[0]=="subscribe"],[("subscribe",TOPIC,1)])
        tls=next(x[1] for x in c.calls if x[0]=="tls")
        self.assertTrue(tls.check_hostname)
        self.assertEqual(tls.verify_mode,ssl.CERT_REQUIRED)
        self.assertEqual(tls.minimum_version,ssl.TLSVersion.TLSv1_2)
        self.assertEqual(len(o.splitlines()),1)
        self.assertEqual(json.loads(o)["objects"],["car","person"])
    def test_rejected_subscription(self):
        c,o=self.run_client(True)
        self.assertIn(("disconnect",),c.calls); self.assertEqual(o,"")
if __name__=="__main__":unittest.main()
