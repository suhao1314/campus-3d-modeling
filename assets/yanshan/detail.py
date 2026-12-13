"""Details close to the camera, dimensioned from the on-site reference sequence."""
import math,random
from math import cos,sin,pi,tau,atan2,hypot

def bush(m,x,y,z,r,h,rng,petals=False):
    a0=rng.random()*tau
    rings=[]
    for level,w in [(0,.75),(.57,1),(.89,.68),(1,.29)]:
        row=[]
        for i in range(7):
            a=a0+tau*i/7
            t=r*w*rng.uniform(.78,1.1)
            row.append((x+t*cos(a),y+t*sin(a),z+h*(level+rng.uniform(-.041,.033))))
        rings.append(row)
    colours=['leaf1','leaf2','hedge','leaf3'] if not petals else ['red','rose','rubine','gate_red']
    for j in range(len(rings)-1):
        for i in range(7):
            m.face([rings[j][i-1],rings[j][i],rings[j+1][i],rings[j+1][i-1]],colours[min(3,max(0,int(j+rng.choice([-.5,.2,1.]))))])
    m.face(rings[-1],rng.choice(colours[1:]))

def library(m,stone,portico,lobby):
    rng=random.Random(30151)
    for sign in (-1,1):
        # Groove lines on the stone portal and light-coloured insets between slit windows.
        for n in range(15):
            stone.box(sign*18.8,-41.487,1.49+2*n,9.37,.028,.034,'slate')
        for n in range(5):
            stone.box(sign*18.8+(n-2)*1.656,-41.475,3.54,.025,.056,27.15,'slate')
        for x in (-2.0,1.56):
            for floor in range(1,7):
                stone.box(sign*18.8+x,-41.713,.539+floor*4.13,1.495,.097,1.04,'plaster')
        # Broad steps with planted edges at the landing.
        x=sign*18.3
        m.box(x,-40.54,3.43,8.06,1.95,.49,'slate')
        m.box(x,-40.54,3.88,8.09,1.99,.16,'concrete')
        for j in range(5):
            bush(m,x-3.18+j*1.59,-40.89,4.02,.918,rng.uniform(1,1.54),rng)
        for j in range(16):
            bush(m,x-3.93+.52*j,-41.43,3.98,.362,.49,rng)
        for j in range(8):
            x1=sign*(26.51+.39*j)
            y1=-40.74-2.36*j
            z=3.62-.456*j
            m.box(x1,y1,.124,2.77,2.518,z-.01,'concrete')
            m.box(x1,y1,z+.122,2.68,2.48,.094,'dark')
            for n in range(4):
                bush(m,x1+rng.uniform(-.75,.71),y1+rng.uniform(-.81,.89),z+.21,.687,rng.uniform(.67,1.14),rng)
        for x in [24.7,30.44]:
            for n in range(13):
                m.cylinder(x*sign,-58.72+n*1.431,.14+n*.288,.052,1.024,'steel',8)
            for h in [.66,.92,1.158]:
                m.beam((x*sign,-58.72,h),(x*sign,-41.548,h+3.46),.081,'alloy')
        for j in range(18):
            y1=-58.75+j*.95
            m.box(sign*8.01,y1+.447,.17+.19*(j+1),.456,.98,.05,'plaster')
        for j in range(25):
            width=56.68-j*.38
            y=-59.39+j*.754
            if j<24:
                m.box(0,y,-.021,width,.731,.026,'slab')
    for x in [-12.11,-7.56,-4.86,-1.02,2.54,6.47,11.67]:
        portico.box(x,-33.5,23.024,.34,6.42,.37,'concrete')
    for x in [-9.8,-1.2,8.4]:
        portico.box(x,-37.081,26.441,6.84,.218,.987,'plaster')
    for x in [-13.48,-5.51,3.57,12.42]:
        portico.box(x,-36.95,24.24,.769,.21,5.69,'slab')
    for x in (-12.66,12.66):
        lobby.box(x,-35.92,3.545,.462,.706,2.82,'stone')
        lobby.box(x,-36.316,4.11,.139,.04,1.87,'warm')
    for j in range(6):
        x=(j-2.5)*3.35
        lobby.box(x,-30.722,3.697,.057,.127,2.48,'brass')
        lobby.box(x-.239,-30.768,4.322,.052,.095,.845,'warm')
    lobby.box(0,-38.1,3.446,26.41,6.2,.23,'slab')
    lobby.box(0,-36.6,6.277,26.5,.107,.041,'light')
    for j in range(12):
        lobby.box(-12.0+j*2.18,-33.2,6.174,.054,6.37,.125,'slab')

