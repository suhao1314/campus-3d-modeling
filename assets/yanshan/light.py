"""Shared animated materials, aerial perspective and lighting for the campus."""
from math import *
import bpy as b
from mathutils import Vector

def node(tree, typ, x, y):
    n=tree.nodes.new(typ)
    n.location=(x,y)
    return n

def plug(t,n,i,v):
    if isinstance(v,b.types.NodeSocket): t.links.new(v,n.inputs[i])
    else: n.inputs[i].default_value=v
    return n

def mix(t,fac,left,right,x,y,mode="MIX"):
    m=node(t,'ShaderNodeMixRGB',x,y)
    m.blend_type=mode
    for i,val in enumerate((fac,left,right)): plug(t,m,i,val)
    return m.outputs[0]

def op(t,mode,v,a,x,y,clamp=False):
    m=node(t,'ShaderNodeMath',x,y)
    m.operation=mode
    m.use_clamp=clamp
    plug(t,m,0,v)
    plug(t,m,1,a)
    return m.outputs[0]

def norm(t,mode,v,a,x,y):
    m=node(t,'ShaderNodeVectorMath',x,y)
    m.operation=mode
    plug(t,m,0,v)
    plug(t,m,1,a)
    return m.outputs[1 if mode in ('DISTANCE','DOT_PRODUCT') else 0]

def noise(t,pos,size,detail,x,y):
    m=node(t,'ShaderNodeTexNoise',x,y)
    for i,v in [('Vector',pos),('Scale',size),('Detail',detail),('Roughness',.61)]:
        plug(t,m,i,v)
    return m.outputs[0]

def anim(o,attr,values):
    for frame,v in values:
        setattr(o,attr,v)
        o.keyframe_insert(data_path=attr,frame=frame)

def color(c):
    return (*c,1)

def instance(tree,g,x,y):
    gr=node(tree,'ShaderNodeGroup',x,y)
    gr.node_tree=g
    return gr

def setup():
    control=b.data.node_groups.new('01 · 白模切换与日夜变化','ShaderNodeTree')
    output=node(control,'NodeGroupOutput',160,0)
    for j,(name,curve) in enumerate([
            ('彩色',[(1,0),(120,0),(121,1),(1008,1)]),
            ('夜色',[(1,0),(120,0),(121,.216),(223,.25),(302,.333),(380,.50),(419,.67),(441,1),(600,1)]),
            ('大气',[(1,.00014),(61,.00008),(105,.000053),(120,.000046),(121,.000189),(160,.000192),(161,.000433),(379,.000357),(440,.000185),(441,.000095),(500,.000095),(501,.000437)])]):
        control.interface.new_socket(name=name,in_out='OUTPUT',socket_type='NodeSocketFloat')
        v=node(control,'ShaderNodeValue',-100,56-j*136)
        v.label=name
        anim(v.outputs[0],'default_value',curve)
        plug(control,output,j,v.outputs[0])
    t=b.data.node_groups.new("02 · 建筑与山体的空气透视","ShaderNodeTree")
    for title,typ in [('表面','NodeSocketColor'),('发光','NodeSocketColor'),('粗糙度','NodeSocketFloat'),('金属','NodeSocketFloat'),('白模明度','NodeSocketColor')]:
        t.interface.new_socket(name=title,in_out="INPUT",socket_type=typ)
    t.interface.new_socket(name="输出",in_out="OUTPUT",socket_type="NodeSocketShader")
    props=node(t,'NodeGroupInput',-1030,90).outputs
    live,dusk,humidity=instance(t,control,-1100,440).outputs[:3]
    base=mix(t,live,props[4],props[0],-740,380)
    bloom=mix(t,live,(0,0,0,1),props[1],-748,133)
    # Exposure compensation on faces in deep shade, before fog.
    fill=mix(t,dusk,(.087,.091,.109,1),(.007,.021,.041,1),-720,-135)
    bounce=mix(t,1,base,fill,-485,-19,'MULTIPLY')
    emitted=mix(t,1,bounce,bloom,-262,-27,'ADD')
    mat=node(t,'ShaderNodeBsdfPrincipled',-38,534)
    plug(t,mat,'Base Color',base)
    plug(t,mat,'Roughness',props[2])
    plug(t,mat,'Metallic',op(t,'MULTIPLY',live,props[3],-305,249))
    plug(t,mat,'Emission Color',emitted)
    plug(t,mat,'Emission Strength',1)
    cam=node(t,'ShaderNodeCameraData',-1020,-396).outputs['View Distance']
    thickness=op(t,'MULTIPLY',humidity,-1,-1040,-546)
    fog_dist=op(t,'MULTIPLY',cam,thickness,-809,-377)
    trans=op(t,'POWER',2.71828,fog_dist,-594,-376,True)
    fog=op(t,'SUBTRACT',1,trans,-392,-370,True)
    haze_day=mix(t,dusk,(.492,.211,.152,1),(.008,.025,.065,1),-544,-613)
    haze=mix(t,live,(.024,.028,.034,1),haze_day,-294,-608)
    air=node(t,'ShaderNodeEmission',-50,-363)
    plug(t,air,0,haze)
    blend=node(t,'ShaderNodeMixShader',320,173)
    for i,x in enumerate([fog,mat.outputs[0],air.outputs[0]]):plug(t,blend,i,x)
    plug(t,node(t,'NodeGroupOutput',562,120),0,blend.outputs[0])
    return control,t

