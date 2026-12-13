"""Static site JSON -> Sculta-Pipe, strict geometry report, named GLB and PNG. Python 3.9+."""
import argparse, json, math, os, re, shutil, struct, subprocess
from pathlib import Path

def build(data):
    lines=['units("m")']
    ids=set()
    parts={}
    for site in data['sites']:
        key=site['id']
        if not key or key in ids or not site['source'].strip() or site['status'] not in ('verified','estimated'):
            raise ValueError(f'Check id/source/status: {key}')
        ids.add(key)
        if 'xy' in site:
            east,north=site['xy']
        else:
            lon0,lat0=data['origin']
            lon,lat=site['lonlat']
            east=math.radians(lon-lon0)*6378137*math.cos(math.radians(lat0))
            north=math.radians(lat-lat0)*6378137
        r=site['rotation']
        a=math.radians(r)
        c,s=math.cos(a),math.sin(a)
        for tag,x,y,z,w,d,h in site['parts']:
            name=f'{key}_{tag}'
            if not re.fullmatch('[a-zA-Z][a-zA-Z0-9_]{0,59}',name) or name in parts:
                raise ValueError(f'Use unique ASCII part identifiers: {name}')
            rgb=site.get('colors',{}).get(tag,site.get('color',[.84,.81,.74]))
            if len(rgb)!=3 or not all(0<=q<=1 for q in rgb) or min(w,d,h)<=0:
                raise ValueError(f'Check dimensions and RGB: {name}')
            center=[east+c*x-s*y,north+s*x+c*y,site.get('base',0)+z+h/2]
            size=[abs(c)*w+abs(s)*d,abs(c)*d+abs(s)*w,h]
            def fmt(*values):
                if not all(math.isfinite(v) for v in values):raise ValueError(name)
                return ','.join(f'{v:.9f}'.rstrip('0').rstrip('.') for v in values)
            lines.append(f'{name} = box({fmt(w,d,h)}) | rot(0,0,{fmt(r)}) | move({fmt(*center)}) | color({fmt(*rgb)})')
            parts[name]=(center,size)
    if not parts:raise ValueError('No parts')
    return '\n'.join(lines)+'\n',parts

def check(path,report,parts):
    raw=path.read_bytes()
    magic,version,total,length,typ=struct.unpack_from('<4sIIII',raw)
    if (magic,version,total,typ)!=(b'glTF',2,len(raw),0x4e4f534a):raise ValueError('Invalid GLB')
    doc=json.loads(raw[20:20+length])
    nodes={n['name']:n for n in doc['nodes'] if 'mesh' in n}
    if not report['ok'] or nodes.keys()!=parts.keys() or report['parts'].keys()!=parts.keys():
        raise ValueError('Missing parts. Check --scene and identifiers')
    for name,(center,size) in parts.items():
        stats=report['parts'][name]
        if not stats['watertight'] or not stats['consistent_winding']:raise ValueError(name)
        # Decode real GLB vertices. Several named nodes can reuse a mesh.
        node=nodes[name]
        prim=doc['meshes'][node['mesh']]['primitives'][0]
        acc=doc['accessors'][prim['attributes']['POSITION']]
        buf=doc['bufferViews'][acc['bufferView']]
        addr=28+length+buf.get('byteOffset',0)+acc.get('byteOffset',0)
        if 'matrix' in node or acc['componentType']!=5126:raise ValueError('Check GLB layout')
        scale=node.get('scale',[1]*3)
        offset=node.get('translation',[0]*3)
        x,y,z,w=node.get('rotation',[0,0,0,1])
        rot=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
             [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
             [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
        world=[]
        for j in range(acc['count']):
            v=struct.unpack_from('<fff',raw,addr+j*buf.get('byteStride',12))
            u,up,back=[b+sum(row[k]*v[k]*scale[k] for k in range(3)) for row,b in zip(rot,offset)]
            world.append((u,-back,up))
        for i,col in enumerate(zip(*world)):
            lo,hi=min(col),max(col)
            if abs((lo+hi)/2-center[i])>.001 or abs(hi-lo-size[i])>.001:
                raise ValueError('Unexpected GLB transform: '+name)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path,help='new output folder')
    p.add_argument('--view',default='iso',choices=['quad','iso','front','top','left','right','back'])
    args=p.parse_args()
    sc=shutil.which(os.environ.get('SCULTA','sculta'))
    if not sc:p.error('Set SCULTA to the sculta executable or add it to PATH')
    code,parts=build(json.loads(args.input.read_text(encoding='utf-8')))
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    (out/'model.sculta').write_text(code,encoding='utf-8')
    result=subprocess.check_output([sc,'eval','--strict','--scene','--json','--out','model.glb',
        '--render','preview.png','--size','1024','--view',args.view,'model.sculta'],cwd=out)
    (out/'report.json').write_bytes(result)
    check(out/'model.glb',json.loads(result),parts)
    if not (out/'preview.png').read_bytes().startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('Invalid preview')
    print(f'PASS: {len(parts)} parts, bounds and axes verified. {out}')
