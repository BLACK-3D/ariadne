"""Contract tests; local model integration smoke is separately run with real assets."""
import json,math,os,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
from unittest.mock import patch
import neural_voice as nv

class VoiceTests(unittest.TestCase):
    def test_stock_voice(self):
        self.assertEqual(nv.VOICES['heart'],3)
        self.assertEqual(len(set(nv.VOICES.values())),len(nv.VOICES))
    def test_invalid_voice(self):
        with self.assertRaises(ValueError): nv.check_voice('celebrity',1.0,2)
    def test_invalid_speed(self):
        for x in [0.79,1.21,float('inf'),float('nan')]:
            with self.subTest(x=x),self.assertRaises(ValueError): nv.check_voice('heart',x,2)
    def test_invalid_threads(self):
        for x in [0,9,2.5]:
            with self.subTest(x=x),self.assertRaises(ValueError): nv.check_voice('heart',1.0,x)
    def test_missing_model(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError): nv.check_model(d)
    def test_missing_data(self):
        with tempfile.TemporaryDirectory() as d:
            for n in nv.MODEL_FILES: (Path(d)/n).write_bytes(b'placeholder')
            with self.assertRaises(FileNotFoundError): nv.check_model(d)
            (Path(d)/'espeak-ng-data').mkdir()
            self.assertEqual(nv.check_model(d),Path(d).resolve())
    def test_digest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x'; p.write_bytes(b'abc')
            self.assertEqual(nv.digest(p),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
    def test_blank(self):
        n=object.__new__(nv.NeuralNarrator); n.voice='heart';n.speed=.97
        with self.assertRaises(ValueError): n.synthesize('   ','nowhere.wav')
    def test_unsafe_voice_at_synth(self):
        n=object.__new__(nv.NeuralNarrator); n.voice='heart';n.speed=.97
        with self.assertRaises(ValueError): n.synthesize('test','nowhere.wav',voice='other')
    def test_cli_requires_neural_model(self):
        env=dict(os.environ);env.pop('ARIADNE_VOICE_MODEL_DIR',None)
        cp=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'production.py'),'render','missing.json'],env=env,capture_output=True,text=True)
        self.assertNotEqual(cp.returncode,0);self.assertIn('neural voice requires',cp.stderr)
    def test_cli_no_implicit_fallback(self):
        env=dict(os.environ);env.pop('ARIADNE_VOICE_MODEL_DIR',None)
        with tempfile.TemporaryDirectory() as d:
            cp=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'production.py'),'render','missing.json','--voice-model-dir',d],env=env,capture_output=True,text=True)
            self.assertNotEqual(cp.returncode,0);self.assertIn('required local model file missing',cp.stderr)
    def test_cli_conflict(self):
        cp=subprocess.run([sys.executable,str(Path(__file__).resolve().parents[1]/'production.py'),'render','missing.json','--voice-model-dir','somewhere','--legacy-voice'],capture_output=True,text=True)
        self.assertNotEqual(cp.returncode,0);self.assertIn('not both',cp.stderr)


class ModelSetupTests(unittest.TestCase):
    def test_tree_digest_changes_when_data_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'file';p.write_bytes(b'abc');a=nv.tree_digest(d)
            p.write_bytes(b'abd');self.assertNotEqual(a,nv.tree_digest(d))
    def test_download_mismatch_is_not_extracted(self):
        import io,prepare_voice_model as setup
        with tempfile.TemporaryDirectory() as d,patch.object(setup.urllib.request,'urlopen',return_value=io.BytesIO(b'bad')):
            with self.assertRaisesRegex(ValueError,'checksum'): setup.prepare(d)
            self.assertFalse((Path(d)/setup.FOLDER).exists())
    def test_archive_traversal_rejected(self):
        import io,tarfile,hashlib,prepare_voice_model as setup
        blob=io.BytesIO()
        with tarfile.open(fileobj=blob,mode='w:bz2') as tf:
            m=tarfile.TarInfo(setup.FOLDER+'/../escaped');m.size=1;tf.addfile(m,io.BytesIO(b'x'))
        data=blob.getvalue()
        with tempfile.TemporaryDirectory() as d,patch.object(setup,'SHA256',hashlib.sha256(data).hexdigest()),patch.object(setup.urllib.request,'urlopen',return_value=io.BytesIO(data)):
            with self.assertRaisesRegex(ValueError,'unsafe archive'): setup.prepare(d)
            self.assertFalse((Path(d)/'escaped').exists())
    def test_valid_small_archive_installs(self):
        import io,tarfile,hashlib,prepare_voice_model as setup
        blob=io.BytesIO()
        inputs={name:b"test" for name in nv.MODEL_FILES}
        inputs["espeak-ng-data/voice"]=b"phonemes"
        with tarfile.open(fileobj=blob,mode="w:bz2") as tf:
            for name,data in inputs.items():
                member=tarfile.TarInfo(setup.FOLDER+"/"+name);member.size=len(data)
                tf.addfile(member,io.BytesIO(data))
        data=blob.getvalue();h=hashlib.sha256()
        h.update(b"voice\0"+hashlib.sha256(b"phonemes").digest())
        with tempfile.TemporaryDirectory() as d,patch.object(setup,"SHA256",hashlib.sha256(data).hexdigest()),patch.object(setup.urllib.request,"urlopen",return_value=io.BytesIO(data)),patch.object(nv,"MODEL_SHA256",{f:hashlib.sha256(inputs[f]).hexdigest() for f in nv.MODEL_FILES}),patch.object(nv,"PHONEME_SHA256",h.hexdigest()):
            out=setup.prepare(d)
            self.assertEqual((out/"model.onnx").read_bytes(),b"test")
    def test_existing_model_preserved(self):
        import prepare_voice_model as setup
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/setup.FOLDER;p.mkdir();(p/'keep').write_text('keep')
            with self.assertRaises(FileExistsError): setup.prepare(d)
            self.assertEqual((p/'keep').read_text(),'keep')

if __name__=="__main__": unittest.main()
