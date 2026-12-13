"""Animated two-language titles and projected map labels, for libass."""
from pathlib import Path
import math,json
from math import sin,cos,pi,hypot
FOLDER=Path(__file__).parent
screen=json.loads((FOLDER/'screen.json').read_text())
geo=json.loads((FOLDER/'geography.json').read_text())
rows=geo['site_order']
sites=geo['sites']
assert len(rows)==7
titles=[('南门','SOUTH GATE',161,194),('图书馆','LIBRARY',215,259),
        ('地质博物馆','GEOLOGICAL MUSEUM',261,300),('校友之家','ALUMNI HOUSE',301,340),
        ('新体育馆','INDOOR ARENA',341,380),('田径场','ATHLETICS TRACK',401,439),
        ('东门','EAST GATE',501,541)]
assert [v[0] for v in titles]==[sites[k]['name'] for k in rows]
head="""[Script Info]
Title: 雁山飞行 · 桂林理工大学
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
LayoutResX: 1920
LayoutResY: 1080
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cinema,Yanshan Serif,40,&H00FFFFFF,&H00FFFFFF,&H00100C09,&H8F17120A,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ink='0C181F'
gold='FFD48B'
ivory='FFFBED'
light='F9FAF3'
rust='BC4134'
muted='C9CECA'
brush='Yanshan Brush'
serif='Yanshan Serif'
events=[]
def clock(f):
    v=max(0,int((f-1)*100/24)-1)
    return f'0:{v//6000:02}:{v//100%60:02}.{v%100:02}'
def bgr(color):
    return color[4:]+color[2:4]+color[:2]
def tags(rgb,opacity=1,blur=0):
    a=round((1-min(1,max(0,opacity)))*255)
    return rf'\1c&H{bgr(rgb)}&\1a&H{a:02X}&\blur{blur:.2f}\bord0\shad0'
def put(start,end,text,z=1):
    if start>=end:return
    events.append(f'Dialogue: {z},{clock(start)},{clock(end)},Cinema,,0,0,0,,{text}\n')
def position(x,y,rise):
    if rise:
        return rf'\move({x:.3f},{y+rise:.3f},{x:.3f},{y:.3f},0,382)'
    return rf'\pos({x:.3f},{y:.3f})'
def text(start,end,s,x,y,fs,rgb=ivory,font=serif,align=4,fade=(0,0),spacing=0,shadow=False,opac=1,rise=0,z=5):
    extra=rf'\fad({fade[0]},{fade[1]})' if sum(fade) else ''
    common=rf'\an{align}{position(x,y,rise)}\fn{font}\fs{fs}\fsp{spacing}'
    if shadow:
        ss=rf'\an{align}{position(x+1.3,y+3.1,rise)}\fn{font}\fs{fs}\fsp{spacing}'
        put(start,end,'{'+ss+tags('07141F',.83*opac,4.52)+extra+'}'+s,z-1)
    put(start,end,'{'+common+tags(rgb,opac)+extra+'}'+s,z)
def shape(a,b,pts,color,alpha=1,z=1,blur=0,fade=(0,0),roundness=0):
    X,Y=map(min,zip(*pts))
    poly='m '+' l '.join([f'{round((pts[0][0]-X)*8)} {round((pts[0][1]-Y)*8)}',' '.join(f'{round((x-X)*8)} {round((y-Y)*8)}' for x,y in pts[1:])])
    extra=rf'\fad({fade[0]},{fade[1]})' if sum(fade) else ''
    put(a,b,'{'+rf'\an7\pos({X:.3f},{Y:.3f})'+tags(color,alpha,blur)+extra+r'\p4}'+poly+r'{\p0}',z)
def box(a,b,x,y,w,h,color,alpha=1,z=1,blur=0,fade=(0,0),radius=0):
    if radius>0:
        pts=[]
        for j,(cx,cy) in enumerate([(x+w-radius,y+h-radius),(x+radius,y+h-radius),(x+radius,y+radius),(x+w-radius,y+radius)]):
            for i in range(6):
                t=(j+i/5)*pi*.5
                pts.append((cx+cos(t)*radius,cy+sin(t)*radius))
    else:pts=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
    shape(a,b,pts,color,alpha,z,blur,fade)
def line(a,b,p,q,thick,color,opacity=1,z=1,blur=0,fade=(0,0)):
    x,y=p
    u,v=q
    f=thick*.5/max(.01,hypot(x-u,y-v))
    dx,dy=(v-y)*f,(x-u)*f
    shape(a,b,[(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)],color,opacity,z,blur,fade)
def disc(a,b,x,y,r,color,opacity=1,z=1,blur=0):
    shape(a,b,[(x+r*cos(j*pi/10),y+r*sin(j*pi/10)) for j in range(20)],color,opacity,z,blur)
def soften(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
def seal(a,b,x,y,h=60,fade=(300,367)):
    w=h*.57
    box(a,b,x,y,w,h,rust,.967,6,0,fade,4)
    for j,c in enumerate('雁山'):
        text(a,b,c,x+w/2,y+h*(.286+.425*j),round(.489*h),ivory,brush,5,fade,0,False,1,0,8)
    for s in (-1,1):
        a0=x+w*.5+s*(w*.5-2.61)
        yy=y+h*.5+s*(h*.5-2.82)
        line(a,b,(a0,y+2.8),(a0,y+h-2.8),.75,ivory,.751,7,0,fade)
        line(a,b,(x+2.7,yy),(x+w-2.7,yy),.75,ivory,.751,7,0,fade)
def lower_third(a,b,name,secondary,number=None):
    if number is not None:
        size=105
        x=101
        w=90*len(name)
        box(a,b,-96,819,392+w*.744,328,'040D17',.65,0,85,(263,316),92)
        text(a,b,f'{number:02}',x+1,846,34,gold,serif,4,(208,272),.8,True,1,5)
        line(a,b,(158,847),(215,847),1.75,gold,.97,2,0,(257,221))
        text(a+1,b,secondary,235,847,24,light,serif,4,(269,271),3.49,True,1,5)
        text(a+1,b,name,x-2,932,size,ivory,brush,4,(273,238),3.07,True,1,14)
    else:
        x=95
        box(a,b,-69,783,846,391,'020E16',.71,0,97,(315,324),118)
        text(a+1,b,name,x,884,131,ivory,brush,4,(410,325),1.94,True,1,20)
        line(a+1,b,(x+9,981),(x+85,981),2.16,gold,.981,2,0,(380,330))
        text(a+4,b,secondary,x+106,980,33,gold,serif,4,(365,330),7.2,True,1,8)
        text(a+5,b,'YANSHAN CAMPUS',x+315,980,22,light,serif,4,(380,330),4.09,True,1,6)
def station_titles():
    lower_third(25,60,'桂林理工大学','雁山校区')
    for num,(name,subtitle,begin,end) in enumerate(titles,1):
        lower_third(begin,end,name,subtitle,num)
    # The upper centre of the receding road is left clear until the name stone has been seen.
    a,b=554,600
    box(a,b,423,34,1052,219,'051320',.46,0,91,(577,460),63)
    text(a,b,'桂林理工大学',945,126,104,ivory,brush,5,(497,390),6.2,True,1,16)
    seal(a+5,b,1258,92,68,(369,398))
    text(a+5,b,'GUILIN UNIVERSITY OF TECHNOLOGY',958,202,22,light,serif,5,(320,352),4.75,True,1,9)
def map_title():
    a,b=441,500
    box(a,b,-72,-40,686,275,'04121C',.495,0,89,(464,358),72)
    text(a,b,'雁山校区',97,119,88,ivory,brush,4,(388,314),4,True,1,13)
    line(a,b,(105,184),(153,184),1.92,gold,.966,2,0,(260,230))
    text(a+2,b,'YANSHAN CAMPUS',173,184,22,gold,serif,4,(418,314),3.87,True,1,8)
    a=442
    box(a,b,1077,972,935,146,'05101C',.696,0,51,(304,294))
    text(a,b,'© OpenStreetMap contributors   ·   openstreetmap.org/copyright',1844,1027,23,light,serif,6,(347,305),.4,True,.99)
    text(542,600,'3D   /   雁山校区       ·       © OpenStreetMap contributors   /   openstreetmap.org/copyright       ·       Mapzen Terrain Tiles   /   USGS',960,1023,21,light,serif,5,(430,361),.26,True,.95)
def movement(f,p1,p2,kind,fac,opacity):
    if fac<=0:return
    a,b=f,f+1
    x,y=p1
    u,v=p2
    bend=[-9,88,-22,-71,-17,-116][kind]
    prev=(x,y)
    N=20 if kind in (0,5) else 12
    for j in range(1,N+1):
        t=min(fac,j/N)
        curr=(x+(u-x)*t,y+(v-y)*t+4*bend*(1-t)*t)
        if j==1 or j%3!=0:
            line(a,b,prev,curr,2.4,gold,.811*opacity,1,.28)
        prev=curr
        if t>=fac:break
    if fac<1:
        disc(a,b,*prev,6,'FFF2C0',opacity,3,1.8)
def callout(f,i,anchor,amount):
    a,b=f,f+1
    xx,yy=anchor
    dx,dy=[(-88,-68),(-53,91),(111,64),(9,-109),(-125,61),(-68,-81),(109,-86)][i]
    title=titles[i][0]
    width=67+32*len(title)
    x=max(68+width/2,min(1854-width/2,xx+dx))
    y=yy+dy+(1-amount)*11
    line(a,b,(xx,yy),(x,y),1.53,'FFEDD3',amount*.974,2)
    disc(a,b,xx,yy,12.6,'FFA93A',amount*.58,2,5.75)
    disc(a,b,xx,yy,6.85,'FFF5DB',amount,3)
    disc(a,b,xx,yy,3.8,'EC9533',amount,4)
    box(a,b,x-width/2-3,y-28,width+6,63,'000510',amount*.635,3,6,radius=10)
    box(a,b,x-width/2,y-26,width,52,'09202B',amount*.972,4,.065,radius=8)
    text(a,b,f'{i+1:02}',x-width/2+12.6,y-.7,25,gold,serif,4,spacing=.3,opac=amount,z=6)
    text(a,b,title,x-width/2+50.5,y-.56,38,light,serif,4,spacing=1.2,opac=amount,z=6)
    return (x-width/2,y-26,x+width/2,y+26)
def map_animation():
    moments=[442,446,450,454,458,462,466]
    areas=[]
    for f in range(441,501):
        coords=[screen[str(f)][k] for k in rows]
        opacity=soften((501-f)/9)
        boxes=[]
        for i,p in enumerate(coords):
            scale=soften((f-moments[i]+1)/4)*opacity
            if i:
                movement(f,coords[i-1],p,i-1,soften((f-moments[i-1]-1)/(moments[i]-moments[i-1])),opacity)
            if scale>.009:
                rect=callout(f,i,p,scale)
                left,top,right,bot=rect
                assert left>=40 and right<1890 and top>40 and bot<1021,(i,f,rect)
                for other in boxes:
                    m,n,r,b=other
                    assert right<m or left>r or top>b or bot<n,(i,f,rect,other)
                boxes.append(rect)
        areas.append(len(boxes))
    assert areas.count(7)>=23
    print('Map labels verified, all seven visible for',areas.count(7),'frames')
def export(file):
    (FOLDER/file).write_text(head+''.join(events),encoding='utf-8')
if __name__=='__main__':
    station_titles()
    map_title()
    map_animation()
    export('雁山飞行.ass')
    events.clear()
    text(542,600,'© OpenStreetMap contributors   /   openstreetmap.org/copyright       ·       Mapzen Terrain Tiles   /   USGS',960,1022,22,light,serif,5,(370,327),.39,True)
    export('来源署名.ass')
