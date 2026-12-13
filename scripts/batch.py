"""Build site JSONs or inventory self-contained GLBs. Stdlib Python 3.9+."""
import argparse, concurrent.futures, hashlib, json, math, os, re, shutil, struct
import subprocess as sp
import sys, tempfile, uuid
from pathlib import Path
import sculta_site as site

def require(cond, msg):
    if not cond:
        raise ValueError(msg)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def encode(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',',':')).encode()

def save(path, data):
    tmp = path.with_name('.'+uuid.uuid4().hex)
    tmp.write_bytes(encode(data)+b'\n')
    tmp.replace(path)

def stats(path):
    raw = path.read_bytes()
    sig, ver, length, size, kind = struct.unpack_from('<4sIIII',raw)
    require((sig,ver,length,kind)==(b'glTF',2,len(raw),0x4e4f534a), 'invalid GLB header')
    doc = json.loads(raw[20:20+size])
    for key in ('buffers','images'):
        require(all('uri' not in obj for obj in doc.get(key,[])), 'embed images and buffers in GLB')
    def item(seq, i):
        require(type(i) is int and 0 <= i < len(seq),'bad reference')
        return seq[i]
    nodes = doc['nodes']
    todo = list(item(doc['scenes'],doc.get('scene',0))['nodes'])
    seen = set()
    triangles = draws = 0
    while todo:
        n = todo.pop()
        node = item(nodes,n)
        require(n not in seen,'cycle or repeated node')
        seen.add(n)
        todo.extend(node.get('children',[]))
        require('EXT_mesh_gpu_instancing' not in node.get('extensions',{}),'expand GPU instances for counts')
        if 'mesh' in node:
            for prim in item(doc['meshes'],node['mesh'])['primitives']:
                require(prim.get('mode',4)==4,'triangulate before budgeting')
                index = prim.get('indices',prim['attributes']['POSITION'])
                count = item(doc['accessors'],index)['count']
                require(type(count) is int and count>0 and count%3==0,'bad triangle count')
                triangles += count//3
                draws += 1
    require(triangles>0,'empty scene')
    return dict(triangles=triangles, primitives=draws, materials=len(doc.get('materials',[])),
                images=len(doc.get('images',[])), bytes=len(raw))

def vec(x):
    return isinstance(x,list) and len(x)==3 and all(type(i) in (float,int) and math.isfinite(i) for i in x)

def prepare(root, obj, tool, memo):
    require(not Path(obj['source']).is_absolute(),'use relative inputs')
    src = (root/obj['source']).resolve()
    require(src.is_relative_to(root) and src.is_file(),'input outside manifest tree or missing')
    is_site = src.suffix.lower()=='.json'
    require(is_site or src.suffix.lower()=='.glb','expected site JSON or GLB')
    if not is_site:
        require(obj.get('credit','').strip() and obj.get('status') in ['estimated','verified'],'GLB requires credit and status')
    if src in memo:return memo[src]
    if is_site:
        cfg = json.loads(src.read_bytes())
        site.build(cfg)
        data = encode(cfg)
        require(tool,'Sculta missing. Supply SCULTA or an exported GLB')
        content_hash=digest(data)
    else:
        content_hash=digest(src.read_bytes())
    key = digest(encode([content_hash,tool if is_site else 'GLB',digest(Path(__file__).read_bytes()),
                         digest(Path(site.__file__).read_bytes())]))
    memo[src]=(key, is_site, data if is_site else (src,content_hash))
    return memo[src]

def produce(job, cache):
    key, is_site, data = job
    dest = cache/key
    files = ['model.glb']+(['site.json','model.sculta','report.json','preview.png'] if is_site else [])
    require(not dest.is_symlink(),'unexpected cache link')
    if dest.exists():
        try:
            actual = {f:digest((dest/f).read_bytes()) for f in files}
            if (is_site or actual['model.glb']==data[1]) and actual==json.loads((dest/'hashes.json').read_bytes()) and (not is_site or (dest/'site.json').read_bytes()==data):
                return 'cached',stats(dest/'model.glb')
        except (OSError,ValueError,KeyError,struct.error):
            pass
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        out = Path(tmp)/'artifact'
        if is_site:
            source = Path(tmp)/'site.json'
            source.write_bytes(data)
            result = sp.run([sys.executable,site.__file__,str(source),str(out)],capture_output=True,timeout=120)
            require(not result.returncode, result.stderr.decode(errors='replace')[-350:])
            source.rename(out/'site.json')
        else:
            out.mkdir()
            shutil.copyfile(data[0],out/'model.glb')
            require(digest((out/'model.glb').read_bytes())==data[1],'input changed while copying')
        counts = stats(out/'model.glb')
        save(out/'hashes.json',{f:digest((out/f).read_bytes()) for f in files})
        if dest.exists():
            dest.rename(cache/('invalid-'+uuid.uuid4().hex))
        out.rename(dest)
        return 'built',counts

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--jobs',type=int,choices=range(1,5),default=2)
    parser.add_argument('--plan',action='store_true')
    a = parser.parse_args()
    output = a.output.resolve()
    require(not output.is_relative_to(Path(__file__).resolve().parents[1]),'output must be outside Skill')
    if not a.plan:
        output.mkdir(parents=True,exist_ok=True)
        require(not any(output.iterdir()) or (output/'.model-batch').is_file(), 'choose a dedicated batch output')
        (output/'.model-batch').touch()
        cache = output/'cache'
        cache.mkdir(exist_ok=True)
        require(not cache.is_symlink(),'use local cache')
        index = output/'index.json'
        if index.is_file():
            try:
                previous=json.loads(index.read_bytes())
                if previous.get('state')=='ready':save(output/'last-ready.json',previous)
            except (ValueError,AttributeError):
                pass
        save(index,dict(state='checking'))
    try:
        return execute(a,output)
    except Exception as e:
        if not a.plan:save(index,dict(state='blocked',errors={'@batch':str(e)}))
        print('Invalid batch:',e,file=sys.stderr)
        return 1