def alumni(m,shell):
    rng=random.Random(2315)
    # The grass bank rises from Danfeng Road to the side entrance.
    m.face([(19.924,-13.75,.91),(29.453,-12.76,.051),(29.453,17.1,.051),(19.924,14.5,.91)],'ground')
    for ya,yb in [(-13.75,-12.76),(14.5,17.1)]:
        m.face([(19.924,ya,.91),(29.453,yb,.051),(19.924,ya,.031)],'ground')
    m.box(20.14,-9.38,.123,3.72,6.42,2.456,'concrete')
    m.box(20.14,-9.38,2.579,3.82,6.51,.112,'plaster')
    m.box(22.031,-9.36,2.02,.054,5.75,.039,'metal')
    for v in [-10.87,-7.95]:
        m.box(26.56,v,.26,.417,.33,.978,'slate')
        m.box(26.56,v,1.178,.439,.36,.15,'alloy')
    # Wheelchair ramp along the front-right edge, two runs and a return.
    for i in range(2):
        a,b=1.97+i*1.52,3.49+i*1.52
        ya,yb=-21.036,-13.75
        za,zb=(.162,.527) if i==0 else (.963,.527)
        a+=14.0
        b+=14.0
        m.face([(a,ya,za),(b,ya,za),(b,yb,zb),(a,yb,zb)],'concrete')
        for x in [a+.069,b-.069]:
            m.beam((x,ya,za),(x,yb,zb),.102,'alloy')
            for h in [.62,.871]:
                m.beam((x,ya,za+h),(x,yb,zb+h),.064,'alloy')
            for j in range(8):
                t=j/7
                m.cylinder(x,ya+(yb-ya)*t,za+(zb-za)*t,.043,.875,'metal',6)
    for sign in [-1,1]:
        x,y=sign*20.85,-19.29
        m.cylinder(x,y,.05,.083,5.38,'white',10)
        m.cylinder(x,y,5.43,.101,.493,'light',10)
        for j in [-1,1]:
            m.beam((x,y,4.36),(x+.39*j,y,4.94),.082,'white')
            m.cylinder(x+.39*j,y,4.922,.204,.48,'warm')
    # The original signage is raised over the flower bed.
    for i in range(3):
        for j in range(36):
            x=1.19+j*.307
            y=-19.41+i*1.66
            bush(m,x,y,.787+i*.246,.225+rng.random()*.056,.266+rng.random()*.126,rng)
    m.box(6.43,-19.94,.83,6.352,.24,.14,'white')
    for direction in [-1,1]:
        x=6.43+direction*3.04
        m.beam((x,-19.96,.97),(x,-19.96,1.86),.059,'white')
        m.beam((x,-19.96,1.86),(x-direction*.64,-19.96,2.42),.059,'white')
        m.beam((x-direction*.64,-19.96,2.42),(6.43,-19.96,2.42),.059,'white')
    heart=[(6.43+.164*x,-20.009,2.42+.163*z) for x,z in [(0,.316),(-.49,.77),(-.94,.55),(-.92,.1),(0,-.89),(.92,.1),(.94,.55),(.49,.77)]]
    m.face(heart,'rose')
    # Bronze fascia and small dark mullions in the corner windows.
    for i in range(11):
        shell.box(-5.84+i*.47,-7.995,4.92,.035,.057,3.18,'slab')
    for y in [-7.88,-4.97,-2.62]:
        shell.box(15.246,y,5.93,.11,.057,2.49,'metal')
    shell.box(15.497,.05,4.766,.142,2.164,3.483,'lowglass')
    for z in [4.934,5.935,7.99]:
        shell.box(15.61,.055,z,.121,2.176,.068,'metal')
    for j in range(7):
        shell.box(15.653,-.937+j*.32,4.934,.054,.053,1.08,'metal')
    # Hinge-side corridor and a cool blue backlit disc at the side door.
    tag=[(15.79,-.67+.372*cos(tau*i/28),3.58+.372*sin(tau*i/28)) for i in range(28)]
    shell.face(tag,'seatsB')
    shell.beam((15.823,-.884,3.61),(15.823,-.49,3.61),.043,'beacon')
    shell.beam((15.823,-.63,3.61),(15.823,-.798,3.77),.036,'beacon')
    shell.beam((15.823,-.82,3.47),(15.823,-.55,3.47),.033,'beacon')


