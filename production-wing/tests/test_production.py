import copy, json, tempfile, unittest
from pathlib import Path
from production import verify_brief, prepare_upload, read, write, sha, probe, W, H
ROOT=Path(__file__).resolve().parents[1]
class BriefTests(unittest.TestCase):
    def setUp(self): self.b=read(ROOT/'examples/01-dps.json')
    def test_examples(self):
        for p in (ROOT/'examples').glob('*.json'): verify_brief(read(p))
    def test_bad_id(self):
        self.b['id']='../../source'; self.assertRaises(ValueError,verify_brief,self.b)
    def test_missing_rights(self):
        self.b['rights']='downloaded-video'; self.assertRaises(ValueError,verify_brief,self.b)
    def test_missing_provenance(self):
        self.b['provenance']=[]; self.assertRaises(ValueError,verify_brief,self.b)
    def test_bad_bar(self):
        self.b['scenes'][1]['bars']=[['bad',float('nan')]]; self.assertRaises(ValueError,verify_brief,self.b)
    def test_no_scene(self):
        self.b['scenes']=[]; self.assertRaises(ValueError,verify_brief,self.b)
    def test_maths(self):
        self.assertAlmostEqual(40/.9 / (60/1.5)-1,1/9)
        import math
        self.assertAlmostEqual((math.ceil(100/60)-1)*1.5,1.5)
        self.assertAlmostEqual((math.ceil(100/40)-1)*.9,1.8)
        self.assertEqual(.5*200+.5*0,100)
class UploadTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name)
        write(self.p/'brief.json',read(ROOT/'examples/01-dps.json'))
        (self.p/'short.mp4').write_bytes(b'test video fixture'); (self.p/'captions.srt').write_text('test captions')
        self.cfg=self.p/'config.json'; self.c={'enabled':True,'channel_id':'UC'+'A'*22,'visibility':'private','token_file':'test'}
        write(self.cfg,self.c)
        write(self.p/'manifest.json',{'status':'REVIEW_READY','files':{k:sha(self.p/k) for k in ('brief.json','short.mp4','captions.srt')}})
    def tearDown(self): self.tmp.cleanup()
    def test_gate_accept(self): self.assertEqual(prepare_upload(self.p,self.cfg)[2]['visibility'],'private')
    def test_disabled(self):
        self.c['enabled']=False;write(self.cfg,self.c);self.assertRaises(ValueError,prepare_upload,self.p,self.cfg)
    def test_channel_required(self):
        self.c['channel_id']='';write(self.cfg,self.c);self.assertRaises(ValueError,prepare_upload,self.p,self.cfg)
    def test_visibility_required(self):
        self.c.pop('visibility');write(self.cfg,self.c);self.assertRaises(ValueError,prepare_upload,self.p,self.cfg)
    def test_changed_video(self):
        (self.p/'short.mp4').write_bytes(b'changed'); self.assertRaises(ValueError,prepare_upload,self.p,self.cfg)
    def test_duplicate(self):
        write(self.p/'upload_receipt.json',{});self.assertRaises(ValueError,prepare_upload,self.p,self.cfg)
    def test_ambiguous(self):
        write(self.p/'upload_pending.json',{});self.assertRaises(ValueError,prepare_upload,self.p,self.cfg)
    def test_not_ready(self):
        m=read(self.p/'manifest.json');m['status']='FAIL';write(self.p/'manifest.json',m);self.assertRaises(ValueError,prepare_upload,self.p,self.cfg)
class ArtifactTests(unittest.TestCase):
    def test_export(self):
        paths=sorted((ROOT/'out').glob('*/short.mp4'))
        if not paths: self.skipTest('render examples first to test media')
        for p in paths:
            m=read(p.parent/'manifest.json'); d=probe(p); v=next(x for x in d['streams'] if x['codec_type']=='video')
            self.assertEqual([v['width'],v['height']],[W,H]);self.assertTrue(any(x['codec_type']=='audio' for x in d['streams']))
            self.assertEqual(sha(p),m['files']['short.mp4'])
if __name__=='__main__': unittest.main()
