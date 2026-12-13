"""Photo-guided geometry for Yanshan's cultural centre, arena and track."""
import bpy
import detail
import math, random
from math import sin,cos,pi,tau
from mathutils import Vector
from pathlib import Path
from landmarks_core import LandmarkMesh as Mesh

def letter(collection, origin, rotation, palette, title, center, width, material):
    font=bpy.data.fonts.get("雁山 · 题字")
    if font is None:
        font=bpy.data.fonts.load(str(Path(__file__).parent/'work/hero.ttf'))
        font.name="雁山 · 题字"
        font.pack()
    if title.isascii():
        font=bpy.data.fonts.get('雁山 · 西文') or bpy.data.fonts.load(str(Path(__file__).parent/'fonts/YanshanSerif.ttf'))
        font.name='雁山 · 西文'
        if not font.packed_file:font.pack()
    curve=bpy.data.curves.new(title,'FONT')
    curve.font=font
    curve.body=title
    curve.align_x=curve.align_y='CENTER'
    curve.space_character=1.28
    curve.extrude=.023
    curve.bevel_depth=.003
    curve.materials.append(palette[material])
    obj=bpy.data.objects.new(title,curve)
    collection.objects.link(obj)
    obj.rotation_euler=(pi*.5,0,rotation)
    x,y,z=center
    obj.location=(origin[0]+x*cos(rotation)-y*sin(rotation),origin[1]+x*sin(rotation)+y*cos(rotation),origin[2]+z)
    bpy.context.view_layer.update()
    w=max(v[0] for v in obj.bound_box)-min(v[0] for v in obj.bound_box)
    obj.scale=(width/max(w,.01),)*3
    return obj

def garden(m,x,y,z,w,d):
    m.box(x,y,z,w,d,.38,'stone')
    m.box(x,y,z+.38,w-.22,d-.22,.48,'hedge')
    m.box(x,y,z+.86,w-.4,d-.34,.06,'leaf2')

