"""West side of the south gate, using photos 212–230 and OSM way 1472872015."""
import math,random
from math import sin,cos,pi,tau
import bpy
import detail
from landmarks_core import LandmarkMesh as Mesh, _rail, _strip_windows, _lettering, _paver_grid, _walls
from light import anim

def rims(m,x,y,h):
    # Side view of a parked shared bicycle. The wheels lie in an XZ plane.
    for sign in (-1,1):
        cx=x+sign*.523
        pts=[(cx+.316*cos(i*tau/12),y,h+.32+.316*sin(i*tau/12)) for i in range(12)]
        for i,p in enumerate(pts):
            m.beam(p,pts[i-1],.047,'dark')
            if i%2==0:m.beam(p,(cx,y,h+.32),.018,'alloy')
        m.beam((cx,y,h+.32),(x+.09*sign,y,h+.43),.053,'mint')
    for a,z,u,v in [(-.52,.32,-.21,.734),(-.21,.734,.12,.43),(.12,.43,.423,.75),(.423,.75,.514,.32),(.423,.75,.397,1.),(-.21,.734,-.262,.963)]:
        m.beam((x+a,y,h+z),(x+u,y,h+v),.063,'mint')
    m.box(x-.258,y,h+.916,.323,.187,.085,'dark')
    m.box(x+.39,y,h+1,.066,.552,.047,'steel')
    m.box(x+.557,y,h+.694,.24,.317,.196,'slate')

def balcony(m,z,y0,y1):
    m.box(-30.351,(y1+y0)/2,z,1.22,y1-y0,.145,'slab')
    for up in (.36,.68,1.019):m.box(-29.789,(y1+y0)/2,z+up,.059,y1-y0,.042,'alloy')
    for i in range(10):m.box(-29.8,y0+i*(y1-y0)/9,z+.139,.064,.061,.9,'dark')

def student_offices(r):
    # Long five-storey grey elevation, open ground arcade and continuous orange fascia.
    m=Mesh()
    m.box(-41.12,-315.86,.002,19.1,52.61,18.42,'alloy')
    m.box(-41.11,-315.8,18.382,19.65,53.35,.72,'plaster')
    m.box(-41.11,-315.8,19.098,18.26,52.18,.13,'roof')
    for x in (-48.2,-43.1,-36.6):
        for y in (-331.7,-328.42,-305.99,-298.31):
            m.box(x,y,19.18,1.94,1.6,.671,'concrete')
            m.cylinder(x,y,19.843,.51,.077,'metal')
    for y in [-341.86,-336.9,-325.64,-311.69,-301.56,-290.14]:
        m.box(-30.706,y,.002,1.92,.76,18.88,'slab')
        m.box(-30.706,y,18.53,2.067,.882,.47,'plaster')
    m.box(-30.68,-315.91,18.19,1.953,53.13,.909,'alloy')
    m.box(-30.41,-316.01,18.93,2.836,53.72,.199,'cream')
    for side,axis in [('north',-289.49),('south',-342.245)]:
        for i in range(5):
            if i:
                m.box(-41.14,axis,i*3.59+1.045,19.196,.29,.26,'slate')
            for j in range(2):
                _strip_windows(m,r,side,-44.3+j*4.23,axis,1.78+i*3.47,1.38,1.81,1,1,.28)
    for i in range(6):
        y=-337.84+i*8.717
        m.box(-29.19,y,.1,.76,.72,4.76,'alloy')
        m.box(-29.19,y,.18,.89,.83,.3,'stone')
        _strip_windows(m,r,'east',y,-31.504,.407,5.9,3.54,2,5,.25)
        for floor in range(4):
            z=4.83+floor*3.36
            _strip_windows(m,r,'east',y,-31.526,z+.5,6.27,1.89,1,5,.22)
            _strip_windows(m,r,'west',y,-50.761,z+.5,5.34,1.86,1,4,.23)
            # Pale individual condensers behind the rail, characteristic of photo 214.
            m.box(-30.72,y+2.4,z+.25,.604,.946,.725,'plaster')
            m.box(-30.38,y+2.4,z+.313,.087,.609,.589,'slate')
    for j in range(4):
        for u,v in [(-341.32,-337.41),(-336.31,-326.07),(-325.11,-312.05),(-311.11,-302.04),(-301,-290.72)]:
            balcony(m,4.93+j*3.36,u,v)
    for i in range(3):
        m.box(-28.45+.36*i,-316.95,.108,1.28-.31*i,50.7,.383-i*.123,'paving')
    m.box(-29.68,-316.12,3.838,4.71,53.8,.283,'slab')
    m.box(-27.51,-316.36,3.72,.81,54.77,1.48,'brick')
    m.box(-27.51,-343.44,3.726,4.79,4.49,1.463,'brick')
    for z in [3.87,4.36,4.86]:
        m.box(-27.094,-315.86,z,.038,53.84,.025,'wood')
    for i in range(25):
        m.box(-27.089,-341.71+i*2.174,3.728,.044,.032,1.421,'wood')
    m.box(-27.43,-316.37,3.759,.128,54.65,.069,'goldline')
    for y in (-340.61,-328.3,-306.5,-294.8):
        m.box(-27.88,y,.175,1.106,5.917,.39,'slate')
        m.box(-27.88,y,.532,1.014,5.832,.563,'hedge')
    m.vertices=[(x-.87,y+3.839,z) for x,y,z in m.vertices]
    return m

