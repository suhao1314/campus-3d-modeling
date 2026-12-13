"""Store the original soundtrack, shot notes and attribution inside a portable scene."""
from pathlib import Path
import bpy as b, sys, json, os
base=Path(__file__).parent.resolve()
s=b.context.scene
out=base/'雁山飞行·霞光_可编辑.blend'
wave=base/'追风.wav'
ed=s.sequence_editor_create()
if not list(ed.strips):
    strip=ed.strips.new_sound('追风 · 原创配乐',str(wave),channel=1,frame_start=1)
else:strip=list(ed.strips)[0]
assert strip.type=='SOUND'
if not strip.sound.packed_file:strip.sound.pack()
strip.sound.filepath='//追风.wav'
s.sync_mode='AUDIO_SYNC'
s.render.use_sequencer=False
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.filepath='//frames/ys_'
s.render.image_settings.compression=28
s.render.fps=24
s.render.fps_base=1.
s.use_preview_range=False
s.frame_set(1)
s['片名']='雁山飞行'
s['配乐']='追风 · 原创音乐，48 kHz 双声道'
s['成片']='1920 × 1080 · 24 帧/秒 · 25 秒 · 1 至 600 帧'
s['地图']='© OpenStreetMap contributors · https://www.openstreetmap.org/copyright'
s['地形']='Mapzen Terrain Tiles · https://registry.opendata.aws/terrain-tiles/ · SRTM data courtesy of the U.S. Geological Survey'
s['说明']='时间线按标记自动换机位。建筑牌匾是场景的一部分，动态地标签、色彩表与署名在后期工程中。'
for f in b.data.fonts:
    if f.packed_file:
        f.filepath=('//fonts/' if '西文' in f.name else '//work/')+Path(f.filepath).name
for i in b.data.images:
    if i.packed_file and i.name.startswith(('Cloudscape',)):
        i.filepath_raw='//'+Path(i.filepath_raw).name
    elif i.packed_file:i.filepath_raw='//work/lighting.png' if i.name.startswith('校内照明') else '//work/district.png'
info=b.data.texts.new('请先读我 · 雁山飞行')
info.write("""雁山飞行  /  桂林理工大学雁山校区

影片设定为从南门入校，从东门离校。按空格播放。Shift + 左方向键回到开头。
默认实体彩色视图方便修改模型。按 F12 可看到当前帧的材质、灯光及合成辉光。
第 120 帧是白模鸟瞰，第 121 帧是同机位落日全彩。第 470 帧是夜景全图。
文字标记自动绑定十四台摄像机。随意拖动时间线可切换镜头。
各地标、道路、林荫、山体与制图线稿在单独的集合中。
节点组「01 · 白模切换与日夜变化」控制白模和日夜过渡。
3D 场景已内嵌建筑题字、灯光纹理和配乐。音乐置于视频序列编辑器的第 1 轨。
正式影片还用了源码包中的调色表、动态书法地标签和全景路线，单帧渲染不含这些后期层。

镜头范围
0001–0024    南门 · 构件下落
0025–0060    沿路装配教学楼、宿舍区
0061–0090    图书馆 · 主体、幕墙、采光顶
0091–0160    翻越校区 · 120 / 121 白模与霞光匹配剪辑
0161–0220    穿过南门，沿中轴飞到图书馆
0221–0260    图书馆
0261–0300    逸夫楼地质博物馆
0301–0340    校友之家，文化活动中心
0341–0380    新体育馆
0381–0440    直道低飞和西看台升空
0441–0500    雁山全景
0501–0540    经过东门离校
0541–0600    从外侧回望校名石与门塔

夕照使用参考雁山实拍生成的宽幅云景，教学版使用同一云景作环境光，叠加三维山体和灯光。
人物以形态键驱动步态，行道树在几何节点中随时间摆动。相机焦距、位置与旋转已烘成关键帧。
模型按现场照片、校方资料和开放地理数据重建。照片无可用 GPS。
东门与南门沿道路估放，相对比例结合 7 个东门机位和 15 个南门机位推定。校友之家按第 56–62 张的相对机位、丹枫路和逸夫楼塔楼估放。建筑高度、背面、屋顶、园林和夜间照明含艺术处理。
模型用于画面表现，不作测绘或导航依据。
© OpenStreetMap contributors · https://www.openstreetmap.org/copyright
Mapzen Terrain Tiles · https://registry.opendata.aws/terrain-tiles/
SRTM data courtesy of the U.S. Geological Survey
建筑题字使用 Ma Shan Zheng 及 Noto Serif SC 字体子集，遵循 SIL OFL 1.1。""")
license=b.data.texts.new("Ma Shan Zheng · SIL Open Font License")
license.write((base/'licenses/MaShanZheng-OFL.txt').read_text())
license=b.data.texts.new("Noto Serif SC · SIL Open Font License")
license.write((base/'licenses/NotoSerifSC-OFL.txt').read_text())
b.ops.file.make_paths_relative()
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
print('PACKED',out.stat().st_size,strip.duration,strip.sound.packed_file.size,flush=True)