# Albedos in linear scene light.
palette={
 'outerroof':(.034,.051,.056),'outerwall':(.112,.107,.099),'outergrey':(.117,.136,.14),'outerdark':(.069,.084,.085),
 'outerlit':(.054,.065,.071),'outerblue':(.043,.058,.068),'outerlamp':(.17,.117,.063),
 'rose':(.94,.052,.041),'rubine':(.47,.012,.036),'granite':(.48,.376,.276),
 'plaster':(.73,.69,.598),'cream':(.71,.61,.475),'concrete':(.354,.347,.324),
 'campustile':(.625,.318,.188),'mint':(.012,.471,.722),'stone':(.222,.222,.23),'slate':(.093,.116,.146),'brick':(.42,.132,.068),'terracotta':(.59,.245,.097),
 'roof':(.093,.123,.14),'brass':(.45,.24,.062),'metal':(.057,.066,.079),'glass':(.029,.103,.155),
 'cyan':(.047,.154,.193),'lit':(.083,.138,.17),'warm':(.81,.521,.26),'gold':(.88,.546,.152),
 'dark':(.014,.019,.025),'wood':(.242,.103,.051),'white':(.82,.847,.835),'red':(.535,.04,.021),
 'road':(.062,.069,.081),'paving':(.43,.412,.362),'green':(.093,.16,.039),'water':(.015,.092,.139),
 'hedge':(.108,.207,.048),'leaf2':(.109,.201,.043),'leaf1':(.036,.104,.033),'leaf3':(.205,.297,.072),
 'leaf4':(.419,.244,.034),'contours':(.752,.77,.726),'alloy':(.39,.419,.44),'warmglass':(.122,.195,.213),
 'seatsB':(.021,.098,.42),'seatsY':(.98,.534,.057),'flood':(.78,.89,1),'membrane':(.84,.84,.775),
 'turf':(.026,.193,.103),'grassA':(.081,.225,.07),'grassB':(.048,.172,.051),'track':(.437,.082,.043),
 'border':(.066,.177,.14),'steel':(.237,.274,.32),'ground':(.118,.185,.071),'mountain':(.026,.059,.067),
 'panel':(.028,.065,.133),'dash':(.722,.672,.493),'neon':(.21,.564,.78),'light':(.87,.64,.27),
 'peach':(.658,.371,.21),'dorm':(.626,.557,.433),'asphalt':(.18,.179,.172),'court':(.094,.227,.28),
 'bgwarm':(.061,.108,.163),'bgcool':(.044,.144,.179),'lowglass':(.034,.091,.131),
 'bark':(.08,.053,.032),'horizon':(.093,.155,.204),'soil':(.022,.051,.056),
 'salmon':(.51,.21,.154),'slab':(.31,.339,.367),'far':(.174,.227,.268),'goldline':(.705,.345,.056),
 'pool':(.025,.195,.213),'sign':(.72,.63,.363),
 'running':(.767,.117,.037),'opal':(.58,.42,.267),'gate_red':(.684,.061,.031),'rim':(.45,.244,.056),
 'foyer':(.043,.144,.158),'polar':(.137,.319,.353),'river':(.014,.043,.096),'lane':(.913,.792,.601),
 'prism':(.064,.163,.222),'beacon':(.098,.234,.29),'walk':(.32,.33,.32),'luma':(.53,.32,.073)}
