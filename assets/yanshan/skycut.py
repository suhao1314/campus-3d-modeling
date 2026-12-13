"""Composite the original RGB sky independently of foreground lighting and grading."""
from pathlib import Path
import subprocess as sp,sys,os,json,shutil,time,hashlib
import finish as f
dst=Path('原图云霞版')
dst.mkdir(exist_ok=True)
movie=dst/'雁山飞行·原图云霞_仅音效.mp4'
plates=Path('work/skyplate')
master=Path('work/skycut')
master.mkdir(exist_ok=True)
src=Path('自然金光版/雁山飞行·自然金光_仅音效.mp4')
ff=[str(f.ff),'-nostdin','-hide_banner','-y','-loglevel','error']
def prepare(pair=False):
    assert hashlib.sha256(Path('Cloudscape.png').read_bytes()).hexdigest()=='1a746b30964940b28d1965a42fa7b00bceb65a6a4ec5cd5491e9a7c96eb140cb'
    sp.run(['clang++','-std=c++17','-O3','skyline.cpp','-o','work/skyline'],check=True)
    sp.run(ff+['-i','Cloudscape.png','-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','work/refsky.rgb'],check=True)
    with open('work/projection.dat','w') as fo:
        for v in json.loads((plates/'angles.json').read_text()):print(*v,file=fo)
    for k in ([120] if pair else range(1,601)):
        if 121<=k<=440:continue
        origin=plates if k>=105 and k<=120 else Path('work/full')
        p=master/f'{k:04d}.png'
        if origin==plates:
            # Standardize RGB across the white-model cut so FFmpeg keeps filter state.
            tmp=master/('clay_'+p.name)
            sp.run(ff+['-i',origin/p.name,'-pix_fmt','rgb24','-frames:v','1','-update','1',tmp],check=True)
            os.replace(tmp,p)
        else:shutil.copyfile(origin/p.name,p)
def plateset(lo,hi):
    with open(master/f'coverage-{lo}.log','w') as log:
        proc=sp.Popen(ff+['-threads','3','-framerate','24','-start_number',str(lo),'-i',str(plates/'%04d.png'),'-frames:v',str(hi-lo+1),'-vf','format=gbrap,lut3d=work/stone.cube,format=rgba','-threads','3','-f','rawvideo','-'],stdout=sp.PIPE)
        comp=sp.Popen(['work/skyline',str(lo),str(hi)],stdin=proc.stdout,stdout=sp.PIPE,stderr=log)
        proc.stdout.close()
        save=sp.Popen(ff+['-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','24','-i','-','-threads','3','-compression_level','1','-start_number',str(lo),str(master/'%04d.png')],stdin=comp.stdout)
        comp.stdout.close()
        status=[p.wait() for p in (save,comp,proc)]
        assert status==[0,0,0],status
    entries=(master/f'coverage-{lo}.log').read_text().splitlines()
    assert len(entries)==hi-lo+1
    print(lo,hi,'max out of bounds',max(int(x.split()[-1]) for x in entries),flush=True)
def compose_frames():
    prepare()
    groups=[(121,160),(161,185),(186,220),(236,260),(275,300),(301,328),(365,380),(381,400),(401,423),(221,235),(261,274),(329,364),(424,440)]
    for a,b in groups:
        t=time.monotonic()
        while not all((plates/f'{k:04d}.png').is_file() for k in range(a,b+1)):
            if time.monotonic()-t>360:raise RuntimeError('missing foreground '+str(a))
            time.sleep(2)
        plateset(a,b)
    for k in range(1,601):assert (master/f'{k:04d}.png').stat().st_size>10000
    shutil.copyfile(master/'0121.png',dst/'第5秒·原图云霞.png')
def export():
    f.notes='桂林理工大学雁山校区 · 原图云霞 · 仅音效'
    meta=f.work/'refchapters.txt'
    f.metadata(meta,'雁山飞行 · 原图云霞')
    # Split off the original ivory and blue hour shots. Apply their existing look only there.
    pre=f.compose(titles='',pilot=True).replace("lut3d=looks/amber.cube:enable='between(t,5,18.32)',","")
    graph=("[0:v]format=gbrp,split[dry][film];[film]"+pre+"[fx];[dry][fx]blend=all_expr='B':enable='lt(t,5)+gte(t,18.33)',format=gbrp,ass=雁山飞行.ass:fontsdir=fonts,fade=t=out:st=24.54167:d=.41667,"+f.convert(1920,1080)+"[v]").replace('d=.41667','d=0.41667')
    args=['-stats','-stats_period','6','-filter_complex_threads','5','-framerate','24','-threads','3','-start_number','1','-i',master/'%04d.png']
    reuse=src.exists()
    args+=['-i',src if reuse else 'work/audio/effects.wav','-i',meta,'-filter_complex',graph,'-map','[v]','-map','1:a:0','-map_metadata','2','-map_chapters','2','-t','25']
    ac=['-c:a','copy'] if reuse else ['-af','volume=5dB','-c:a','aac','-b:a','320k']
    f.execute(args+f.code('clean',6)+ac+['-movflags','+faststart',movie],f.work/'refmain.log')
    print(movie,movie.stat().st_size)
if __name__=='__main__':
    if 'pair' in sys.argv:
        prepare(True)
        plateset(121,121)
    if 'render' in sys.argv:compose_frames()
    if 'finish' in sys.argv:export()
