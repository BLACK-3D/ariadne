import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch, Mock
import launch

class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.root = Path(self.work.name)
        self.data = b"hello"
        (self.root/"weights.bin").write_bytes(self.data)
        self.lock = {"files": [{"name":"weights.bin","size":5,"algorithm":"sha256",
                               "digest":hashlib.sha256(self.data).hexdigest()}]}

    def test_complete(self):
        self.assertEqual(launch.check_model(self.root, lock=self.lock), 5)

    def test_size(self):
        (self.root/"weights.bin").write_bytes(b"hell")
        with self.assertRaisesRegex(ValueError, "wrong-sized"):
            launch.check_model(self.root, lock=self.lock)

    def test_corruption_same_length(self):
        (self.root/"weights.bin").write_bytes(b"HELLO")
        self.assertEqual(launch.check_model(self.root, False, self.lock), 5)
        with self.assertRaisesRegex(ValueError, "checksum mismatch"):
            launch.check_model(self.root, lock=self.lock)

    def test_git_object_digest(self):
        row = self.lock["files"][0]
        row.update(algorithm="git-sha1",digest=hashlib.sha1(b"blob 5\0hello").hexdigest())
        self.assertEqual(launch.check_model(self.root, lock=self.lock), 5)

    def test_unexpected_file_fails(self):
        (self.root/"config.json").touch()
        with self.assertRaisesRegex(ValueError, "unexpected"):
            launch.check_model(self.root, lock=self.lock)

    def test_symlink_fails(self):
        p=self.root/"weights.bin"
        p.unlink()
        p.symlink_to(__file__)
        with self.assertRaisesRegex(ValueError, "linked"):
            launch.check_model(self.root, lock=self.lock)

    def test_bad_lock_fails(self):
        self.lock["files"][0]["name"] = "../weights.bin"
        with self.assertRaisesRegex(ValueError, "filenames"):
            launch.check_model(self.root, lock=self.lock)

    def test_exact_public_lock(self):
        f=launch.manifest()["files"]
        self.assertEqual(len(f),140)
        self.assertEqual(sum(x["size"] for x in f),18_557_080_459)

class RunnerTests(unittest.TestCase):
    @patch("launch.metadata.distribution")
    def test_pin(self, dist):
        dist.return_value.read_text.return_value=json.dumps(
            {"url":launch.RUNTIME_SOURCE,"vcs_info":{"vcs":"git","commit_id":launch.RUNTIME_COMMIT}})
        dist.return_value.version="0.7.0"
        self.assertEqual(launch.check_runtime(),"0.7.0")
        dist.return_value.read_text.return_value="{}"
        with self.assertRaisesRegex(ValueError,"does not match"):
            launch.check_runtime()

    @patch("launch.platform.system", return_value="Windows")
    def test_native_windows_holds(self, _):
        with self.assertRaisesRegex(ValueError,"WSL"):
            launch.host_device()

    @patch("launch.subprocess.run")
    def test_local_command_and_secrets(self, run):
        run.return_value=subprocess.CompletedProcess([],0,"391\n","stats")
        with patch.dict(os.environ, {"HF_TOKEN":"secret","HTTPS_PROXY":"bad","HF_HUB_OFFLINE":"0"}):
            d=launch.run_model(Path("/tmp/model"),"cuda",launch.SMOKE,"stock",64,45)
        args, opts=run.call_args
        cmd=args[0]
        self.assertEqual(cmd[-8:],["cuda","--router-mode","stock","--max-tokens","64","--temp","0","--stats"])
        self.assertEqual(opts["input"],launch.SMOKE)
        self.assertNotIn(launch.SMOKE,cmd)
        self.assertEqual(opts["env"]["HF_HUB_OFFLINE"],"1")
        self.assertNotIn("HF_TOKEN",opts["env"])
        self.assertNotIn("HTTPS_PROXY",opts["env"])
        self.assertEqual(d["answer"],"391")

    @patch("launch.subprocess.run",return_value=subprocess.CompletedProcess([],1,"","failed"))
    def test_child_exit_holds(self, _):
        with self.assertRaisesRegex(ValueError,"exited"):
            launch.run_model(Path("/tmp/model"),"mlx","x","stock",1,1)

    @patch("launch.host_device",return_value="mlx")
    @patch("launch.check_runtime",return_value="0.7.0")
    @patch("launch.check_model",return_value=5)
    @patch("launch.run_model",return_value={"answer":"390","seconds":1,"runtime_stats":""})
    def test_smoke_checks_truth(self, generate, *_):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(launch.cli(["smoke","--model-dir","/tmp/model"]),2)
        self.assertEqual(json.loads(out.getvalue())["status"],"smoke_answer_mismatch")
        generate.return_value["answer"]="391"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(launch.cli(["smoke","--model-dir","/tmp/model"]),0)

    @patch("launch.host_device",return_value="cuda")
    @patch("launch.check_runtime",return_value="0.7.0")
    @patch("launch.check_model",side_effect=ValueError("invalid hash"))
    @patch("launch.run_model")
    def test_bad_bytes_never_dispatched(self, run, *_):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(launch.cli(["smoke","--model-dir","/tmp/model"]),2)
        run.assert_not_called()

if __name__=="__main__":
    unittest.main()