night_glow={
    'outerlit':(.474,.245,.097),'outerlamp':(3.71,1.781,.491),'outerblue':(.12,.22,.355),
    'rose':(.367,.011,.006),'rubine':(.218,.006,.003),'granite':(.027,.013,.008),
    'lit':(1.7,.76,.275),'warm':(4.5,2,.53),'gold':(2.66,1.325,.256),'light':(8.7,3.98,.96),
    'cyan':(.072,.244,.399),'flood':(24,29,33),'warmglass':(1.47,.69,.237),'neon':(.1,2.77,3.25),
    'membrane':(.071,.088,.122),'glass':(.009,.028,.06),'bgwarm':(2.31,1.10,.344),
    'bgcool':(.179,.526,.916),'goldline':(2.55,1.299,.386),'sign':(.93,.463,.126),'lowglass':(.007,.017,.024),'rim':(6.6,2.93,.89),'luma':(8.7,3.8,1.71),'beacon':(.025,1.9,3.8),
    'running':(.197,.009,.002),'gate_red':(.364,.021,.007),'polar':(.113,.414,.59),'opal':(1.23,.511,.152),
    'foyer':(1.71,.679,.152),'lane':(.31,.274,.197),'red':(.094,.007,.002)}
day_glow={'lit':(.068,.073,.06),'warm':(1.3,.80,.36),'gold':(.34,.18,.027),'light':(.82,.61,.315),
          'flood':(.5,.6,.81),'cyan':(.019,.046,.054),'warmglass':(.107,.064,.03),'bgwarm':(.029,.03,.021),
          'bgcool':(.036,.078,.147),'neon':(.18,.25,.24),'foyer':(.48,.195,.054),'rim':(.566,.268,.081),'luma':(.762,.36,.15),'opal':(.27,.12,.02),'beacon':(.013,.066,.094)}
polished={'glass','cyan','bgwarm','bgcool','lowglass','lit','warmglass','panel','water','pool','prism','foyer','polar'}
noisy={'paving':.53,'stone':1.39,'concrete':2.2,'road':1.8,'track':1.6,'ground':.056,'soil':.041,
       'green':.25,'mountain':.015,'grassA':1.2,'grassB':1.2,'plaster':3,'asphalt':1,'dorm':2.1,'brick':3,'campustile':2.496,'bark':1.26,'walk':.5,'running':2,'alloy':9,
       'leaf1':2.5,'leaf2':2.5,'leaf3':2.5,'leaf4':2.5}
