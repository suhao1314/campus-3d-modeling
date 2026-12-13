"""Portable integration tests. Run with Python 3.9+, Sculta and optionally --physics."""
import json, tempfile, subprocess, sys
from pathlib import Path
from copy import deepcopy
if not __debug__: raise RuntimeError('run without -O')
S=Path(__file__).resolve().parent
A=S.parent/'assets'/'play'

def save(path,data):
    path.write_text(json.dumps(data),encoding='utf8')

def run(*cmd,ok=True):
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
    assert (r.returncode==0)==ok,(r.stdout,r.stderr)
    return r.stdout+r.stderr

with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    out=root/'out'
    file=root/'batch.json'
    def build(doc,ok=True):
        save(file,doc)
        run(sys.executable,S/'batch.py',file,out,ok=ok)
        return json.loads((out/'index.json').read_bytes())
    portal=json.loads((A/'portal.json').read_bytes())
    for i in range(10):
        variant=deepcopy(portal)
        variant['sites'][0]['parts'][0][6]+=0.01*i
        save(root/f'p{i}.json',variant)
    doc=dict(version=1,limits=dict(triangles=40),assets=[
        dict(id=f'portal_{j}',at=[j*10,0,0],source=f'p{j%10}.json') for j in range(100)])
    first=build(doc)
    assert first['summary']==dict(built=10,cached=0) and first['totals']['triangles']==3600
    assert build(doc)['summary']==dict(built=0,cached=10)
    doc['assets'][1]['at']=[1,3,7]
    moved=build(doc)
    assert moved['summary']['built']==0
    portal['sites'][0]['parts'][0][6]=4
    save(root/'p0.json',portal)
    changed=build(doc)
    assert changed['fingerprint']!=moved['fingerprint']
    assert changed['summary']==dict(built=1,cached=9)
    bad=out/changed['assets'][0]['file']
    bad.write_bytes(b'broken')
    assert build(doc)['summary']==dict(built=1,cached=9)
    assert bad.read_bytes()[:4]==b'glTF'
    doc['assets'][1]['limits']={'triangles':2}
    assert list(build(doc,False)['errors'])==['portal_1']
    assert json.loads((out/'last-ready.json').read_bytes())['fingerprint']==changed['fingerprint']
    doc['scene_limits']={'triangles':3599}
    both=build(doc,False)
    assert set(both['errors'])=={'portal_1','@scene.triangles'} and both['totals']['triangles']==3600
    doc['scene_limits']={'triangles':'3599'}
    assert '@batch' in build(doc,False)['errors']
    run(sys.executable,S/'batch.py',file,out,'--plan',ok=False)
    doc['assets'][1].pop('limits')
    doc['scene_limits']={'triangles':3500}
    assert '@scene.triangles' in build(doc,False)['errors']
    del doc['scene_limits']
    doc['assets'][0]['source']='../invalid.json'
    assert len(build(doc,False)['assets'])==99
    doc['assets'][0]['id']='portal_1'
    assert build(doc,False)['state']=='blocked'
    save(root/'portal.json',json.loads((A/'portal.json').read_bytes()))
    route=json.loads((A/'route.json').read_bytes())
    small=json.loads((A/'batch.json').read_bytes())
    assert build(small)['state']=='ready'
    print('PASS 100 placements / 10 variants, warm cache, changed placement, single rebuild, corruption, limits, isolation, duplicate id')
    glb=(out/json.loads((out/'index.json').read_bytes())['assets'][0]['file']).read_bytes()
    (root/'local.glb').write_bytes(glb)
    plain=deepcopy(small)
    for row in plain['assets']: row.update(source='local.glb',credit='fixture',status='estimated')
    assert build(plain)['summary']==dict(built=1,cached=0)
    assert build(plain)['summary']==dict(built=0,cached=1)
    del plain['assets'][2]['credit']
    assert list(build(plain,False)['errors'])==['classroom']
    (root/'local.glb').write_bytes(b'bad')
    assert build(plain,False)['measured']==0
    assert build(small)['state']=='ready'
    print('PASS repeated GLB, missing attribution and malformed GLB')
    if '--physics' in sys.argv:
        cmd=('node',S/'verify.cjs',out)
        print(run(*cmd,A/'route.json').strip())
        for mode,expected in [('width','route blocked'),('zone','missing or overlapping'),('collision','unexpected obstruction')]:
            data=deepcopy(route)
            if mode=='width': data['radius']=.8
            if mode=='zone': data['zones']['library']['center'][0]=5
            if mode=='collision': data['solids'].remove('portal_right')
            save(root/'bad.json',data)
            assert expected in run(*cmd,root/'bad.json',ok=False)
        print('PASS rejects oversized capsule, displaced trigger and missing wall')