def southern_end(r):
    m=Mesh()
    # Service court. The street-facing western block and the perpendicular wing share a landing.
    _walls(m,r,-85.91,-390.38,25.9,23.21,.08,4,3.99,'brick',(.662,.453),.37)
    _walls(m,r,-63.28,-348.84,18.79,52.4,.08,3,3.57,'slab',(.794,.533),.36)
    m.box(-74.99,-385.59,.08,7.63,12.5,17.87,'brick')
    for level in range(4):
        m.box(-74.9,-385.64,4.3+3.89*level,8.35,12.94,.26,'terracotta')
        _strip_windows(m,r,'east',-385.39,-71.134,1.78+3.87*level,4.65,.98,1,4,.35)
    m.box(-75.25,-385.84,17.74,9.94,14.12,.47,'roof')
    m.box(-75.25,-385.84,18.21,10.06,14.24,.15,'cream')
    m.box(-64.74,-376.9,4.61,14.15,5.09,4.4,'alloy')
    _strip_windows(m,r,'north',-64.74,-374.303,5.29,13.43,2.18,2,10,.39)
    m.box(-64.74,-376.9,9.0,14.83,5.56,.36,'cream')
    # The tall red gable with an offset window band, visible above the walkway.
    m.box(-79.72,-391.82,14.61,14.45,17.1,8.35,'brick')
    for i in range(2):
        _strip_windows(m,r,'east',-391.66,-72.44,15.46+3.99*i,13.11,1.677,1,7,.35)
        _strip_windows(m,r,'south',-79.84,-400.41,15.67+3.99*i,11.38,1.59,1,5,.438)
    m.box(-79.99,-391.85,22.64,16.05,18.42,.352,'terracotta')
    for x in (-72.53,-86.91):
        m.face([(x,-400.345,22.83),(x,-391.82,25.72),(x,-383.27,22.83)],'brick')
    for side in (-1,1):
        m.face([(-88.05,-391.82,25.79),(-71.39,-391.82,25.79),(-71.39,-391.82+side*9.39,22.83),(-88.05,-391.82+side*9.39,22.83)],'roof')
        m.beam((-71.39,-391.82,25.82),(-71.39,-391.82+side*9.51,22.87),.346,'terracotta')
    return m

def skybridge(r):
    m=Mesh()
    m.box(-56.38,-392.76,.04,26.83,14.52,4.684,'slab')
    m.box(-56.38,-392.81,4.56,27.47,15.03,.39,'plaster')
    m.box(-56.42,-392.81,4.947,26.41,13.98,.135,'roof')
    m.box(-46.006,-385.74,3.737,7.88,5.7,1.193,'alloy')
    for j in range(5):
        x=-66.82+4.52*j
        for direction,y in [('north',-385.44),('south',-400.12)]:
            _strip_windows(m,r,direction,x,y,.89,2.87,2.13,1,2,.268)
        m.box(x,-392.74,4.995,.232,14.25,.134,'steel')
    # The front corner under the fourth gate pier is projected from 221, 223–225 and 229.
    m.vertices=[(x,y+6.84,z*1.336) for x,y,z in m.vertices]
    m.box(-39.52,-384.27,4.89,11.55,11.120,1.719,'alloy')
    m.box(-39.52,-384.27,6.609,11.704,11.127,.106,'plaster')
    m.box(-41.961,-383.97,.176,4.371,7.636,4.73,'slab')
    m.box(-34.142,-384.992,.176,.812,6.189,4.725,'slab')
    for i in range(12):m.box(-44.77+i*.957,-378.687,4.927,.027,.051,1.57,'stone')
    start=len(m.vertices)
    # Covered crossing between the lintel and the western red stair tower.
    m.box(-57.27,-393.44,10.195,29.52,2.793,.58,'plaster')
    m.box(-57.27,-393.44,10.756,29.64,2.986,.16,'slab')
    for y in (-394.791,-392.09):
        _rail(m,-72.07,-42.56,y,10.91,1.24,'alloy',.723)
        m.box(-57.27,y,10.19,29.55,.088,.068,'goldline')
    for x in (-50.28,-63.54):
        m.cylinder(x,-393.44,5.01,.213,5.216,'slate')
    m.vertices[start:]=[(x+1.991,y+2.831,z*1.131) for x,y,z in m.vertices[start:]]
    m.box(-71.147,-390.49,11.413,4.76,3.376,1.073,"slab")
    m.box(-71.147,-390.49,12.476,4.92,3.592,.268,"cream")
    start=len(m.vertices)
    # Fire stair under the orange corner of the long block.
    for j in range(22):
        m.box(-31.23,-343.16-j*.326,.14,2.22,.373,.196+j*.196,'stone')
    for i in (-1,1):
        m.beam((-31.23+i*1.14,-343.16,.19),(-31.23+i*1.14,-350.15,4.329),.383,'brick')
        m.beam((-31.23+i*1.14,-343.16,1.19),(-31.23+i*1.14,-350.15,5.329),.105,'brick')
    m.vertices[start:]=[(x-.871,y+3.843,z) for x,y,z in m.vertices[start:]]
    return m