def materials(ctrl,shared):
    result={}
    for key,rgb in palette.items():
        m=b.data.materials.new(key)
        m.use_nodes=True
        m.diffuse_color=color(rgb)
        t=m.node_tree
        t.nodes.clear()
        group=instance(t,shared,465,156)
        col=color(rgb)
        gloss,metal=.72,0
        em=(0,0,0,1)
        if key=='granite':
            p=node(t,'ShaderNodeNewGeometry',-961,441).outputs['Position']
            k=noise(t,p,8.35,6,-720,444)
            col=mix(t,k,(.115,.115,.129,1),(.595,.516,.407,1),35,350)
        if key in noisy:
            p=node(t,'ShaderNodeNewGeometry',-961,441).outputs['Position']
            k=noise(t,p,noisy[key],4,-720,444)
            k=op(t,'MULTIPLY',k,2,-500,460)
            k=op(t,'SUBTRACT',k,.46,-326,460,True)
            f=.32 if key in ['ground','green','mountain','soil'] else (.119 if key.startswith('leaf') else .72)
            col=mix(t,k,color(tuple(v*f for v in rgb)),color(tuple(v*1.22 for v in rgb)),35,350)
        if key=='contours':
            p=node(t,'ShaderNodeNewGeometry',-1353,453).outputs['Position']
            v=noise(t,p,.105,2,-1122,369)
            k=op(t,'MULTIPLY',v,183,-887,376)
            k=op(t,'SINE',k,0,-682,376)
            k=op(t,'GREATER_THAN',k,.988,-417,353)
            col=mix(t,k,col,(.218,.222,.229,1),-189,299)
        if key in night_glow:
            night=instance(t,ctrl,-740,-300).outputs[1]
            em=mix(t,night,color(day_glow.get(key,(0,0,0))),color(night_glow[key]),-490,-275)
        if key in polished:
            gloss,metal=.146,.48
            # Variation across window panes comes from the actual reflected sky vector.
            geo=node(t,'ShaderNodeNewGeometry',-1416,200)
            view=norm(t,'MULTIPLY',geo.outputs['Incoming'],(-1,-1,-1),-1200,201)
            refl=norm(t,'REFLECT',view,geo.outputs['Normal'],-1002,227)
            n=noise(t,refl,3.7,4.7,-821,231)
            split=plug(t,node(t,'ShaderNodeSeparateXYZ',-775,490),0,refl)
            v=op(t,'MULTIPLY',split.outputs[2],.79,-565,462)
            k=op(t,'ADD',n,v,-359,321,True)
            k=op(t,'MULTIPLY',k,1.7,-182,475)
            k=op(t,'SUBTRACT',k,.35,-14,521,True)
            sky=mix(t,k,(.014,.053,.117,1),(.695,.313,.205,1),-128,300)
            if key in ['water','pool']:
                gloss,metal=.165,.29
                sky=mix(t,k,(.014,.042,.049,1),(.147,.227,.264,1),76,330)
            col=mix(t,.61,col,sky,253,334)
            day=instance(t,ctrl,-564,-518).outputs[1]
            strength=mix(t,day,(.56,.51,.51,1),(.043,.085,.134,1),-307,-527)
            extra=mix(t,1,sky,strength,-78,-307,'MULTIPLY')
            em=mix(t,1,em,extra,143,-111,'ADD')
        elif key in ['road','asphalt','paving','walk']:
            gloss,metal=.496,.085
        elif key in ['alloy','steel','brass','gold','metal','roof']:
            gloss,metal=.34,.26
        if key.startswith('leaf'):
            g=node(t,'ShaderNodeNewGeometry',-919,-230)
            up=norm(t,'DOT_PRODUCT',g.outputs['Normal'],(-.45,.22,.79),-700,-219)
            up=op(t,'MAXIMUM',up,0,-483,-218)
            mild=mix(t,up,(.69,.75,.73,1),(1.6,1.25,.63,1),-212,-129)
            col=mix(t,1,col,mild,53,206,'MULTIPLY')
        clay=.688
        if key in ['ground','green','turf','grassA','grassB','border','water','court','track','running','pool']:clay=.162
        if key in ['soil','mountain','horizon','far','river']:clay=.019
        if key in ['concrete','paving','slate','asphalt','road','bark','roof','walk']:clay=.379
        if key in ['metal','dark','bark']:clay=.183
        if key in polished:clay=.437
        if key in ['leaf1','leaf2','leaf3','leaf4']:clay=.296
        if key in ['gold','sign','warm','white','gate_red']:clay=.94
        for i,k in enumerate([col,em,gloss,metal,(clay*.992,clay,clay*1.012,1)]):plug(t,group,i,k)
        plug(t,node(t,'ShaderNodeOutputMaterial',713,156),0,group.outputs[0])
        result[key]=m
    return result

