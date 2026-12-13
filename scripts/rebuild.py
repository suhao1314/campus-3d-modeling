"""Rebuild the teaching scene in a fresh directory. Run from a normal Python."""
import argparse, os, shutil, subprocess as sp, sys, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('stage', choices=['scene','pair','film'])
p.add_argument('folder',type=Path)
p.add_argument('--resume',action='store_true',help='continue unchanged local job only')
args=p.parse_args()
dst=args.folder.resolve()
src=Path(__file__).resolve().parents[1]/'assets'/'yanshan'
if src.parent.parent in dst.parents or sys.flags.optimize:
    p.error('Choose an output outside the skill, and run Python without -O')
bl=shutil.which(os.environ.get('BLENDER','blender'))
ff=shutil.which(os.environ.get('FFMPEG','ffmpeg'))
if not bl:p.error('Set BLENDER to the executable')
if args.stage!='scene':
    if not ff or not shutil.which('clang++'):p.error('Need FFMPEG and clang++ on PATH or set FFMPEG')
    filters=sp.check_output([ff,'-hide_banner','-filters'],text=True)
    for name in ('lut3d','ass','exposure'):
        if ' '+name+' ' not in filters:p.error('Missing FFmpeg filter '+name)
def signature(root):
    h=hashlib.sha256()
    for file in sorted(src.rglob('*')):
        if file.is_file() and not file.name.startswith('.') and '__pycache__' not in file.parts:
            rel=file.relative_to(src)
            h.update(str(rel).encode())
            h.update((root/rel).read_bytes())
    return h.hexdigest()
key=signature(src)
if not args.resume:
    if dst.exists():p.error('Output exists. Choose a new folder or --resume an unchanged build.')
    shutil.copytree(src,dst)
    (dst/'source.sha256').write_text(key)
elif (dst/'source.sha256').read_text()!=key or signature(dst)!=key:
    p.error('Source changed. Rebuild in a new directory.')
os.chdir(dst)
def run(*cmd):
    print(*cmd,flush=True)
    sp.run(cmd,check=True)
def blender(file,script,*tail):
    run(bl,'-b',file,'--python-exit-code','1','-P',script+'.py','--',*tail)
py=sys.executable
scene='雁山飞行·霞光_可编辑.blend'
if not Path('built.ok').exists():
    run(py,'score.py')
    blender('--factory-startup','campus','save')
    blender('霞光.blend','pack')
    run(py,'lettering.py')
    Path('built.ok').write_text(hashlib.sha256(Path(scene).read_bytes()).hexdigest())
if Path('built.ok').read_text()!=hashlib.sha256(Path(scene).read_bytes()).hexdigest():
    p.error('Scene was edited. Use a fresh project for a new build.')
blender(scene,'verify_scene')
if args.stage=='scene':sys.exit()
blender(scene,'sky_pass','skyplate','120-121' if args.stage=='pair' else '105-440')
if args.stage=='film':
    blender(scene,'render','full','1-104','441-600')
    run(py,'skycut.py','render','finish')
else:run(py,'skycut.py','pair')
raw=Path('work/skycut')
ref=np.asarray(Image.open('Cloudscape.png').convert('RGB'))
image=np.asarray(Image.open(raw/'0121.png').convert('RGB'))
mask=np.asarray(Image.open('work/skyplate/0121.png'))[:,:,3]
assert not mask[:625].any() and np.array_equal(ref[16:641,104:2024],image[:625])
assert mask[680:].mean()>30 and Image.open(raw/'0120.png').size==(1920,1080)
entries=[line.split() for log in raw.glob('coverage-*.log') for line in log.read_text().splitlines()]
assert sorted(int(row[0]) for row in entries)==list(range(121,441 if args.stage=='film' else 122))
assert not any(int(row[-1]) for row in entries)
print('PASS: sky matches 1920 x 625, zero exposed borders',raw.resolve())
if args.stage=='film':
    mp4=next(Path('原图云霞版').glob('*仅音效.mp4'))
    samples=sp.check_output([ff,'-v','error','-xerror','-i',str(mp4),'-vf','scale=160:90','-f','rawvideo','-pix_fmt','rgb24','-'])
    frames=np.frombuffer(samples,np.uint8).reshape(600,90,160,3).astype(float)
    assert np.abs(np.diff(frames[117:123],axis=0)).mean(axis=(1,2,3)).argmax()==2
    run(ff,'-v','error','-xerror','-i',str(mp4),'-map','0:a:0','-f','null','-')
    print('PASS: 600 frames, cut at 120, audio decodes',mp4.resolve())
