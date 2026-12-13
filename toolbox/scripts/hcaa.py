"""AEGIS v1.1 - HCAA manifest and replay helper (invariato da Adaptive Routing 2.1). No inference or external actions."""
import argparse, hashlib, json
from pathlib import Path

def resolve(root, name):
    p = Path(name)
    if p.is_absolute(): raise ValueError('absolute path')
    root = Path(root).resolve(); p = (root / p).resolve()
    if not p.is_relative_to(root): raise ValueError('path outside root')
    return p

def order(stages):
    by = {s['id']: s for s in stages}
    if len(by) != len(stages): raise ValueError('duplicate stage')
    done=[]; active=set()
    def visit(k):
        if k in active: raise ValueError('dependency cycle')
        if k in done: return
        if k not in by: raise ValueError('unknown dependency')
        active.add(k)
        for d in by[k]['depends_on']: visit(d)
        active.remove(k); done.append(k)
    for k in by: visit(k)
    return [by[k] for k in done]

def fingerprint(root, name):
    p=resolve(root,name)
    if not p.is_file(): return None
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(65536),b''): h.update(b)
    return h.hexdigest()

def snapshot(root, manifest):
    result={}
    for s in order(manifest['stages']):
        names=s['inputs']+s['rules']+[s['contract'],s['output']]
        result[s['id']]={'spec':s,'files':{n:fingerprint(root,n) for n in names}}
    return result

def replay(root, manifest, previous):
    current=snapshot(root,manifest); stale={}
    for s in order(manifest['stages']):
        k=s['id']; c=current[k]; reasons=[]
        if previous.get(k)!=c: reasons.append('changed specification or file')
        if any(v is None for v in c['files'].values()): reasons.append('missing file')
        if any(d in stale for d in s['depends_on']): reasons.append('stale dependency')
        if reasons: stale[k]=reasons
    return {'stale':stale,'unchanged':[k for k in current if k not in stale], 'removed':sorted(set(previous)-set(current))}

def evidence(root, entries):
    issues=[]
    for i,e in enumerate(entries):
        if e['status'] not in ('observed','calculated','assumed','disputed'): issues.append([i,'invalid status']); continue
        if e['status'] in ('assumed','disputed'): issues.append([i,'requires coordinator resolution'])
        if not e.get('location') or not e.get('claim'): issues.append([i,'missing pointer or claim'])
        actual=fingerprint(root,e['source'])
        if actual is None or actual!=e.get('sha256'): issues.append([i,'missing or changed source'])
        if e['status']=='calculated' and not e.get('method'): issues.append([i,'missing method'])
    return {'issues':issues,'structural_pass':not issues,'accepted':False}

def main():
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['snapshot','replay','evidence']); p.add_argument('root'); p.add_argument('file'); p.add_argument('previous',nargs='?'); a=p.parse_args()
    load=lambda f:json.loads(Path(f).read_text(encoding='utf-8'))
    try:
        data=load(a.file)
        result=snapshot(a.root,data) if a.command=='snapshot' else replay(a.root,data,load(a.previous)) if a.command=='replay' else evidence(a.root,data)
        print(json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError,KeyError,TypeError,OSError) as e: p.exit(2,str(e)+'\n')
if __name__=='__main__': main()
