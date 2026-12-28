"""Offline tests (no real data or cloud credentials)."""
import copy, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import cloud_config, storage
from cloud_privacy import prepare
from scoring import analyse, sha256
from provenance import known_synthetic
RAW=(Path(__file__).parent/'CyberEmpath_SYNTHETIC_140.csv').read_bytes()

class CloudTests(unittest.TestCase):
    def test_configuration(self):
        with patch.object(cloud_config,'CLOUD',True), patch.dict(os.environ,{},clear=True):
            with self.assertRaises(RuntimeError): cloud_config.validate()
            os.environ.update(DATABASE_URL='postgresql://example:fake@example.invalid/db', SECRET_KEY='x'*64, RESEARCHER_PASSWORD='fake-test-password-only')
            cloud_config.validate(); self.assertFalse(cloud_config.allow_research())
            os.environ['ALLOW_RESEARCH_DATA']='1'; self.assertTrue(cloud_config.allow_research())
    def test_throttle_and_persistence(self):
        with tempfile.TemporaryDirectory() as td,patch.object(storage,'DB',Path(td)/'test.sqlite3'):
            storage.initialize()
            self.assertEqual([storage.reserve_login(100) for _ in range(6)], [True]*5+[False])
            storage.initialize(); self.assertFalse(storage.reserve_login(399)); self.assertTrue(storage.reserve_login(400)); storage.clear_login(); self.assertTrue(storage.reserve_login(401))
            d={'filename':'demo.csv','count':140,'dataset_type':'Synthetic demo','sha256':'test'}
            id=storage.save(d); storage.set_active(id); self.assertEqual(storage.load(id),d); self.assertEqual(storage.history()[0]['id'],id)
            r={'digest':'test','dataset_type':'Synthetic demo','revision':'fake'}; storage.save_inference(id,r); self.assertEqual(storage.load_inference(id,'test','Synthetic demo'),r); storage.delete(id); self.assertIsNone(storage.active()); self.assertIsNone(storage.load_inference(id,'test','Synthetic demo'))
    def test_cloud_privacy(self):
        d=analyse(RAW,'a.csv','Synthetic demo'); self.assertTrue(known_synthetic(d['sha256'])); self.assertTrue(prepare(copy.deepcopy(d))['export'])
        d['sha256']=sha256(RAW+b'\n'); d['filename']='PRIVATE_NAME.csv'; d['demographics']=[dict(nationality='PRIVATE_NAME',age='18–24',count=5,sums=[20]*6),dict(nationality='Indian',age='65+',count=1,sums=[4]*6)]
        d['ml']['unusual']=1; d=prepare(d); self.assertIsNone(d['export']); self.assertFalse(d['ml']['plot']); self.assertIsNone(d['ml']['unusual']); self.assertNotIn('PRIVATE_NAME',str(d)); self.assertEqual(d['demographics'][0]['nationality'],'Other / unrecognized'); self.assertEqual(d['suppressed'],135)

if __name__=='__main__': unittest.main(verbosity=2)
