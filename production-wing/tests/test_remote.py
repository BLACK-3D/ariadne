import tempfile, unittest
from pathlib import Path
from unittest.mock import Mock
from production import verify_remote, sha, write, read, prepare_upload

CHANNEL='UC'+'A'*22
VID='test_vid_01'
class RemoteReceipt(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name)
        for k in ('brief.json','short.mp4','captions.srt'):(self.p/k).write_text(k)
        self.pending={'channel':CHANNEL,'visibility':'private','video_id':VID,'files':{k:sha(self.p/k) for k in ('brief.json','short.mp4','captions.srt')}}
        write(self.p/'upload_pending.json',self.pending)
        self.yt=Mock()
        self.v={'id':VID,'snippet':{'channelId':CHANNEL},'status':{'privacyStatus':'private','uploadStatus':'processed'},'processingDetails':{'processingStatus':'succeeded'}}
        self.yt.videos.return_value.list.return_value.execute.return_value={'items':[self.v]}
    def tearDown(self):self.tmp.cleanup()
    def verify(self):return verify_remote(self.yt,self.p)
    def pending_only(self):
        self.assertTrue((self.p/'upload_pending.json').exists())
        self.assertFalse((self.p/'upload_receipt.json').exists())
        self.yt.videos.return_value.insert.assert_not_called()
    def test_success_readback(self):
        r=self.verify();self.assertEqual(r['status'],'REMOTE_VERIFIED');self.assertFalse(r['srt_uploaded'])
        self.assertEqual(read(self.p/'upload_receipt.json'),r)
        self.assertFalse((self.p/'upload_pending.json').exists())
        self.yt.videos.return_value.list.assert_called_once_with(part='snippet,status,processingDetails',id=VID)
        self.yt.videos.return_value.insert.assert_not_called()
    def test_wrong_channel(self):
        self.v['snippet']['channelId']='UC'+'B'*22
        self.assertRaises(ValueError,self.verify);self.pending_only()
    def test_wrong_privacy(self):
        self.v['status']['privacyStatus']='public'
        self.assertRaises(ValueError,self.verify);self.pending_only()
    def test_wrong_id(self):
        self.v['id']='wrong'
        self.assertRaises(ValueError,self.verify);self.pending_only()
    def test_missing_fields(self):
        self.v.pop('processingDetails')
        self.assertRaises(ValueError,self.verify);self.pending_only()
    def test_processing_pending(self):
        self.v['processingDetails']['processingStatus']='processing'
        self.assertEqual(self.verify()['status'],'PROCESSING');self.pending_only()
        self.v['processingDetails']['processingStatus']='succeeded'
        self.assertEqual(self.verify()['status'],'REMOTE_VERIFIED')
    def test_processing_failed(self):
        self.v['processingDetails']['processingStatus']='failed'
        self.assertRaises(ValueError,self.verify);self.pending_only()
    def test_upload_status(self):
        self.v['status']['uploadStatus']='rejected'
        self.assertRaises(ValueError,self.verify);self.pending_only()
    def test_missing_remote_video(self):
        self.yt.videos.return_value.list.return_value.execute.return_value={'items':[]}
        self.assertRaises(ValueError,self.verify);self.pending_only()
    def test_api_error(self):
        self.yt.videos.return_value.list.return_value.execute.side_effect=RuntimeError('mock error')
        self.assertRaises(RuntimeError,self.verify);self.pending_only()
    def test_unknown_id(self):
        self.pending.pop('video_id');write(self.p/'upload_pending.json',self.pending)
        self.assertRaises(ValueError,self.verify);self.pending_only();self.yt.videos.assert_not_called()
    def test_modified_caption(self):
        (self.p/'captions.srt').write_text('changed')
        self.assertRaises(ValueError,self.verify);self.pending_only();self.yt.videos.assert_not_called()

class UploadLifecycle(unittest.TestCase):
    def setUp(self):
        from production import read
        self.tmp=tempfile.TemporaryDirectory(); self.p=Path(self.tmp.name)
        write(self.p/'brief.json',read(Path(__file__).resolve().parents[1]/'examples/01-dps.json'))
        for k in ('short.mp4','captions.srt'):(self.p/k).write_text(k)
        write(self.p/'manifest.json',{'status':'REVIEW_READY','files':{k:sha(self.p/k) for k in ('brief.json','short.mp4','captions.srt')}})
        self.cfg=self.p/'config.json';write(self.cfg,{'enabled':True,'channel_id':CHANNEL,'visibility':'private','token_file':'not-used'})
        self.yt=Mock();self.yt.videos.return_value.insert.return_value.execute.return_value={'id':VID}
        self.remote={'id':VID,'snippet':{'channelId':CHANNEL},'status':{'privacyStatus':'private','uploadStatus':'uploaded'},'processingDetails':{'processingStatus':'processing'}}
        self.yt.videos.return_value.list.return_value.execute.return_value={'items':[self.remote]}
    def tearDown(self):self.tmp.cleanup()
    def upload(self):
        from unittest.mock import patch
        from types import ModuleType
        import sys
        from production import upload
        fake=ModuleType('googleapiclient.http'); fake.MediaFileUpload=Mock()
        with patch.dict(sys.modules,{'googleapiclient.http':fake}),patch('production.authorized_client',return_value=self.yt):
            return upload(self.p,self.cfg)
    def test_upload_processing_and_reconcile(self):
        from unittest.mock import patch
        from production import reconcile
        self.assertEqual(self.upload()['status'],'PROCESSING')
        self.assertEqual(read(self.p/'upload_pending.json')['video_id'],VID)
        self.assertRaises(ValueError,self.upload)
        self.remote['status']['uploadStatus']='processed'
        self.remote['processingDetails']['processingStatus']='succeeded'
        with patch('production.authorized_client',return_value=self.yt):
            self.assertEqual(reconcile(self.p,self.cfg)['status'],'REMOTE_VERIFIED')
        self.yt.videos.return_value.insert.assert_called_once()
        self.assertEqual(self.yt.videos.return_value.insert.call_args.kwargs['body']['status']['privacyStatus'],'private')
    def test_insert_ambiguous_blocks_retry(self):
        self.yt.videos.return_value.insert.return_value.execute.side_effect=RuntimeError('unknown')
        self.assertRaises(RuntimeError,self.upload)
        self.assertTrue((self.p/'upload_pending.json').exists())
        self.assertRaises(ValueError,self.upload)
        self.yt.videos.return_value.insert.assert_called_once()
    def test_reconcile_different_config(self):
        from production import reconcile
        self.upload()
        c=read(self.cfg);c['visibility']='public';write(self.cfg,c)
        self.assertRaises(ValueError,reconcile,self.p,self.cfg)
