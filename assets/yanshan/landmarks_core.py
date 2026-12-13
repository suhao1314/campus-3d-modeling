"""Model detail from the Yanshan photo set, with meters as Blender units.

Coordinates use local +Z up and the main elevation faces local -Y. Bounding
footprints are reconciled to OpenStreetMap where available. Heights and minor
roof details use the supplied perspective photos as references.
"""

import math
import random
from pathlib import Path

import bpy
import detail
from mathutils import Euler, Vector


class LandmarkMesh:
    """Collect a set of architectural parts into editable material groups."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.surfaces = []
        self.material_keys = []

    def face(self, corners, material):
        index = len(self.vertices)
        self.vertices.extend(corners)
        self.faces.append(tuple(range(index, index + len(corners))))
        self.surfaces.append(material)
        if material not in self.material_keys:
            self.material_keys.append(material)

    def extrusion(self, corners, bottom, top, material):
        # The footprint must run counterclockwise when viewed from above.
        near = [(x, y, bottom) for x, y in corners]
        far = [(x, y, top) for x, y in corners]
        self.face(near[::-1], material)
        self.face(far, material)
        for index in range(len(near)):
            j = (index + 1) % len(near)
            self.face([near[index], near[j], far[j], far[index]], material)

    def box(self, x, y, z, width, depth, height, material, angle=0):
        c, s = math.cos(angle), math.sin(angle)
        outline = [
            (x + c*u - s*v, y + s*u + c*v)
            for u, v in [
                (-width/2, -depth/2), (width/2, -depth/2),
                (width/2, depth/2), (-width/2, depth/2)
            ]
        ]
        self.extrusion(outline, z, z + height, material)

    def panel(self, u, v, z, width, height, thickness, material, side):
        # For a wall, u is the run of the elevation and v is its fixed axis.
        if side in ("south", "north"):
            self.box(u, v, z, width, thickness, height, material)
        else:
            self.box(v, u, z, thickness, width, height, material)

    def beam(self, a, b, width, material):
        p, q = Vector(a), Vector(b)
        w = (q - p).normalized()
        u = w.orthogonal().normalized() * (width/2)
        v = w.cross(u).normalized() * (width/2)
        start = [p-u-v, p+u-v, p+u+v, p-u+v]
        end = [q-u-v, q+u-v, q+u+v, q-u+v]
        self.face(start[::-1], material)
        self.face(end, material)
        for i in range(4):
            j = (i+1) % 4
            self.face([start[i], start[j], end[j], end[i]], material)

    def cylinder(self, x, y, z, radius, height, material, segments=12):
        corners = [
            (x + radius*math.cos(math.tau*i/segments),
             y + radius*math.sin(math.tau*i/segments))
            for i in range(segments)
        ]
        self.extrusion(corners, z, z + height, material)

    def add(self, name, origin, angle, style, collection):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        for material in self.material_keys:
            mesh.materials.append(style[material])
        index_by_material = {key: i for i, key in enumerate(self.material_keys)}
        mesh.polygons.foreach_set(
            "material_index", [index_by_material[key] for key in self.surfaces]
        )
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        obj.location = origin
        obj.rotation_euler.z = angle
        return obj


def _font():
    path = Path(__file__).with_name("work") / "core-labels.ttf"
    font_name = "雁山｜标识字"
    font = bpy.data.fonts.get(font_name)
    if font is None and path.is_file():
        font = bpy.data.fonts.load(str(path))
        font.name = font_name
        font.pack()
    return font


def _lettering(name, body, xyz, width, origin, angle, style, collection, material="gold"):
    font = _font()
    if font is None:
        return None
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    curve.font = font
    curve.size = 2.1
    curve.extrude = 0.045
    curve.bevel_depth = 0.012
    curve.bevel_resolution = 2
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.space_character = 1.12
    curve.materials.append(style[material])
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    x, y, z = xyz
    c, s = math.cos(angle), math.sin(angle)
    obj.location = (origin[0]+c*x-s*y, origin[1]+s*x+c*y, origin[2]+z)
    obj.rotation_euler = Euler((math.pi/2, 0, angle))
    bpy.context.view_layer.update()
    if obj.dimensions.length > 0:
        local_width = max(c[0] for c in obj.bound_box) - min(c[0] for c in obj.bound_box)
        if local_width > 0:
            obj.scale *= width / local_width
    return obj


def _strip_windows(mesh, rng, side, central, axis, bottom, width, height, rows, columns,
                   light_fraction=.24, cool=False):
    """Gridded glazing, each pane assigned a room-light or glass finish."""
    step_x, step_z = width/columns, height/rows
    mesh.panel(central, axis, bottom, width+.24, height+.22, .13, "metal", side)
    outward = -.11 if side in ("south", "west") else .11
    for row in range(rows):
        for col in range(columns):
            window = "glass"
            if rng.random() < light_fraction:
                window = "cyan" if cool and rng.random() < .72 else "lit"
            if cool and columns>=10:
                window='prism' if (row+col//5)%5 else 'glass'
                if columns==16 and (row in (0,1,2,4,5)) and abs(col-7.5)<6:
                    window='foyer' if (row in (1,4) and abs(col-7.5)<5) else 'polar'
            u = central - width/2 + (col+.5)*step_x
            z = bottom + step_z*row + .055
            mesh.panel(u, axis+outward, z, step_x-.115, step_z-.11, .13, window, side)
            if cool and columns>=10:
                mesh.panel(u,axis+outward*1.67,z+step_z*.14,step_x-.09,.029,.035,'metal',side)
                if columns==16 and window in ['foyer','polar']:
                    mesh.panel(u,axis+outward*1.79,z+.12,.026,step_z-.21,.018,'metal',side)
                    if window=='foyer':
                        mesh.panel(u,axis+outward*1.68,z+step_z*.72,step_x-.28,.043,.039,'warm',side)
            elif not cool and step_x>1.3:
                mesh.panel(u,axis+outward*1.59,z+step_z*.68,step_x-.095,.062,.047,'metal',side)


def _walls(mesh, rng, x, y, width, depth, base, levels, story, façade="brick",
           window_ratio=(.72,.47), glazing=.28, rows_per_window=1):
    h = levels * story
    mesh.box(x, y, base, width, depth, h, façade)
    mesh.box(x, y, base+h-.28, width+.5, depth+.5, .34, "cream")
    mesh.box(x, y, base+h+.06, width-.65, depth-.65, .12, "roof")
    for side, center, axis, run in [
        ("south", x, y-depth/2-.052, width), ("north", x, y+depth/2+.052, width),
        ("west", y, x-width/2-.052, depth), ("east", y, x+width/2+.052, depth)
    ]:
        columns = max(1, round(run/5.05))
        spacing = run/(columns+.55)
        for row in range(levels):
            floor = base+story*row
            if row:
                mesh.panel(center, axis, floor-.05, run+.11, .21, .22, "cream", side)
            for col in range(columns):
                u = center + (col-(columns-1)/2)*spacing
                _strip_windows(mesh, rng, side, u, axis, floor+.94, spacing*window_ratio[0],
                               story*window_ratio[1], rows_per_window, 2, glazing, row%3==0)
            if row == 0:
                mesh.panel(center, axis, floor+.12, run+.11, .65, .14, "stone", side)


def _paver_grid(mesh, a, b, c, d, height, spacing=3.0):
    mesh.box((a+b)/2, (c+d)/2, height-.13, b-a, d-c, .13, "paving")
    for i in range(1, math.ceil((b-a)/spacing)):
        x = a+i*spacing
        if x < b:
            mesh.box(x, (c+d)/2, height+.013, .055, d-c, .008, "stone")
    for i in range(1, math.ceil((d-c)/spacing)):
        y = c+i*spacing
        if y < d:
            mesh.box((a+b)/2, y, height+.013, b-a, .055, .008, "stone")


def _rail(mesh, x0, x1, y, z, height, material="metal", spacing=1.15):
    mesh.box((x0+x1)/2, y, z+height-.08, x1-x0, .07, .08, material)
    mesh.box((x0+x1)/2, y, z+.12, x1-x0, .055, .06, material)
    for i in range(math.ceil((x1-x0)/spacing)+1):
        x = min(x1, x0+spacing*i)
        mesh.box(x, y, z, .06, .06, height, material)


def _south():
    rng = random.Random(1601)
    ground = LandmarkMesh()
    for x in [-24.3, 24.3]:
        _paver_grid(ground, x-10.25, x+10.25, -12.8, 8.7, .07, 2.8)
        ground.box(x, 0, .065, 18.5, 12.8, .26, "stone")
    for x in [-29.8,-25.1,-13.7,13.7,25.1,29.8]:
        for y in [-7.3,7.3]:
            ground.box(x,y,.10,2.4,2.4,.22,"slate")
    pillars={}
    for x in [-29.8,-25.1,-20.3,-15,15,20.3,25.1,29.8]:
        stone_piers=pillars[x]=LandmarkMesh()
        for y in [-6.65, 6.65]:
            if abs(x)==20.3 and y>0:
                continue
            stone_piers.box(x, y, .30, 2.46, 2.26, 10.77, "stone")
            stone_piers.box(x, y, .30, 2.57, 2.37, .25, "slate")
            stone_piers.box(x, y-.014, 10.86, 2.52, 2.55, .22, "concrete")
            for z in range(1,11,2):
                stone_piers.box(x,y-1.144,z,2.46,.017,.024,"slate")
    stone_piers = LandmarkMesh()
    for x in [-23.8,23.8]:
        stone_piers.box(x, 1.7, .30, 15.1, 7.3, 4.64, "stone")
        stone_piers.box(x, 1.7, 4.94, 15.6, 8.9, .42, "cream")
        stone_piers.box(x, -2.02, .30, 15.52, .48, .55, "slate")
        _strip_windows(stone_piers, rng, "south", x, -2.0, 1.24, 10.42, 2.68, 2, 9, .65)
        _strip_windows(stone_piers, rng, "north", x, 5.37, 1.32, 7.82, 2.14, 2, 7, .47)
    roof=[LandmarkMesh() for _ in range(3)]
    for z, w, dep, ht, mat in [
        (11.00,62.4,16.9,.45,"slate"), (11.45,64.1,17.4,.21,"concrete"),
        (11.66,65.1,18.3,.28,"slate"), (11.94,66.4,18.8,.29,"stone"),
        (12.23,66.9,19.5,.20,"slate"), (12.43,63.4,16.9,1.20,"dark"),
        (13.63,67.1,20.36,.27,"stone"), (13.90,67.3,20.85,.30,"slate")
    ]:
        roof[0 if z<12.43 else 1 if z<13.63 else 2].box(0,0,z,w,dep,ht,mat)
    for side in (-1,1):
        roof[2].box(0,side*10.445,13.93,67.48,.24,.203,'rim')
        roof[0].box(0,side*9.739,12.22,66.84,.139,.118,'goldline')
        roof[2].box(33.58*side,0,13.93,.19,20.89,.2,'rim')
    for j in range(21):
        y = (j-10)*.825
        roof[0].box(0,y,10.80,64.05,.26,.23,"wood")
    eaves=roof[1]
    for i in range(22):
        if i not in (7,8,9,10,11,12,13,14):
            eaves.box((i-10.5)*2.8,-8.56,12.62,2.16,.11,.73,"metal")
        for y in [-5.7, 5.7]:
            if i%2==0:
                roof[0].box((i-10.5)*2.76,y,10.76,1.30,.26,.04,"warm")
    eaves.box(0, -8.67, 12.40, 23.8, .19, 1.38,"dark")
    eaves.box(0, -8.785, 12.46, 23.35, .02, .035,"brass")
    eaves.box(0, -8.785, 13.60, 23.35, .02, .035,"brass")
    for i in range(116):
        eaves.box(-11.64+.201*i,-8.801,12.53,.022,.021,1.02,"metal")
    lights = LandmarkMesh()
    for x in [-34.4,34.4]:
        for y in [-13.4,13.0]:
            lights.cylinder(x,y,.05,.38,.50,"stone")
            lights.cylinder(x,y,.55,.171,7.17,"brass")
            lights.cylinder(x,y,6.45,.22,1.15,"warm")
            lights.cylinder(x,y,7.52,.62,.20,"brass")
            lights.cylinder(x,y,7.70,.47,.12,"warm")
            lights.cylinder(x,y,7.82,.094,1.19,"brass")
            for k in range(5):
                lights.cylinder(x,y,8.05+.12*k,.21,.036,"metal")
    for side in (-1,1):
        for x in range(14,32,2):
            lights.cylinder(side*x,-10.3,0,.24,.62,"stone",8)
        _rail(lights,side*33 if side<0 else 13.8,side*13.8 if side<0 else 33,8.45,.16,.91)
    detail.south(ground,stone_piers,roof[0],pillars)
    ordered=[-15,15,-20.3,20.3,-25.1,25.1,-29.8,29.8]
    pieces=[("场地与柱脚",ground)]+[("门柱 %02d"%(i+1),pillars[x]) for i,x in enumerate(ordered)]
    pieces+=[("门卫室",stone_piers),("下檐与梁",roof[0]),("牌匾与中梁",roof[1]),("挑檐压顶",roof[2]),("庭院路灯",lights)]
    return pieces, [("正门题字", "桂林理工大学", (0,-8.87,13.07), 17.85, "gold")]


def _east():
    # The stone is on the median. The twin piers run along the carriageway.
    # Comparing the oblique angles in 1, 4, 5, 6, 7 and 11 fixes the orientation.
    rng=random.Random(1607)
    forecourt = LandmarkMesh()
    _paver_grid(forecourt,10.06,24.78,-5.24,6.34,.097,2.1)
    _paver_grid(forecourt,-25.03,-10.07,-5.3,6.34,.103,2.1)
    forecourt.box(0,2.21,.059,5.75,4.81,.322,"stone")
    forecourt.box(0,2.21,.376,5.54,4.718,.081,"green")
    tower=LandmarkMesh()
    x=11.36
    for direction in [-1,1]:
        y=direction*2.293
        tower.box(x,y,.055,1.14,1.19,12.254,'slate')
        tower.box(x-.602,y,.149,.106,.984,12.036,'steel')
        tower.box(x-.667,y,.226,.069,.096,11.769,'rim')
        tower.box(x,y+.609*direction,.178,.668,.067,12.04,'plaster')
        tower.box(x,y+.664*direction,.216,.393,.041,11.904,'white')
        for q in (-1,1):
            tower.box(x+q*.378,y+.67*direction,.128,.071,.052,12.15,'metal')
        for h in range(1,13):
            tower.box(x-.616,y,h,.09,1.046,.029,'metal')
    tower.box(x,0,11.596,1.128,5.707,.73,'slate')
    tower.box(x-.651,0,11.628,.076,4.689,.095,'rim')
    tower.box(x-.604,0,12.206,.079,5.735,.111,'alloy')
    tower.box(x+.566,0,11.629,.061,4.599,.087,'rim')
    lodge=LandmarkMesh()
    # North portico with dark fins, louvered panels and small glazed guard room.
    lodge.box(18.86,.367,.12,8.52,5.1,3.719,'white')
    lodge.box(18.21,.376,3.76,10.52,5.28,.627,'metal')
    _strip_windows(lodge,rng,'south',18.836,-2.253,1.11,8.26,1.914,1,8,.35)
    _strip_windows(lodge,rng,'west',.376,14.511,1.11,4.42,1.913,1,6,.47)
    for x in [16.4,18.614,20.828,23.042]:
        for y in [-2.504,2.799]:
            lodge.box(x,y,.119,.713,1.104,5.79,'slate')
            lodge.box(x,y,5.88,.816,1.269,.192,'steel')
            for n in range(8):
                lodge.box(x,y+math.copysign(.559,y),.744+n*.653,.718,.046,.026,'dark')
        lodge.box(x,.12,5.44,.773,6.45,.51,'slate')
    for x in [17.47,19.72,21.94]:
        for y in [-2.382,2.979]:
            for n in range(12):
                lodge.box(x,y,3.388+n*.131,1.59,.188,.066,'wood')
    lodge.box(15.85,0,3.719,14.61,4.934,.692,'slate')
    lodge.box(15.85,0,3.649,14.63,4.936,.088,'plaster')
    for y in [-2.472,2.472]:
        lodge.box(15.84,y,3.723,14.648,.081,.075,'rim')
        for j in range(23):
            lodge.box(8.962+j*.625,y,3.831,.021,.055,.576,'metal')
        lodge.box(14.04,y,3.021,4.034,.079,.631,'dark')
        for k in range(28):
            lodge.box(12.232+.135*k,y*1.022,3.218,.097,.022,.037,'gate_red')
    for x in [9.18,10.13,12.96,14.131]:
        for y in [-1.262,1.223]:lodge.box(x,y,3.607,.291,.322,.06,'warm')
    for i in range(3):
        x=12.01+1.013*i
        lodge.box(x,.33,.13,.245,2.67,1.136,'steel')
        lodge.box(x,.33,1.253,.28,2.693,.103,'alloy')
        lodge.box(x,-.962,1.235,.227,.072,.126,'beacon')
    # The opposite foot gate has a sequence of upturned, pale-edged eaves.
    lodge.box(-21.418,.28,.11,6.229,6.243,3.057,'slate')
    lodge.box(-22.346,4.252,.08,4.23,1.798,3.33,'slate')
    _strip_windows(lodge,rng,'north',-20.28,3.473,.98,3.52,1.43,1,4,.361)
    _strip_windows(lodge,rng,'east',-.09,-18.233,1.01,4.598,1.56,1,5,.34)
    for x in (-17.886,-11.717):
        for y in (-2.771,2.843):
            lodge.box(x,y,.1,.699,.766,3.7,'slate')
            lodge.box(x,y,.106,.862,.912,.433,'alloy')
    lodge.box(-15.33,-2.11,3.244,8.712,1.615,.511,'slate')
    lodge.box(-15.34,-2.934,3.497,8.78,.149,.19,'plaster')
    for i in range(3):
        yy=-3.544+i*3.141
        def pos(t,a,b):
            return (-24.96+13.82*t,yy+a,3.598+i*.384+1.655*(1-t)**3+.16*t*t+b)
        for k in range(18):
            r=k/18;t=(k+1)/18
            for z,ma in [(.0,'slate'),(.452,'metal')]:
                face=[pos(r,0,z),pos(t,0,z),pos(t,3.073,z),pos(r,3.073,z)]
                lodge.face(face if z else face[::-1],ma)
            for s in [0,3.073]:
                lodge.face([pos(r,s,0),pos(t,s,0),pos(t,s,.464),pos(r,s,.464)],'plaster')
                lodge.beam(pos(r,s,.444),pos(t,s,.444),.097,'rim')
        for j,x0 in enumerate([.164,.484,.765,.95]):
            x,y,z=pos(x0,.178,.44)
            lodge.cylinder(x,y,z,.043,1.481,'metal',6)
            tint=['red','gold','gate_red','rubine'][(i+j)%4]
            for k in range(7):
                def flag(q,r):
                    return (x-q*.635,y+.16*math.sin(3.1*q+.68*i+j)+.046*math.sin(q*7+r),z+1.47-.922*r-.189*q)
                lodge.face([flag(k/7,0),flag(k/7,1),flag((k+1)/7,1),flag((k+1)/7,0)],tint)
    for i in range(4):lodge.box(-12.2-i*1.048,.32,.073,.293,2.007,1.072,'metal')
    boulder=LandmarkMesh()
    ring_data=[(.441,1,1),(.764,1,1),(1.89,.98,.963),(2.087,.928,.916),
               (2.281,.854,.777),(2.49,.513,.596)]
    layers=[]
    for z,mx,my in ring_data:
        layer=[]
        for i in range(20):
            a=math.tau*i/20
            uneven=1+.09*math.cos(3*a)+.06*math.sin(5*a)
            layer.append((2.816*mx*math.cos(a)*uneven,.969+1.312*my*math.sin(a)*uneven,
                          z+.073*math.sin(i*.414)))
        layers.append(layer)
    boulder.face(layers[-1],"granite")
    for low,high in zip(layers,layers[1:]):
        for i in range(len(low)):
            j=(i+1)%len(low)
            boulder.face([low[i],low[j],high[j],high[i]],"granite")
    _rail(boulder,-22.3,-13.8,4.65,.09,.96)
    _rail(boulder,13.07,21.54,4.42,.09,.96)
    detail.east(forecourt,lodge,tower,boulder)
    return [
        ("入口与中央花坛",forecourt),("纵向双柱门塔",tower),
        ("门卫与双侧挑檐",lodge),("校名石与护栏",boulder)
    ], [("校名石题字", "桂林理工大学", (0,-.496,1.464),4.54,"gate_red")]


def _library():
    rng = random.Random(1602)
    stairs = LandmarkMesh()
    _paver_grid(stairs,-35,35,-64,-41,.06,3.8)
    _paver_grid(stairs,-40.5,40.5,-41,-34,3.46,3.9)
    for i in range(19):
        # Front stair apron. The shorter upper run meets the second floor lobby.
        y = -59.0+.95*i
        w = 58.2-i*.47
        stairs.box(0,(y-40)/2,0,w,-40-y,.19*(i+1),"stone")
        stairs.box(0,y+.024,.19*(i+1)-.027,w+.05,.10,.032,"slate")
    for x in [-23.94,-8,8,23.94]:
        for i in range(18):
            y1=-58.75+.95*i
            y2=y1+.95
            stairs.beam((x,y1,.34+.19*i),(x,y2,.53+.19*i),.31,"cream")
    for x in [-30.3,30.3]:
        stairs.box(x,-46,.1,3.8,13.8,.47,"stone")
        stairs.box(x,-46,.57,3.45,13.41,.10,"green")
        stairs.box(x,-44.5,2.38,1.88,3.1,.24,"concrete")
        for j in range(3):
            stairs.cylinder(x,-44.5+j*.7,2.61,.39,.39,"green",12)
    stairs.box(0,-38.5,0,81,5.4,3.5,"stone")

    walls = LandmarkMesh()
    # Perimeter wings leave a genuine rectangular atrium instead of a flat slab.
    for sign in (-1,1):
        x=sign*31.85
        _walls(walls,rng,x,0,9.25,73.6,0,7,4.35,"campustile",
               window_ratio=(.94,.39),glazing=.27)
        walls.box(sign*25.33,-33.1,0,4.35,8.5,30.43,"campustile")
        walls.box(x,-36.95,.1,9.65,1.08,11.86,"stone")
        for strip in [-2.9,-1.15,.88,2.83]:
            _strip_windows(walls,rng,"south",x+strip,-37.49,1.42,.88,8.94,3,1,.50)
    _walls(walls,rng,0,31.0,54.44,11.8,0,7,4.35,"campustile",glazing=.27)
    for sign in [-1,1]:
        walls.box(sign*35.4,0,28.96,2.08,74.18,1.49,"stone")
    walls.box(0,0,1.03,56.9,54.1,.16,"paving")
    for x in [-27.2,27.2]:
        for y in range(-23,27,7):
            walls.box(x,y,.99,1.48,1.63,18.3,"stone")
    for y in [-28,28]:
        walls.box(0,y,18.26,55.7,2.67,.68,"concrete")
    for x in [-27,27]:
        walls.box(x,0,18.26,2.42,57,.68,"concrete")

    piers = LandmarkMesh()
    # Four protruding full-height piers wrap the near-square building.
    for x in [-18.80,18.80]:
        for y in [-36.5,36.5]:
            piers.box(x,y,0,9.74,9.88,31.0,"stone")
            piers.box(x,y,31.0,10.45,10.35,.43,"cream")
            for z in range(1,31,2):
                piers.box(x,y-4.954,z,9.69,.035,.038,"slate")
                piers.box(x,y+4.954,z,9.69,.035,.038,"slate")
            outer = "south" if y < 0 else "north"
            edge = y+math.copysign(4.98,y)
            for x1 in [x-2.0,x+1.56]:
                piers.panel(x1,edge+math.copysign(.034,y),.84,1.58,28.28,.045,"slate",outer)
                for f in range(7):
                    _strip_windows(piers,rng,outer,x1,edge,1.19+4.13*f,1.49,2.12,2,1,.42)
                    piers.panel(x1,edge,1.0+4.13*f,1.60,.19,.3,"cream",outer)
    for face_in, side in [(-1,"west"),(1,"east")]:
        for y in [-19.0,19.1]:
            x=face_in*36.46
            piers.box(x,y,0,10.02,10.69,30.95,"stone")
            piers.box(x,y,30.95,10.48,11.29,.43,"cream")
            edge=x+face_in*5.00
            for y1 in [y-1.70,y+1.64]:
                for f in range(7):
                    _strip_windows(piers,rng,side,y1,edge,1.23+4.05*f,1.42,2.18,2,1,.30)

    portico = LandmarkMesh()
    portico.box(0,-31.54,23.25,28.0,10.2,7.19,"stone")
    portico.box(0,-31.54,30.44,29.3,10.7,.45,"cream")
    portico.box(0,-36.72,22.94,28.6,.38,.42,"slate")
    portico.box(0,-36.9,23.48,26.5,.42,.26,"metal")
    for x in [-9.8,-1.2,8.4]:
        _strip_windows(portico,rng,"south",x,-36.67,25.25,6.6,2.91,2,4,.32)
        portico.box(x,-36.93,24.78,6.94,.46,.12,"concrete")
    for x in [-13.48,13.48]:
        portico.box(x,-32.3,3.41,1.45,8.92,19.93,"slate")
    glass_court = LandmarkMesh()
    glass_court.box(0,-29.47,3.45,27.42,.81,19.85,"dark")
    _strip_windows(glass_court,rng,"south",0,-29.93,6.78,27.12,15.92,7,16,.47,True)
    _strip_windows(glass_court,rng,"south",0,-29.97,3.79,22.62,2.67,2,12,.62)
    for i in range(17):
        glass_court.box(-13.54+i*27.08/16,-30.33,6.58,.075,.15,16.23,"metal")
    for j in range(8):
        glass_court.box(0,-30.34,6.78+j*2.275,27.31,.13,.087,"metal")
    for x in [0,-5.7,5.7]:
        glass_court.box(x,-30.27,3.62,3.72,.23,2.91,"glass")
        for j in [-1,0,1]:
            glass_court.box(x+j*1.77,-30.43,3.66,.102,.11,2.78,"brass")
        glass_court.box(x,-30.4,6.55,3.75,.44,.17,"cream")
    for x in [-11.6,11.6]:
        glass_court.box(x,-34.2,3.42,.59,.46,2.83,"concrete")
    glass_court.box(0,-33.16,6.25,26.72,6.4,.21,"concrete")
    glass_court.box(0,-36.49,6.36,26.80,.24,.14,"slate")
    for i in range(10):
        glass_court.box((i-4.5)*2.42,-35.82,6.214,1.1,.37,.036,"warm")
    for z in [8.36,12.51,16.72,20.91]:
        glass_court.box(0,-30.386,z,27.23,.093,.222,"slate")
        glass_court.box(0,-30.435,z+.214,27.18,.071,.061,"opal")
    for side in [-1,1]:
        glass_court.box(side*13.39,-36.834,3.51,.1,.049,19.41,"goldline")
        piers.box(side*23.57,-41.48,.8,.108,.096,29.89,"goldline")
        piers.box(side*13.99,-41.48,.8,.108,.096,29.89,"goldline")
    portico.box(0,-36.93,22.86,28.05,.212,.123,"rim")
    for sign in (-1,1):
        walls.box(sign*31.82,-37.57,30.36,9.5,.165,.197,'rim')
        walls.box(sign*36.642,0,30.36,.196,73.64,.211,'rim')
        piers.box(sign*18.8,-41.63,30.83,10.3,.19,.201,'rim')
    roof = LandmarkMesh()
    # Two distinct glazed wells visible in the school overhead photography.
    for x in [-11.55,11.55]:
        roof.box(x,1.1,25.9,19.34,28.6,.44,"slate")
        roof.box(x,1.1,26.34,18.62,27.86,.125,"glass")
        roof.box(x,1.1,26.46,18.21,27.03,.101,"cyan")
        for i in range(13):
            roof.box(x-9.08+i*1.51,1.1,26.57,.087,27.14,.085,"metal")
        for i in range(16):
            roof.box(x,-12.49+i*1.815,26.56,18.28,.074,.084,"metal")
    for x in [-23.8,23.8]:
        roof.box(x,2,26.13,3.7,54.9,.45,"stone")
        roof.box(x,2,26.57,3.2,54.3,.14,"concrete")
    roof.box(0,1.1,26.02,3.95,56.5,.52,"stone")
    for x in [-24.8,24.8]:
        for y in [-28.17,29.13]:
            roof.box(x,y,30.44,3.02,4.12,.62,"concrete")
    detail.library(stairs,piers,portico,glass_court)
    return [
        ("入口大台阶",stairs),("砖色两翼与侧立面",walls),("灰石竖向塔柱",piers),
        ("入口深檐",portico),("门厅玻璃幕墙",glass_court),("双联采光顶",roof)
    ], [("入口题字","图书馆",(0,-30.46,7.89),8.28,"gold")]


def _museum():
    """Northwest entry. The recess and rear wings follow relation 20155478 in local metres."""
    rng = random.Random(1603)
    plaza, flanks, inner, curtain = [LandmarkMesh() for _ in range(4)]
    gx=-18.05
    _paver_grid(plaza,-36,-6,-37,-16,.13,2.1)
    for j in range(3):
        plaza.box(gx,-24.3+j*.47,.11,13.7-j*.2,1.67-.18*j,.135*(j+1),'concrete')
        plaza.box(gx,-25.1+j*.56,.22+.135*j,13.73-j*.2,.04,.031,'white')
    # Plinths and faceted specimens on both sides of the entry.
    for i,(x,y) in enumerate([(-26.6,-26.4),(-28.5,-26.45),(-30.6,-26.5),(-12.2,-26.1),(-12.2,-28.3),(-12.2,-30.5),(-12.2,-32.6)]):
        size=1.44+.21*rng.random()
        plaza.box(x,y,.13,size,size,.26,'slate')
        ring=[]
        for j in range(7):
            a=math.tau*j/7
            r=rng.uniform(.37,.71)
            ring.append((x+r*math.cos(a),y+r*math.sin(a),.381))
        top=[((u-x)*.74+x+.09,(v-y)*.74+y-.08,rng.uniform(.71,1.29)) for u,v,h in ring]
        for j in range(7):
            plaza.face([ring[j-1],ring[j],top[j],top[j-1]],'stone' if j%3 else 'slate')
            plaza.face([top[j-1],top[j],(x,y,1.21+.231*(i%3))],'stone')
        plaza.box(x,y-size*.5-.035,.218,.36,.078,.147,'brass')
    # The ivory wing on the left has open balustrades, four windows per floor.
    _walls(flanks,rng,-31.44,-5.95,11.36,35.6,0,6,3.98,'plaster',(.56,.57),.22)
    flanks.box(-31.44,-24.06,.12,11.39,.31,24.21,'plaster')
    flanks.box(-31.44,-24.31,.1,11.34,.26,.88,'terracotta')
    for x in [-36.94,-25.77]:
        flanks.box(x,-24.56,.04,.94,1.41,24.67,'brick')
        flanks.box(x,-25.29,.34,.19,.05,23.91,'terracotta')
    for floor in range(6):
        z=.12+floor*3.98
        for column in range(4):
            x=-35.31+2.58*column
            _strip_windows(flanks,rng,'south',x,-24.27,z+.9,1.33,1.97,1,2,.19)
            flanks.box(x,-24.42,z+2.24,1.44,.093,.069,'slab')
        if floor:
            flanks.box(-31.41,-24.79,z-.105,10.56,1.28,.173,'concrete')
            flanks.box(-31.41,-25.39,z+.932,10.55,.086,.093,'metal')
            flanks.box(-31.41,-25.375,z+.096,10.55,.076,.06,'steel')
            for j in range(57):
                flanks.box(-36.39+j*.178,-25.37,z+.15,.032,.066,.813,'steel')
    # Right wing and the blue "1" tower also visible from the alumni building.
    _walls(flanks,rng,4.91,-8.4,29.9,47.73,0,6,3.77,'plaster',(.61,.5),.17)
    flanks.box(-10.31,-23.77,0,.49,17.4,22.83,'plaster')
    flanks.box(-10.62,-23.85,.13,.31,17.26,.91,'brick')
    for row in range(2):
        for j in range(9):
            flanks.box(-10.574,-31.8+j*.703,2.03+row*.443,.055,.668,.392,'brass' if j%2 else 'slate')
    for x in [-3.23,5.78,14.61,19.5]:
        flanks.box(x,-32.64,.06,.94,.78,23.2,'brick')
        flanks.box(x,-33.04,.22,.18,.044,22.77,'terracotta')
    # Dormer, horizontal vents, vertical ribbons and the recessed windows.
    cx=-6.93
    flanks.box(cx,-28.8,.015,7.15,7.66,23.03,'plaster')
    flanks.box(cx,-32.69,.2,6.99,.23,19.67,'dark')
    for floor in range(5):
        z=floor*3.79+.18
        _strip_windows(flanks,rng,'south',cx,-32.82,z+.29,5.08,3.25,2,4,.37)
        flanks.box(cx,-33.04,z+.09,5.31,.4,.349,'white')
        flanks.box(cx,-33.05,z+1.246,5.21,.07,.07,'metal')
        for q in range(25):
            flanks.box(cx-2.44+q*.204,-33.045,z+.42,.036,.035,.831,'steel')
    for x in [cx-3.035,cx+3.035]:
        flanks.box(x,-32.85,.13,1.12,.96,22.4,'brick')
        flanks.box(x,-33.363,.4,.37,.036,21.98,'terracotta')
    flanks.box(cx,-32.85,19.448,5.02,.428,3.17,'plaster')
    flanks.box(cx,-29.3,22.59,6.91,7.8,1.43,'dark')
    for j in range(5):
        flanks.box(cx,-29.3,22.658+j*.247,7.058,7.929,.075,'steel')
    flanks.box(cx,-29.3,23.984,7.81,8.56,.26,'white')
    flanks.box(cx,-29.3,24.25,7.54,8.3,.103,'stone')
    apex=(cx,-29.3,25.89)
    corners=[(cx+dx*3.59,-29.3+dy*3.96,24.31) for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    for j,a in enumerate(corners):
        flanks.face([corners[j-1],a,apex],'panel')
        flanks.beam(a,apex,.1,'slab')
    disc=[(cx+.706*math.cos(math.tau*j/32),-33.12,21.26+.706*math.sin(math.tau*j/32)) for j in range(32)]
    flanks.face(disc,'seatsB')
    flanks.box(cx,-33.171,20.80,.157,.038,.933,'white')
    flanks.box(cx,-33.172,20.80,.443,.042,.084,'white')
    flanks.beam((cx-.189,-33.176,21.58),(cx,-33.176,21.69),.096,'white')
    # The three back wings leave an actual central court in the roof.
    _walls(inner,rng,-11.6,9.79,52.1,10.62,0,6,3.88,'cream',(.77,.53),.19)
    def wing(x1,y1,x2,y2,depth):
        sub=LandmarkMesh()
        _walls(sub,rng,0,0,math.hypot(x2-x1,y2-y1),depth,0,6,3.88,'plaster',(.81,.51),.21)
        a=math.atan2(y2-y1,x2-x1)
        n=len(inner.vertices)
        inner.vertices.extend([(u*math.cos(a)-v*math.sin(a)+(x1+x2)/2,u*math.sin(a)+v*math.cos(a)+(y1+y2)/2,z) for u,v,z in sub.vertices])
        inner.faces.extend(tuple(j+n for j in face) for face in sub.faces)
        inner.surfaces.extend(sub.surfaces)
        inner.material_keys=list(dict.fromkeys(inner.material_keys+sub.material_keys))
    wing(-32.68,7.41,4.9,50.83,13.27)
    wing(-3.74,50.5,46.6,6.76,13.17)
    wing(21.3,3.9,43.6,9.8,10.7)
    inner.box(-18.05,-6.14,0,15.88,22.16,19.65,'slab')
    inner.box(-18.05,-6.14,19.65,15.49,21.82,.38,'roof')
    for j in range(6):
        x=-23.1+j*2.02
        inner.box(x,-4.26,20.03,1.81,14.8,.18,'prism')
        inner.box(x,-4.26,20.208,.065,14.91,.068,'metal')
    for k in range(7):
        inner.box(-18.05,-11.6+k*2.45,20.211,12.27,.065,.066,'metal')
    # Recessed curtain wall and doubled-height glazed foyer.
    _strip_windows(curtain,rng,'south',gx,-17.29,.21,14.98,20.47,19,12,.24,True)
    _strip_windows(curtain,rng,'west',-19.96,-25.587,.15,5.51,20.41,19,5,.24,True)
    _strip_windows(curtain,rng,'east',-20.2,-10.51,.15,5.82,20.41,19,5,.24,True)
    _strip_windows(curtain,rng,'south',gx,-20.3,.22,14.98,20.47,19,12,.24,True)
    for y in [-20.47,-20.51]:
        curtain.box(gx,y,20.73,15,.07,.112,'beacon')
    for x in [-25.49,-10.61]:
        curtain.box(x,-20.536,.23,.071,.089,20.52,'beacon')
    curtain.box(gx,-22.06,.22,15.29,3.44,7.17,'dark')
    _strip_windows(curtain,rng,'south',gx,-23.82,.27,15.34,6.95,5,10,.23,True)
    curtain.box(gx,-23.87,7.27,15.49,.215,.173,'white')
    for j in range(6):
        x=gx+(j-2.5)*1.198
        curtain.box(x,-24.18,.5,1.165,.159,3.068,'glass')
        for dx in [-.578,.578]:curtain.box(x+dx,-24.256,.43,.068,.084,3.126,'brass')
        curtain.box(x,-24.3,2.93,1.18,.097,.063,'brass')
        curtain.box(x-.398,-24.326,1.33,.047,.094,.653,'gold')
    curtain.box(gx,-24.178,3.469,8.532,.391,.582,'dark')
    curtain.box(gx,-24.401,3.507,7.144,.049,.044,'gate_red')
    curtain.box(gx,-25.382,4.177,10.577,2.864,.158,'glass')
    for j in range(11):
        x=gx+(j-5)*1.045
        A=(x,-23.994,4.931)
        B=(x,-26.837,4.093)
        for p,q,w in [(A,B,.066),(B,(x,-23.999,4.093),.057),(A,(x,-24.65,7.107),.033)]:
            curtain.beam(p,q,w,'white')
        if j<10:
            curtain.beam(A,(x+1.045,-26.837,4.093),.05,'cream')
            curtain.beam(B,(x+1.045,-26.837,4.093),.062,'white')
    curtain.box(gx,-26.812,4.433,10.57,.087,.063,'warm')
    return [('岩石标本与台阶',plaza),('连廊与一号塔楼',flanks),('逸夫楼围合庭院',inner),
            ('蓝色玻璃入口',curtain)],[('博物馆题字','地质博物馆',(gx,-20.717,9.58),9.38,'gold')]



_MODELS = {
    "south": ("01 南门", _south),
    "library": ("02 图书馆", _library),
    "museum": ("03 地质博物馆", _museum),
    "east": ("07 东门", _east),
}


def build_landmark(key, origin, angle, style):
    """Build the landmark and return its independently animatable objects."""
    label, make_parts = _MODELS[key]
    collection = bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(collection)
    chunks, signs = make_parts()
    objects = [
        model.add(f"{label}｜{part}", origin, angle, style, collection)
        for part, model in chunks
    ]
    for name, title, xyz, width, material in signs:
        obj = _lettering(f"{label}｜{name}", title, xyz, width, origin, angle,
                         style, collection, material)
        if obj:
            objects.append(obj)
    if key=='south':
        # The reconstructed eaves span 7.22 SfM units. An estimated 7.98 m/unit
        # gives 57.6 m across and 15.5 m to the top, against the road and campus map.
        for obj in objects:
            if obj.type=='MESH':
                obj.scale=(.856,.864,1.091)
            elif obj.type=='FONT':
                obj.location.x=origin[0]+(obj.location.x-origin[0])*.856
                obj.location.y=origin[1]+(obj.location.y-origin[1])*.864
                obj.location.z=origin[2]+(obj.location.z-origin[2])*1.091
                obj.scale.x*=.882
                obj.scale.y*=1.083
    collection["建模依据"] = {
        "south": "原图 #212–230，15 个机位约束楼门比例，校方南门与地图辅助定向",
        "library": "原图 #63–103、校方鸟瞰照、OpenStreetMap way 1472869635",
        "museum": "原图 #23–27、OpenStreetMap relation 20155478",
        "east": "原图 #1、4–9 匹配位置，#10–12 核对挑檐、门塔与中间绿带",
    }[key]
    return objects