def atmosphere(scene,ctrl):
    world=b.data.worlds.new("雁山日落")
    world.use_nodes=True
    scene.world=world
    t=world.node_tree
    t.nodes.clear()
    on,dusk=instance(t,ctrl,-1096,-597).outputs[:2]
    vec=node(t,'ShaderNodeTexCoord',-1922,457).outputs['Generated']
    split=plug(t,node(t,'ShaderNodeSeparateXYZ',-1613,645),0,vec)
    z=op(t,'ABSOLUTE',split.outputs[2],-1,-1432,631,True)
    # Sky from the Yanshan references and one generated panoramic cloud plate.
    from pathlib import Path
    a=op(t,'ARCTAN2',split.outputs[0],split.outputs[1],-1510,885)
    def mul(x,y):return op(t,'MULTIPLY',x,y,-1280,920)
    def add(x,y):return op(t,'ADD',x,y,-1190,475)
    def ramp(x,start,end):return op(t,'MULTIPLY',add(x,-start),1/(end-start),-995,80,True)
    def texture(number,u,v,y):
        uv=node(t,'ShaderNodeCombineXYZ',-910,y)
        plug(t,uv,0,u);plug(t,uv,1,v)
        pic=node(t,'ShaderNodeTexImage',-723,y)
        pic.image=b.data.images.load(str(Path(__file__).parent/('Cloudscape.png')))
        pic.image.pack()
        pic.extension='EXTEND'
        plug(t,pic,'Vector',uv.outputs[0])
        return pic.outputs[0]
    theta=op(t,'SINE',a,0,-1220,310)
    def cue(name,keys,y):
        v=node(t,'ShaderNodeValue',-1671,y)
        v.label=name
        anim(v.outputs[0],'default_value',keys)
        return v.outputs[0]
    west=cue('西看台 · 云层方位',[(1,0),(380,0),(381,1),(440,1),(441,0)],233)
    view=cue('全景 · 山间霞光',[(1,0),(120,0),(121,1),(160,1),(161,0)],43)
    theta=add(mul(theta,add(1,mul(west,-1))),mul(west,op(t,'SINE',add(a,1.04),0,-1160,71)))
    main=texture(250,add(.50,mul(a,.59)),add(.342,mul(.805,z)),1240)
    rose=texture(202,add(.356,mul(.302,theta)),add(.488,mul(1.15,z)),804)
    rim=texture(227,add(.535,mul(.31,theta)),add(.405,mul(.675,z)),347)
    bearing=op(t,'ABSOLUTE',a,0,-963,45)
    around=mix(t,ramp(z,.046,.265),rim,rose,-434,763)
    plate=mix(t,ramp(bearing,.48,.84),main,around,-211,1190)
    plate=mix(t,ramp(z,.086,.216),plate,rose,-36,942)
    plate=mix(t,mul(view,mul(.43,ramp(z,.049,.166))),plate,rose,-200,1094)
    plate=mix(t,mul(west,mul(.44,ramp(z,.067,.196))),plate,rose,-199,928)
    plate=mix(t,1,plate,(1.75,1.192,1.264,1),144,895,'MULTIPLY')
    post=mix(t,ramp(z,.02,.375),(.089,.041,.092,1),(.009,.024,.115,1),-44,546)
    blue=mix(t,1,rose,(.043,.068,.174,1),-163,348,'MULTIPLY')
    post=mix(t,1,post,blue,150,509,'ADD')
    sky=mix(t,ramp(dusk,.26,.958),plate,post,301,777)
    sun=Vector((-.127,.989,.076)).normalized()
    dist=norm(t,'DISTANCE',vec,sun,-730,-60)
    strength=op(t,'POWER',ramp(dist,.32,0),5.5,-384,-43)
    disc=add(mul(strength,add(2.38,mul(view,3.8))),mul(ramp(dist,.03,.025),19))
    power=mul(disc,ramp(dusk,.74,.15))
    grade=node(t,'ShaderNodeHueSaturation',365,847)
    plug(t,grade,'Color',sky)
    plug(t,grade,'Saturation',add(1.268,add(mul(view,-.069),mul(west,-.095))))
    plug(t,grade,'Value',add(.88,mul(view,.23)))
    final=mix(t,1,grade.outputs[0],mix(t,1,power,(1,.237,.036,1),271,323,'MULTIPLY'),464,447,'ADD')
    # Extra-wide panorama derived from the three local reference views.
    # Preserve the thin clouds crossing the sun. Modulate only the brightest
    # pixels of the photographed solar disk, without a synthetic white circle.
    flight=cue('霞光 · 航线',[(1,0),(120,0),(121,1),(260,1),(261,1),(380,1),(381,1),(440,1),(441,0)],-143)
    yaw=add(a,mul(west,.41))
    # Turn away from the setting sun to the southern bank of clouds.
    # Headings are relative to the real building alignment.
    orient=cue('侧逆光 · 云墙',[(1,0),(260,0),(261,1),(380,1),(381,0)],-271)
    backdrop=add(.748,mul(.241,op(t,'SINE',mul(a,2.0),0,-1440,1600)))
    u=add(mul(orient,backdrop),mul(add(1,mul(orient,-1)),add(.501,mul(yaw,.59))))
    u=op(t,'PINGPONG',u,1,-1204,1458)
    v=add(.019,mul(z,1.77))
    cloud=texture(0,u,v,1765)
    red=plug(t,node(t,'ShaderNodeSeparateXYZ',-451,1667),0,cloud)
    dense=mul(ramp(red.outputs[0],.49,1),ramp(red.outputs[1],.203,.659))
    sunboost=add(1,mul(dense,1.14))
    value=mix(t,1,cloud,sunboost,-153,1701,'MULTIPLY')
    value=mix(t,1,value,(1.79,1.566,1.716,1),57,1694,'MULTIPLY')
    chroma=node(t,'ShaderNodeHueSaturation',137,1827)
    plug(t,chroma,'Color',value)
    plug(t,chroma,'Saturation',1.075)
    value=chroma.outputs[0]
    mapped=mix(t,ramp(dusk,.42,.975),value,post,271,1562)
    final=mix(t,flight,final,mapped,508,1403)
    background=node(t,'ShaderNodeBackground',1010,331)
    camera_ray=node(t,'ShaderNodeLightPath',53,-203).outputs['Is Camera Ray']
    environment=mix(t,camera_ray,(.089,.101,.179,1),final,655,96)
    plug(t,background,0,mix(t,on,(.009,.012,.017,1),environment,837,279))
    plug(t,node(t,'ShaderNodeOutputWorld',1233,341),0,background.outputs[0])