def execute(a,output):
    cache = output/'cache'
    index = output/'index.json'
    doc = json.loads(a.manifest.read_bytes())
    require(doc['version']==1 and doc['assets'],'empty batch or unknown version')
    for k,v in doc.get('scene_limits',{}).items():
        require(k in ('triangles','primitives') and type(v)==int and v>=0,'invalid scene_limits')
    assets = doc['assets']
    keys = [x['id'] for x in assets]
    require(all(re.fullmatch('[a-z][a-z0-9_]{0,62}',i) for i in keys) and len(keys)==len(set(keys)), 'use unique lowercase ASCII ids')
    root = a.manifest.resolve().parent
    sc = shutil.which(os.environ.get('SCULTA','sculta'))
    needs_tool=any(str(x.get('source','')).lower().endswith('.json') for x in assets)
    tool = sp.check_output([sc,'--version'],text=True,timeout=10).strip() if sc and needs_tool else None
    jobs, rows, errors, memo = {}, {}, {}, {}
    for obj in assets:
        name = obj['id']
        try:
            require(vec(obj.get('at',[0,0,0])),'at requires east,north,up in metres')
            require(type(obj.get('yaw',0)) in (int,float) and math.isfinite(obj.get('yaw',0)), 'invalid yaw')
            limits = {**doc['limits'], **obj.get('limits',{})}
            require(limits and all(k in ('triangles','primitives','materials','bytes','images') and type(v)==int and v>=0 for k,v in limits.items()),'invalid limits')
            job = prepare(root,obj,tool,memo)
            jobs[job[0]]=job
            rows[name]=dict(obj, key=job[0],file='cache/'+job[0]+'/model.glb')
        except Exception as e:
            errors[name]=str(e)
    print(f'{len(keys)} placements, {len(jobs)} distinct inputs, {len(errors)} invalid')
    if a.plan:
        for i in list(errors)[:5]:print(i, errors[i])
        return int(bool(errors))
    fingerprint=digest(encode([doc,[(k,r['key']) for k,r in rows.items()]]))
    save(index,dict(state='building',fingerprint=fingerprint))
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        futures = {k:pool.submit(produce,j,cache) for k,j in jobs.items()}
        for name,row in rows.items():
            try:
                mode,counts = futures[row['key']].result()
                row.update(result=mode,stats=counts)
                over = [f'{k}={counts[k]}>{v}' for k,v in {**doc['limits'], **row.get('limits',{})}.items() if counts[k]>v]
                require(not over,', '.join(over))
            except Exception as e:
                errors[name]=str(e)
    good = [r for i,r in rows.items() if i not in errors]
    measured = [r for r in rows.values() if 'stats' in r]
    totals = {field:sum(r['stats'][field] for r in measured) for field in ('triangles','primitives')}
    for k,v in doc.get('scene_limits',{}).items():
        if totals[k]>v: errors['@scene.'+k]=f'{totals[k]}>{v}'
    summary = {k:len({r['key'] for r in rows.values() if r.get('result')==k}) for k in ('cached','built')}
    result = dict(state='blocked' if errors else 'ready',fingerprint=fingerprint, tool=tool,
                  summary=summary,totals=totals,measured=len(measured),requested=len(keys),assets=good,errors=errors)
    save(index,result)
    print(result['state'],summary,totals,'errors',len(errors))
    for i in list(errors)[:5]:print(i, errors[i])
    return int(bool(errors))

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,KeyError,OSError,TypeError) as e:sys.exit('Invalid batch: '+str(e))
