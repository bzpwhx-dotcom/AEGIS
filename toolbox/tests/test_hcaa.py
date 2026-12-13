import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import hcaa
class HCAA(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
        self.m={'stages':[dict(id=k,depends_on=d,inputs=[i],rules=['rule'],contract='contract',output=o) for k,d,i,o in [('a',[],'input','a'),('b',['a'],'a','b'),('c',[],'other','c')]]}
        for n in ['input','a','b','other','c','rule','contract']: (self.root/n).write_text(n)
    def test_replay(self):
        old=hcaa.snapshot(self.root,self.m); (self.root/'input').write_text('new'); self.assertEqual(set(hcaa.replay(self.root,self.m,old)['stale']),{'a','b'})
    def test_unchanged(self):
        self.assertFalse(hcaa.replay(self.root,self.m,hcaa.snapshot(self.root,self.m))['stale'])
    def test_missing(self):
        old=hcaa.snapshot(self.root,self.m); (self.root/'a').unlink(); self.assertEqual(set(hcaa.replay(self.root,self.m,old)['stale']),{'a','b'})
    def test_cycle(self):
        self.m['stages'][0]['depends_on']=['b']; self.assertRaises(ValueError,hcaa.snapshot,self.root,self.m)
    def test_escape(self): self.assertRaises(ValueError,hcaa.resolve,self.root,'../outside')
    def test_evidence(self):
        e=dict(status='observed',source='input',sha256=hcaa.fingerprint(self.root,'input'),location='line 1',claim='input'); r=hcaa.evidence(self.root,[e]); self.assertTrue(r['structural_pass']); self.assertFalse(r['accepted']); e['status']='disputed'; self.assertFalse(hcaa.evidence(self.root,[e])['structural_pass'])