def canopy():
    # White tilted pods, the cantilever and room divisions use photographs 28–62.
    rng=random.Random(434)
    base=Mesh()
    base.box(0,0,-.02,40,29,.92,'paving')
    base.box(0,1,.9,28,17,3.8,'slate')
    for j in range(10):
        base.box(-6.4,-20.4+j*.61,0,13,.64,.04+.091*(j+1),'concrete')
        base.box(-6.4,-20.39+j*.61,.04+.091*(j+1),13,.052,.03,'white')
    for j in range(3):
        garden(base,6.6,-19.2+j*1.67,.04+j*.24,11.8,1.29)
    garden(base,-18.8,1,.93,1.3,18)
    garden(base,18.75,8.56,.928,1.21,6.03)
    for x in range(-19,20):
        base.box(x,-11,.903,.012,6.7,.007,'stone')
    for i in range(7):
        base.box(0,-14.5+i,.903,40,.016,.006,'stone')
    for i in range(19):
        x=-9.85+i*1.26
        base.box(x,-7.56,1.05,1.195,.12,3.45,'foyer' if i in (0,1,2,6,7,8,9,10,11,12,16,17) else 'prism')
        base.box(x-.61,-7.67,1,.063,.17,3.57,'metal')
        base.box(x,-7.64,3.86,1.28,.14,.08,'dark')
    base.box(-1.6,-7.74,.94,4,.34,.075,'wood')
    for x in (-3.82,-1.62,.55):
        base.box(x,-7.83,1,.118,.24,3.4,'dark')
    for x in (-12,10.2):
        base.box(x,-7.84,.93,2.1,1.15,3.75,'stone')
    wing=Mesh()
    wing.box(2,-8.25,4.52,35,8.35,.39,'wood')
    wing.box(2,-12.43,4.69,35.04,.12,.17,'brass')
    wing.box(2,-12.51,4.66,35,.039,.078,'rim')
    for j in range(13):
        wing.box(-14.53+2.7*j,-11.88,4.37,1.47,.112,.088,'light')
    for i in range(42):
        wing.box(-14.76+.809*i,-9.41,4.45,.05,5.49,.07,'metal')
    for x in [-9.2,-4.5,5.5,10.9]:
        wing.cylinder(x,-10.07,.91,.20,3.64,'wood')
    wing.beam((15.2,-11.46,.92),(19.06,-11.46,4.61),.38,'wood')
    wing.beam((15.2,-11.46,.92),(15.2,-11.46,4.61),.22,'dark')
    shell=Mesh()
    shell.box(0,1,4.74,30,17.4,4.37,'prism')
    for i in range(-4,1):
        shell.box(-.25+i*1.41,-7.782,5.09,1.321,.05,3.83,'foyer')
    for h in [5.45,7.61,8.17]:
        shell.box(-3.13,-7.841,h,7.8,.044,.061,'metal')
    for x in range(-14,15,2):
        shell.box(x,-7.76,4.74,.068,.13,4.3,'metal')
    shell.box(0,1,9.12,30.5,17.7,.34,'wood')
    shell.box(0,1,9.44,27,15,.19,'roof')
    def volume(x,w,south,north,heel,top,tilt,skew,basez,foot):
        # Three horizontal contours allow the shell to fold at the upper windows.
        levels=[]
        for z,spread,offset in [(basez,w*.5+foot,heel),(4.94,w*.5,0),(top,w*.5-.19,tilt)]:
            levels.append([(x-spread+offset,south,z),(x+spread+offset,south,z+skew*(z==top)),
                           (x+spread+offset,north,z+skew*(z==top)),(x-spread+offset,north,z)])
        for k in range(2):
            for j in range(4):
                a,b=j,(j+1)%4
                shell.face([levels[k][a],levels[k][b],levels[k+1][b],levels[k+1][a]],'contours')
        shell.face(levels[-1],'plaster')
        for a,b in zip(levels[-1],levels[-1][1:]+levels[-1][:1]):
            shell.beam(a,b,.125,'cream')
    volume(-12.4,8,-9.1,9.7,.78,11.25,.84,-1.36,.91,-.9)
    volume(5.2,9.5,-8.9,10.4,.15,10.81,-.44,-.15,4.87,-.25)
    volume(11.9,4.7,-8.52,9.6,.1,8.97,.2,.08,4.85,-.35)
    volume(-.1,6.3,2,10.7,.1,9.62,.1,.59,4.3,-.17)
    volume(11.6,4.1,-3.3,10.3,1.1,7.44,.21,1.05,.93,-.62)
    for x,y,z,w,d in [(11,1,9.16,2.9,4),(-11,1,10.84,4.5,12),(4.18,-.4,10.84,5.75,10)]:
        shell.box(x,y,z,w,d,.09,'roof')
        for j in range(3):
            shell.box(x-.95+.94*j,y+.7,z+.11,.81,1.35,.44,'cream')
            shell.cylinder(x-.95+.94*j,y+.7,z+.56,.29,.03,'metal')
    def pentagon(y,pts,split):
        corners=[(x,y,z) for x,z in pts]
        shell.face(corners,'cyan' if split else 'glass')
        for i,k in enumerate(corners):
            shell.beam(k,corners[(i+1)%len(corners)],.113,'metal')
        mx=(min(p[0] for p in pts)+max(p[0] for p in pts))*.5
        shell.beam((mx,y-.034,max(p[1] for p in pts)),(mx,y-.034,min(p[1] for p in pts)),.051,'dark')
    pentagon(-9.13,[(-13.8,6.37),(-11.25,6.37),(-11.07,8.63),(-13.65,8.96)],False)
    pentagon(-8.94,[(1.56,5.57),(2.99,5.57),(4.39,7.04),(4.39,9.48),(1.2,9.58)],True)
    pentagon(-8.94,[(6.36,6.75),(8.85,5.72),(8.94,9.59),(6.4,9.65)],False)
    for x1,x2 in [(1.48,4.38),(6.36,8.88)]:
        shell.beam((x1,-9,7.52),(x2,-9,7.52),.06,'metal')
    # The side door and two separate wall planes are constrained by photos 56–62.
    for x,y,z,w,d,h in [(-16.41,-4.2,5.2,.19,2.7,3.8),(-16.41,3,5.5,.19,2.54,2.71)]:
        shell.box(x,y,z,w,d,h,'glass')
    for ya,yb,x,top in [(-8.39,-1.03,15.08,9.52),(1.2,9.86,15.93,10.46)]:
        shell.box(x-1.42,(ya+yb)/2,.93,2.92,yb-ya,top-.93,'contours')
    for y,z,w,h in [(-6.43,5.9,2.39,2.6),(-3.56,2.96,2.96,.97),(7.7,7.33,2.45,.924),(5.31,3.17,2.7,1.18)]:
        x=15.16 if y<0 else 16.02
        shell.box(x,y,z,.139,w,h,'prism')
        for s in [-1,1]:
            shell.box(x+.081,y+s*w*.5,z,.063,.071,h,'dark')
            shell.box(x+.081,y,z+.5*(s+1)*h,.063,w,.073,'dark')
        shell.box(x+.077,y,z,.067,.067,h,'metal')
    panel=[(16.021,1.79,5.99),(16.021,2.88,5.99),(16.021,3.72,7.06),(16.021,3.72,9.24),(16.021,1.79,9.43)]
    shell.face(panel,'cyan')
    for i,k in enumerate(panel):shell.beam(k,panel[i-1],.094,'dark')
    for z in [7.03,8.24]:shell.box(16.047,2.75,z,.102,1.91,.068,'metal')
    shell.box(16.047,2.77,6,.102,.056,3.3,'metal')
    shell.box(14.5,.04,.94,1.7,2.29,7.46,'lowglass')
    for z in [4.45,8.27]:
        shell.box(15.39,.06,z,2.21,3.16,.233,'wood')
        shell.box(16.41,.06,z+.05,.17,3.38,.22,'wood')
        shell.box(16.421,.06,z,.09,2.6,.062,'rim')
    for y in [-.97,.91]:
        shell.box(15.403,y,.93,.153,.104,3.49,'metal')
    shell.box(15.391,.02,.94,.114,1.76,3.44,'prism')
    shell.box(15.47,.05,1.14,.11,.08,3.11,'dark')
    for i in range(9):
        x=15.98+i*.369
        base.box(x,.02,.083,.383,3.14,.83-.09*i,'concrete')
    for y in (-2.88,3.14):
        base.box(17.91,y,.081,2.4,.74,.72,'stone')
        for j in range(8):
            base.cylinder(16.91+j*.29,y,.77,.247,.51+rng.random()*.22,'hedge',8)
    for x in (-12,-8.5,.1,6,9.5,12):
        shell.box(x,10.84,5.7,1.92,.17,2.53,'glass')
    # Tall glazing in the recessed upper passage, separate door frames below.
    for y in [-9.164,-8.29]:
        shell.box(-3.28,y,5.46,7.92,.057,.068,'steel')
        for j in range(23):shell.box(-7.12+.343*j,y,4.78,.036,.041,.682,'metal')
    for x in (-7.16,-2.96,2.44,6.4,9.4):
        base.box(x,-7.923,1.004,.057,.099,3.36,'dark')
    for i in range(22):
        base.box(-12.61+i*.593,-17.07,.037,.018,6.37,.061,'slate')
    detail.alumni(base,shell)
    for m in [base,wing,shell]:
        m.vertices=[(x*.9375,y*.95,z) for x,y,z in m.vertices]
    return [('花园与玻璃门廊',base),('斜撑与檐口',wing),('折面白墙与地形纹',shell)],[
        ('文化活动中心',(-7.5,-11.99,5.23),6.37,'sign'),('校友之家',(6.02,-19.063,1.359),4.81,'sign'),('Alumni House',(6.02,-19.07,1.976),3.49,'white')]