def square(r):
    m=Mesh()
    _paver_grid(m,-54,-23.77,-384.53,-343.17,.155,3.54)
    _paver_grid(m,-31.44,-24.12,-343.27,-288.37,.153,2.38)
    _paver_grid(m,-100,-46.54,-405.6,-399.87,.123,3.39)
    m.box(-40.76,-364.13,.158,16.943,22.72,.176,'grassB')
    for sgn in [-1,1]:
        m.box(-40.76+sgn*8.46,-364.13,.161,.242,22.78,.197,'slab')
        m.box(-40.76,-364.13+sgn*11.36,.157,17.05,.261,.227,'slab')
        for i in range(13):
            detail.bush(m,-40.76+sgn*8.32,-374.83+1.79*i,.237,.721,.786,r)
        for i in range(11):
            detail.bush(m,-48.76+i*1.6,-364.13+sgn*11.16,.22,.748,.731,r)
    for i in range(25):
        if i in (9,10,16,19):continue
        rims(m,-25.72+r.random()*.32,-339.73+i*1.812+r.random()*.44,.178)
    for i in range(20):
        rims(m,-28.06+r.random()*.689,-377.89+i*1.41+r.random()*.156,.18)
    # Freestanding lantern on the opposite side of the entrance.
    xx,yy=27.17,-380.04
    for z,rad,ht,mat in [(.04,1.56,.36,'stone'),(.4,1.33,.58,'slab'),(.98,.75,1.44,'metal'),(2.42,.373,9.82,'brass'),
            (12.23,.84,.244,'slate'),(12.47,1.89,.27,'metal'),(12.73,2.24,.177,'slate'),(12.89,1.83,.17,'brass'),
            (13.06,.794,.43,'metal'),(13.45,.367,1.14,'warm'),(14.55,.445,.262,'slate'),(14.81,.083,.695,'gold')]:
        m.cylinder(xx,yy,z,rad,ht,mat,16)
    for i in range(8):
        a=tau*i/8
        m.cylinder(xx+.53*cos(a),yy+.53*sin(a),6.32,.081,5.92,'sign',6)
        m.beam((xx+.56*cos(a),yy+.56*sin(a),11.23),(xx+1.65*cos(a),yy+1.65*sin(a),12.59),.13,'metal')
    return m

def build(col,mats):
    from landscape import lift
    r=random.Random(214)
    values=[(student_offices(r),'亚太信息技术学院',31,54),
            (southern_end(r),'红楼与西侧楼翼',34,53),
            (skybridge(r),'门架连廊与附楼',26,44),
            (square(r),'自行车与广场灯',37,56)]
    for mesh,name,a,z in values:
        obj=mesh.add('南门西侧｜'+name,(0,0,0),0,mats,col)
        lift(obj,a,z,0,'rise')
    plaque=_lettering('亚太信息技术学院｜外檐金字','亚太信息技术学院',(0,0,0),10.02,(-27.93,-307.551,4.478),pi/2,mats,col,'gold')
    if plaque:
        anim(plaque,'location',[(1,(-27.93,-307.551,-1.2)),(47,(-27.93,-307.551,-1.2)),(54,(-27.93,-307.551,4.478))])
    col['建模依据']='第 212 至 230 张实拍，院名按第 214 张金字，灰楼与侧翼参考 OSM w1472872015，连廊高度按透视估算。'