def east(slab,lodge,tower,stone):
    rng=random.Random(606)
    # The stone overlaps a crescent of scarlet flowers and a raised stone kerb.
    for j in range(34):
        a=pi*(1+j/34);b=pi*(1+(j+1)/34)
        def radial(t,r=1.):
            return (3.43*r*cos(t),1.287+3.481*r*sin(t))
        u,v=radial(a),radial(b)
        for z,h,w,mat in [(.122,.258,.25,'slate'),(.38,.081,.27,'concrete')]:
            slab.box((u[0]+v[0])*.5,(u[1]+v[1])*.5,z,hypot(u[0]-v[0],u[1]-v[1])+.053,w,h,mat,atan2(v[1]-u[1],v[0]-u[0]))
        slab.face([(0,1.287,.392),(*u,.392),(*v,.392)],'leaf1')
        for q in range(3):
            x,y=radial((a+b)*.5,.9-q*.113)
            bush(stone,x,y,.378,.251,rng.uniform(.209,.324),rng)
            bush(stone,x,y,.55,.189,rng.uniform(.116,.238),rng,True)
    # The median is behind the stone, between the two opposing lanes.
    for sign in (-1,1):
        for j in range(7):
            bush(slab,sign*2.708,1.3+.44*j,.417,.33,.41,rng)
        for j in range(8):
            bush(slab,sign*12.3,6.42+.919*j,.126,.745,rng.uniform(.527,.88),rng)
        for y in [-12.64,17.92]:
            x=sign*6.66
            slab.box(x,y,.173,.216,2.2,.013,'white')
            slab.face([(x-.621*sign,y+.95*sign,.187),(x+.621*sign,y+.95*sign,.187),(x,y+sign*2.35,.187)],'white')
        for k in range(15):
            slab.box(sign*(1.027+.585*k),-6.57,.172,.577,.256,.013,'white')
        for k in range(3):
            y=6.17+2.704*k
            stone.cylinder(sign*1.76,y,.109,.114,.84,'white',8)
            stone.cylinder(sign*1.76,y,.78,.126,.13,'gate_red',8)
        for y0 in (19.24,52.46,85.68,118.90,152.12):
            slab.box(sign*1.395,y0+12.91,.158,.112,25.9,.316,'concrete')
    for y0 in (19.24,52.46,85.68,118.90,152.12):
        slab.box(0,y0+12.91,.119,2.73,25.89,.361,'stone')
        slab.box(0,y0+12.91,.476,2.61,25.76,.661,'hedge')
        for k in range(17):
            bush(slab,rng.uniform(-.45,.45),y0+.82+1.49*k,.736,.941,rng.uniform(.591,1.13),rng)
        for k in range(8):
            slab.cylinder(0,y0+.95+3.45*k,.95,.126,.47,'steel',8)
            slab.cylinder(0,y0+.95+3.45*k,1.41,.138,.23,'warm',8)

def south(slab,piers,roof,pillars):
    for side in [-1,1]:
        for x in [15,20.3,25.1,29.8]:
            for dx in [-.88,.88]:
                pillars[x*side].box(x*side+dx,-7.787,.65,.033,.048,10.15,'concrete')
            for k in range(9):
                pillars[x*side].box(x*side,-7.804,.727+k*1.188,2.435,.016,.034,'slate')
        # Recessed forecourt and low railings on the approaches, kept clear of the main avenue.
        for j in range(9):
            x=side*12.44;y=-25.17+j*1.53
            slab.cylinder(x,y,.131,.079,.88,'steel',8)
            slab.cylinder(x,y,.972,.091,.092,'gold')
        for z in [.318,.819]:
            slab.box(12.44*side,-19.05,z,.054,12.244,.053,'alloy')
        for j in range(37):
            slab.box(12.44*side,-25.17+j*.34,.318,.041,.044,.52,'steel')
        for x in [17.01,30.23]:
            piers.box(side*x,-2.694,1.213,.12,.106,2.51,'goldline')
    for x in [-12.01,-8.01,-4.01,0,4.01,8.01,12.01]:
        for y in [-4.47,-.37,3.73]:
            roof.box(x,y,10.726,1.78,.531,.082,'white')
            roof.box(x,y,10.706,1.53,.422,.056,'warm')

def overpass(m,a,b,x,y):
    # Elevated pedestrian footway on the mapped bridge across Yanshan Street.
    dx=x-a;dy=y-b
    L=hypot(dx,dy);ang=atan2(dy,dx)
    def p(u,v,h):return a+u*dx/L-v*dy/L,b+u*dy/L+v*dx/L,h
    m.box(*p(L*.5,0,6.127),L+.9,3.48,.63,'plaster',ang)
    m.box(*p(L*.5,0,6.711),L+.99,3.49,.128,'paving',ang)
    for t in (1.51,20.37,L-7.12,L-1.42):
        m.cylinder(*p(t,0,.05),.488,5.24,'plaster')
        for d in (-1,1):
            m.beam(p(t,0,4.57),p(t+d*1.17,0,6.17),.821,'plaster')
    for side in (-1,1):
        z=6.826
        s=side*1.641
        for j in range(58):
            t=L*j/57
            m.cylinder(*p(t,s,z),.045,1.41,'metal',6)
        for h in (.18,.86,1.41):
            m.box(*p(L*.5,s,z+h),L,.072,.062,'steel',ang)
        m.box(*p(L*.5,s*1.058,6.61),L,.061,.063,'goldline',ang)
        pos=0 if side==-1 else L
        for j in range(36):
            c=p(pos,side*(j*.411+1.93),.11)
            m.box(*c,2.16,.428,(36-j)*.186,'concrete',ang)
        for i in (-1,1):
            m.beam(p(pos+i,side*1.94,7.765),p(pos+i,side*16.36,1.33),.086,'alloy')