def arena():
    base=Mesh()
    # Long sides align with the campus perimeter, grand stair on short elevation.
    base.box(0,0,0,86,158,.20,'paving')
    base.box(0,3,.18,71,128,5.27,'concrete')
    base.box(0,3,5.44,74,128,.75,'plaster')
    base.box(0,2,6.17,69,125,5.06,'glass')
    for i in range(45):
        x=-33+i*1.5
        base.box(x,-60.65,6.27,.079,.13,4.9,'metal')
        if i%5!=3:
            base.box(x+.74,-60.59,6.65,1.39,.11,3.67,'warmglass' if i%4!=3 else 'glass')
        if i%4==0:
            base.box(x,-61.04,1.6,1.76,.14,2.13,'glass')
    for z in [6.36,8,9.6,10.94]:
        base.box(0,-60.81,z,68,.108,.107,'dark')
    for a in [-1,1]:
        for j in range(38):
            y=j*3.27-58
            base.box(a*34.54,y,6.17,.25,.13,4.93,'metal')
            if j%2==0:
                base.box(a*35.57,y,1.28,.15,1.32,2.21,'glass')
            base.box(a*36.46,y,5.35,.26,.24,1.29,'metal')
        for z in [5,6.49,8.6,10.36]:
            base.box(a*34.68,2,z,.17,124,.12,'metal')
        base.box(a*36.63,2,6.53,.158,125,.126,'rim')
        for j in range(38):
            base.box(a*34.698,-58.72+j*3.27,6.91,.158,2.01,2.34,'opal' if (j//4)%2==0 else 'warmglass')
        for j in range(3):
            base.box(a*34.921,2,7.28+j*1.22,.12,124,.067,'metal')
    stair=Mesh()
    for i in range(36):
        y=-82.26+.54*i+int(i/12)*1.01
        z=.032+.17*i
        stair.box(0,y,-.02,36,.57,z,'paving')
        if i in (11,23):
            stair.box(0,y+.751,-.02,36,1.08,z,'paving')
        for x in [-17.2,-6.03,6.03,17.2]:
            stair.box(x,y,z,.98,.69,.38,'concrete')
        if i%3==0:
            stair.box(0,y-.28,z-.09,33.6,.049,.043,'warm')
    for x in (-17.32,-5.95,5.95,17.32):
        stair.beam((x,-82,.71),(x,-60.4,6.71),.37,'cream')
        stair.beam((x,-82,1.27),(x,-60.4,7.31),.067,'metal')
        for j in range(15):
            stair.beam((x,-82+j*1.5,.71+j*.413),(x,-82+j*1.5,1.27+j*.413),.064,'metal')
    for a in [-1,1]:
        stair.box(a*25.55,-63,5.1,17,5.48,1.01,'plaster')
        for x in [20,26,32]:
            for dx in [-2.4,2.4]:
                stair.beam((a*x,-64,.1),(a*(x+dx),-64,5.76),.67,'plaster')
        # Paired narrow planters border the centre flight in photograph #130.
        # The hedges follow the rake, rather than three independent beds on the treads.
        plants=random.Random(1650+a)
        for j in range(35):
            t=j/34
            y=-82.22+t*21.37
            z=.56+t*6.11
            stair.box(a*6.15,y,z-.714,2.35,.642,.74,'stone')
            stair.box(a*6.15,y,z,2.08,.658,.085,'soil')
            for dx in (-1.077,1.077):
                stair.box(a*6.15+dx,y,z-.038,.17,.673,.228,'cream')
        for j in range(7):
            t=(j+.61)/7.6
            y=-82.22+t*21.37
            z=.578+t*6.11
            stair.cylinder(a*6.15,y,z,.105,.3,'bark',8)
            detail.bush(stair,a*6.15,y,z+.12,.941,1.26,plants)
            for k in range(7):
                t0=tau*k/7
                detail.bush(stair,a*6.15+.61*cos(t0),y+.61*sin(t0),z+.235,.397,.794,plants)
        stair.box(a*4.86,-61.01,6.17,.77,.97,4.82,'alloy')
    # Recessed double doors and a slim canopy below the silver folds.
    for i in range(-2,3):
        base.box(i*1.52,-61.113,6.19,1.515,.187,2.991,'lowglass')
        base.box(i*1.52+.744,-61.226,6.19,.068,.078,3.04,'plaster')
        base.box(i*1.52-.706,-61.226,6.19,.064,.071,3.04,'plaster')
        base.box(i*1.52+.37,-61.274,7.165,.045,.093,.691,'brass')
    base.box(0,-61.27,9.21,7.92,.17,.19,'cream')
    base.box(0,-62.87,10.06,9.42,3.89,.209,'metal')
    base.box(0,-64.8,10.034,9.5,.148,.098,'rim')
    base.box(0,-80.96,0,86,17.55,.087,'paving')
    shell=Mesh()
    # Projecting faceted aluminium curtain with bilateral strips of indented glazing.
    contour=[(-34.8,-60.94,10.8),(34.8,-60.94,10.8),(34.8,66,10.8),(-34.8,66,10.8)]
    def band(z,e):
        return [(x+math.copysign(e,x),y+math.copysign(e,y),z) for x,y,_ in contour]
    def getstrip(i,d,r):
        return [(Vector(l[i])*(1-d)+Vector(l[(i+1)%4])*d) for l in r]
    rings=[band(10.73,0),band(14.71,1.64),band(20.93,0),band(22,0)]
    for i in range(4):
        count=48 if i%2==0 else 86
        for j in range(count):
            frac=(j+.5)/count
            gap=(j%3==1 and (.14<frac<.43 or .57<frac<.86)) if i%2 else (j in [12,15,18,21,26,29,32,35])
            left=getstrip(i,j/count,rings)
            right=getstrip(i,(j+1)/count,rings)
            for k in range(3):
                mat='glass' if gap or k==2 else 'alloy'
                shell.face([left[k],right[k],right[k+1],left[k+1]],mat)
                shell.beam(left[k],left[k+1],.046,'metal')
                if gap or k==2:
                    shell.beam(left[k],left[k+1],.157,'metal')
                if gap and k<2:
                    shell.beam(right[k],right[k+1],.17,'metal')
            if (j%3==0 and i%2) or (i%2==0 and j%2==0):
                shell.beam(left[3],right[3],.09,'warm')
        for z in [11.97,13.43,14.7,16.3,17.8,19.36,20.82]:
            e=(z-10.73)*.412 if z<14.71 else (20.93-z)*.264
            ring=band(z,e+.015)
            shell.beam(ring[i],ring[(i+1)%4],.037,'stone')
    roof=Mesh()
    roof.box(0,2.4,21.82,82,141,3.62,'alloy')
    roof.box(0,2.4,21.77,82.08,141.09,.17,'slate')
    roof.box(0,2.4,25.41,82.35,141.31,.24,'plaster')
    roof.box(0,2.4,25.63,80.8,139.88,.27,'roof')
    for sgn in [-1,1]:
        roof.face([(0,-64,28),(sgn*37,-64,25.93),(sgn*37,68,25.93),(0,68,28)],'alloy')
        roof.face([(0,-64,28),(sgn*37,-64,25.91),(0,-64,25.91)],'stone')
        for i in range(1,35):
            x=sgn*i*1.03
            roof.box(x,2,28-abs(x)*.0559,.073,132,.084,'concrete')
        for i in range(10):
            roof.box(sgn*23.87,i*12-52,26.8,6.2,2.3,.28,'glass')
        for j in range(48):
            roof.box(sgn*41.021,-67.56+j*2.95,21.97,.047,.045,3.53,'stone')
        roof.box(sgn*40.85,2.4,21.72,.121,140,.105,'lit')
    for j in range(42):
        roof.box(-40+j*1.95,-68.12,21.84,.04,.05,3.53,'stone')
    roof.box(0,-68.12,21.81,81.97,.079,.136,'rim')
    for sign in (-1,1):
        roof.box(sign*41.18,2.4,25.39,.246,141.55,.141,'beacon')
        roof.box(0,2.4+sign*70.64,25.39,82.48,.186,.141,'beacon')
        for j in range(47):
            roof.box(sign*39.2,-65.7+j*2.92,21.57,.79,.52,.181,'light')
        for j in range(10):
            roof.box(sign*23.87,j*12-52,27.095,5.9,1.99,.107,'opal')
    for j in range(34):
        roof.box(-37+j*2.27,-66.73,21.603,1.0,.48,.21,'light')
    # Terracotta rear training block.
    annex=Mesh()
    annex.box(-2,56,.1,71,28,17.4,'slate')
    for j in range(4):
        z=3.24*j+3.06
        annex.box(-2,70.12,z,70,.34,1.73,'glass')
        annex.box(-2,70.3,z+1.73,71,.65,1.47,'terracotta')
        for a in [-1,1]:
            annex.box(-2+a*35.76,51,z,.25,36,1.9,'glass')
            annex.box(-2+a*36,51,z+1.75,1,36,1.55,'terracotta')
    return [('玻璃基座',base),('V形支撑与大台阶',stair),('银色折面',shell),('训练楼',annex),('悬挑屋盖',roof)],[('体育馆',(0,-68.21,23.68),15.88,'gold')]


def athletics():
    base=Mesh()
    lane=Mesh()
    def stadium_edge(r):
        right=[(r*cos(t*pi/48),42.2+r*sin(t*pi/48)) for t in range(49)]
        left=[(-r*cos(t*pi/48),-42.2-r*sin(t*pi/48)) for t in range(49)]
        return right+left
    def trackstripe(r,wd,z):
        a,b=stadium_edge(r),stadium_edge(r+wd)
        for i in range(len(a)):
            j=(i+1)%len(a)
            lane.face([(*a[i],z),(*b[i],z),(*b[j],z),(*a[j],z)],'white')
    base.box(0,0,.03,104,181,.09,'border')
    base.extrusion(stadium_edge(46.43),.12,.17,'running')
    base.extrusion(stadium_edge(36.53),.17,.205,'turf')
    base.box(0,0,.205,71,107,.045,'turf')
    for j in range(12):
        base.box(0,-48.125+j*8.75,.248,68,8.739,.008,'grassA' if j%2 else 'grassB')
    for j in range(9):
        trackstripe(36.55+j*1.223,.084,.196)
    for sign in (-1,1):
        for j in (-1,1):
            lane.box(41.55*sign,42.15*j,.204,9.87,.14,.012,'white')
            for i in range(8):
                lane.box(sign*(37.12+1.22*i),j*(41-i*.72),.2,1.21,.12,.014,'white')
    for j in (-1,1):
        lane.box(0,j*52.5,.257,68,.139,.014,'white')
        lane.box(j*34,0,.257,.139,105,.014,'white')
        lane.cylinder(0,j*41.5,.264,.217,.015,'white')
        for d,w in [(16.5,40.32),(5.5,18.3)]:
            lane.box(0,j*(52.5-d),.257,w,.14,.015,'white')
            for k in (-1,1):
                lane.box(k*w/2,j*(52.5-d/2),.257,.14,d,.018,'white')
        for k in (-1,1):
            lane.beam((k*3.66,j*52.5,.26),(k*3.66,j*52.5,2.7),.135,'white')
            lane.beam((k*3.66,j*52.5,2.7),(k*3.66,j*54.2,.26),.086,'white')
        lane.beam((-3.66,j*52.5,2.7),(3.66,j*52.5,2.7),.14,'white')
        for u in range(19):
            x=-3.6+u*.4
            lane.beam((x,j*52.5,2.68),(x,j*54.2,.27),.02,'cream')
        for u in range(8):
            lane.box(0,j*(52.5+u*.22),2.68-u*.32,7.3,.021,.022,'cream')
    lane.cylinder(0,0,.265,.255,.016,'white')
    lane.box(0,0,.258,68,.131,.014,'white')
    for i in range(56):
        t=i*tau/56
        lane.beam((9.15*cos(t),9.15*sin(t),.27),(9.15*cos(t+tau/56),9.15*sin(t+tau/56),.27),.14,'white')
    # West grandstand with the scalloped lightweight steel roof from #171–203.
    stand=Mesh()
    # Full-resolution #201 has twelve ribs and eleven sails, counted left to right.
    # The central press booth spans three bays. Blue / yellow / red / yellow / blue.
    bays=11
    pitch=100/bays
    stand.box(-64,2,.07,10.96,101,2.48,'white')
    for j in range(20):
        x=-51.95-.86*j
        z=.31+j*.395
        stand.box(x,2,.15,.87,100,z,'concrete')
        for k in range(bays):
            y=(k-5)*pitch+2
            color='seatsB' if k in (0,1,9,10) else ('seatsY' if k in (2,3,7,8) else 'red')
            if k in (4,5,6) and j>9:continue
            # Single seat shells, including a narrow gap and a distinct backrest.
            for seat in range(17):
                yy=y+(seat-8)*(pitch-.53)/17
                stand.box(x+.047,yy,z+.168,.496,.471,.1,color)
                stand.box(x-.165,yy,z+.264,.09,.459,.354,color)
    # A horizontal press booth and lit stair aisles between the colour sections.
    for j in range(bays+1):
        y=-48+pitch*j
        for k in range(4,20,3):
            stand.box(-51.58-.86*k,y,.544+k*.395,.131,.519,.096,'rim')
    stand.box(-64.5,2,5.58,8,3*pitch-.32,3.8,'plaster')
    stand.box(-60.21,2,6.11,.63,3*pitch-.72,2.47,'glass')
    for i in range(-7,8):stand.box(-59.84,2+i*1.87,6.11,.12,.085,2.48,'steel')
    stand.box(-64.1,2,9.28,10,3*pitch+.61,.43,'white')
    stand.box(-59.08,2,9.28,.12,3*pitch+.67,.08,'rim')
    stand.box(-51.5,2,.23,.55,100,1.01,'red')
    shade=Mesh()
    for i in range(bays):
        y=-48+i*pitch
        for sign in [0,1]:
            if i==0 or sign:
                dy=y+sign*pitch
                shade.beam((-66.3,dy,.45),(-66.3,dy,13.2),.365,'stone')
                shade.beam((-66.3,dy,13.2),(-48,dy,15.1),.213,'steel')
                shade.beam((-66.3,dy,9.55),(-48,dy,15.1),.16,'steel')
                for t in range(11):
                    x=-66.3+1.65*t
                    shade.beam((x,dy,9.55+.50*t),(x+1.65,dy,13.2+.171*(t+1)),.084,'steel')
                    shade.beam((x,dy,13.2+.171*t),(x+1.65,dy,9.55+.50*(t+1)),.084,'steel')
                shade.beam((-66.3,dy,11.05),(-70,dy,12.9),.29,'steel')
                shade.box(-59.2,dy,13.3,9,.22,.151,'rim')
                shade.box(-49.82,dy,14.61,2.71,.535,.203,'luma')
        for j in range(14):
            def point(p,x):
                return (x,y+pitch*p,13.3+(x+66.3)*.108+1.94*sin(pi*p))
            a,b=j/14,(j+1)/14
            shade.face([point(a,-70),point(a,-46),point(b,-46),point(b,-70)],'membrane')
            for x in (-70,-46,-50,-54,-58,-62,-66):
                shade.beam(point(a,x),point(b,x),.123,'rim' if x==-46 else 'steel')
    assert sum(m=='membrane' for m in shade.surfaces)==11*14
    pts=stadium_edge(46.65)
    for i in range(len(pts)):
        if i%2==0:
            x,y=pts[i]
            lane.cylinder(x,y,.131,.086,.37,'slate',6)
            lane.cylinder(x,y,.501,.103,.119,'light',6)
    for x in (-1,1):
        for y in (-1,1):
            X,Y=x*44,y*62
            shade.cylinder(X,Y,.1,.24,23,'steel',8)
            shade.box(X,Y,23,4.7,.76,2.43,'metal')
            for i in range(5):
                for j in range(3):
                    shade.box(X+(i-2)*.91,Y-y*.45,23.09+.8*j,.64,.19,.56,'flood')
    for i in range(-1,2):
        lane.cylinder(49.8,i*3.75,.15,.076,12,'white',10)
        lane.face([(49.8,i*3.75,10.18),(49.83,i*3.75,12.15),(49.58,i*3.75+2.5,11.98),(49.5,i*3.75+2.4,10.11)],'red' if i==0 else 'seatsB')
    for i in range(6):
        base.box(52+i*.72,0,.16,.75,97,.31*(i+1),'turf' if i<4 else 'seatsB')
    return [('跑道与草坪',base),('分道线与足球门',lane),('西看台与分区座席',stand),('十一段张拉膜拱顶与灯塔',shade)],[]

def build_landmark(key, origin, angle, style):
    name={'alumni':'04 校友之家','gym':'05 新体育馆','track':'06 田径场'}[key]
    collection=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    chunks,signs={'alumni':canopy,'gym':arena,'track':athletics}[key]()
    objects=[m.add(name+'｜'+label,origin,angle,style,collection) for label,m in chunks]
    for title,center,width,material in signs:
        objects.append(letter(collection,origin,angle,style,title,center,width,material))
    if key=='alumni':
        for title,pos,w,material in [
            ('文化活动中心',(-8.90,-20.71,2.277),2.37,'dark'),
            ('1F',(-10.92,-20.71,1.74),.44,'metal'),('2F',(-10.92,-20.71,1.297),.44,'metal'),
            ('校友之家',(-9.24,-20.71,1.737),1.26,'metal')]:
            obj=letter(collection,origin,angle+pi/2,style,title,pos,w,material)
            obj.name='侧门石牌 · '+title
            objects.append(obj)
    collection['建模依据']={'gym':'新体育馆，照片 104–164 与 OSM w1472870823','track':'北侧跑道与西看台，照片 165–204 与 OSM r14113184','alumni':'校友之家，照片 28–62。用 56–62 的多视角推算位置，入口朝东北'}[key]
    return objects

