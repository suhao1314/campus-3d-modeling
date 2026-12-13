"""Reproducible film finishing. Requires FFmpeg with libass, libx264 and lut3d."""
from pathlib import Path
import math,sys,os,subprocess,re,shutil,time,tempfile,json,argparse
folder=Path(__file__).resolve().parent
os.chdir(folder)
ff=os.environ.get('FFMPEG',shutil.which("ffmpeg"))
if not ff:
    try:
        import imageio_ffmpeg
        ff=imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError,RuntimeError) as err:
        raise RuntimeError('Set FFMPEG to a binary with libass, libx264 and lut3d, or use imageio-ffmpeg.') from err
work=folder/'work'
fps=24
duration=600
chapters=[(1,'南门装配'),(25,'校园生长'),(61,'图书馆合拢'),(91,'白模全景'),(121,'雁山日落'),(161,'穿过南门'),(221,'图书馆'),(261,'地质博物馆'),(301,'校友之家'),(341,'新体育馆'),(381,'田径场'),(441,'校园夜景'),(501,'东门'),(541,'回望')]
title='雁山飞行 · 霞光'
source='© OpenStreetMap contributors · https://www.openstreetmap.org/copyright · Mapzen Terrain Tiles / USGS'
notes='桂林理工大学雁山校区 · 三维艺术还原 · 原创配乐《追风》'
targets={'clean':('雁山飞行·霞光_净画面.mp4',1920,1080,'15','4.1'),
         'phone':('雁山飞行·霞光.mp4',1920,1080,'15.7','4.1')}
def execute(args,logfile=None):
    cmd=[str(ff),'-nostdin','-hide_banner','-y','-loglevel','warning']+list(map(str,args))
    if logfile:
        with open(logfile,'w') as stream:
            subprocess.run(cmd,check=True,stderr=stream)
    else:subprocess.run(cmd,check=True)
def compose(start=1,end=600,dims=(1920,1080),titles='雁山飞行.ass',pilot=False):
    W,H=dims
    # Keep the shot time in absolute frames until after the moving map is typeset.
    fx=(f'settb=expr=1/24,setpts=PTS+{start-1},format=gbrp,'
        "lut3d=looks/ivory.cube:enable='lt(t,5)',"
        "lut3d=looks/amber.cube:enable='between(t,5,18.32)',"
        "lut3d=looks/indigo.cube:enable='gte(t,18.33)',"
        "format=rgb24,vignette=angle=PI/7.8:dither=1,format=gbrp,"
        "split[one][two];[two]scale=iw/5:-2:flags=area,format=gbrp,"
        "lutrgb=r='clip((val-165)*1.8,0,234)':g='clip((val-166)*1.69,0,228)':b='clip((val-171)*1.615,0,223)',"
        f"gblur=sigma=9:sigmaV=5:steps=3,scale={W}:{H}:flags=bicubic,format=gbrp[light];"
        "[one][light]blend=all_mode=screen:all_opacity=0.17,exposure=exposure=0.135:enable='between(t,5,5.08)',exposure=exposure=0.069:enable='between(t,5.081,5.1667)',format=gbrp")
    if titles:fx+=f",ass={titles}:fontsdir=fonts"
    if not pilot and end==duration:
        fx+=",fade=t=out:st=24.54167:d=0.41667"
    return fx+',setpts=PTS-STARTPTS,setsar=1'
def convert(w,h):
    return f"scale={w}:{h}:in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1"
def code(kind,threads=5):
    _,w,h,crf,level=targets[kind]
    v=['-c:v','libx264','-preset','medium','-profile:v','high','-level:v',level,
       '-crf',crf,'-threads',str(threads),'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
       '-r','24','-fps_mode','cfr','-g','48','-keyint_min','12','-sc_threshold','35','-video_track_timescale','24000']
    if kind=='phone':v+=['-maxrate','24M','-bufsize','48M']
    return v
def metadata(path,name,dur=600):
    lines=[';FFMETADATA1','title='+name,'comment='+(notes if '净画面' not in name else '桂林理工大学雁山校区 · 三维艺术还原 · 无声净画面'),'copyright='+source]
    for j,(f,key) in enumerate(chapters):
        if f>dur:break
        end=min(chapters[j+1][0]-1 if j+1<len(chapters) else duration,dur)
        lines+=['[CHAPTER]','TIMEBASE=1/24','START='+str(f-1),'END='+str(end),'title='+key]
    path.write_text('\n'.join(lines)+'\n',encoding='utf8')