def lighting(s,objects):
    def lamp(name,kind,loc,rgb,keys,angle=0,shadow=False):
        d=b.data.lights.new(name,kind)
        d.use_shadow=shadow
        d.color=rgb
        if kind=='SUN':d.angle=angle
        else:d.shadow_soft_size=angle
        o=b.data.objects.new(name,d)
        objects.objects.link(o)
        o.location=loc
        if kind=='SUN':o.rotation_euler=Vector(loc).to_track_quat('Z','Y').to_euler()
        anim(d,'energy',keys)
        return o
    day=[(1,0),(120,0),(121,9.7),(260,8.4),(356,6.58),(420,4.1),(441,0)]
    night=[(1,0),(120,0),(121,.45),(341,.604),(422,.88),(441,1.04)]
    lamp('石膏棚灯','SUN',(-160,-290,282),(1,.984,.96),[(1,3.71),(120,3.71),(121,0)],.134,True)
    lamp('落日','SUN',(-276,581,138),(1,.391,.121),day,.038,True)
    lamp('天光','SUN',(30,-122,231),(.292,.51,1),night,.235,True)
    lamp('漫反射','SUN',(265,-130,180),(.57,.74,1),[(1,1.04),(120,1.04),(121,.54),(410,.439),(695,.12)],.23)
    lamp('月色','SUN',(-84,97,51),(.164,.46,.95),[(1,0),(340,0),(412,.401),(441,.72)],.13)
    def point(name,loc,col,power,size):
        return lamp(name,'POINT',loc,col,[(1,0),(120,0),(121,power*.55),(261,power*.67),(356,power*.88),(383,power*1.35),(441,power)],size,False)
    return point

def finish(s):
    t=b.data.node_groups.new('雁山 · 镜头光晕','CompositorNodeTree')
    s.compositing_node_group=t
    t.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    render=node(t,'CompositorNodeRLayers',-285,0)
    glow=node(t,'CompositorNodeGlare',41,0)
    for key,val in [('Type','Fog Glow'),('Quality','Medium'),('Size',.69),('Threshold',1.09),('Strength',.79)]:
        plug(t,glow,key,val)
    plug(t,glow,0,render.outputs[0])
    plug(t,node(t,'NodeGroupOutput',337,16),0,glow.outputs[0])

