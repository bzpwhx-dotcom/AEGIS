import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from routing import *
def policy(): return dict(providers=['codex'],git='off',api_spending=False,cross_provider=False,max_parallel=1,max_attempts=2,telemetry=False,models=[],routes={c:{'kind':'coordinator'} for c in CATEGORIES})
class Tests(unittest.TestCase):
 def test_valid(self): self.assertEqual(validate(policy()),policy())
 def test_critical(self): self.assertEqual(route(policy(),'simple_code',True)['kind'],'coordinator')
 def test_protected(self):
  p=policy(); p['routes']['architecture']={'kind':'deterministic'}
  with self.assertRaises(ValueError): validate(p)
 def test_git_off(self): self.assertEqual(route(policy(),'git')['kind'],'blocked')
 def test_hybrid(self):
  p=policy(); p['providers'].append('claude')
  with self.assertRaises(ValueError): validate(p)
 def test_digest(self):
  p=policy(); d=digest(p); p['max_attempts']=3; self.assertNotEqual(d,digest(p))
 def test_worker(self):
  p=policy(); p['models']=[dict(key='test',display='fixture',provider='codex',id='fixture',verified=True,source='test',checked_at='test',efforts=['low'])]; p['routes']['simple_code']={'kind':'worker','model':'test','effort':'low'}; self.assertEqual(route(p,'simple_code')['model'],'test'); p['routes']['simple_code']['effort']='high'
  with self.assertRaises(ValueError): validate(p)
 # --- AEGIS v1.1 ---
 def test_custom_provider(self):
  p=policy(); p['providers']=['anthropic-api']; self.assertEqual(validate(p)['providers'],['anthropic-api'])
 def test_bad_provider_name(self):
  p=policy(); p['providers']=['Bad Name']
  with self.assertRaises(ValueError): validate(p)
 def test_delegation_false_blocks_workers(self):
  p=policy(); p['delegation']=False; validate(p)
  p['models']=[dict(key='m',display='m',provider='codex',id='m',verified=True,source='s',checked_at='t',efforts=[])]
  p['routes']['simple_code']={'kind':'worker','model':'m'}
  with self.assertRaisesRegex(ValueError,'delegation'): validate(p)
 def test_unknown_model_message(self):
  p=policy(); p['routes']['simple_code']={'kind':'worker','model':'ghost'}
  with self.assertRaisesRegex(ValueError,"routes.simple_code: modello 'ghost'"): validate(p)
 def test_missing_field_message(self):
  p=policy(); del p['git']
  with self.assertRaisesRegex(ValueError,'"git"'): validate(p)
 def test_v10_policy_still_valid(self):
  p=policy(); self.assertNotIn('delegation',p); self.assertEqual(route(p,'search')['kind'],'coordinator')
