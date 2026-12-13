# 雁山飞行重建练习

### 起跑

练习包随 Skill 一起复制。以下命令在解压目录执行，两个 Skill 是同级目录。若用本机安装版，先切到它们的父目录。路径含空格时保留引号。示例用 macOS 的终端，实测 Blender 5.3.1、Python 3.12、NumPy 2、Pillow、FFmpeg 7.1 和 clang++。其他系统未验。先用现成环境，缺库时可在自己的虚拟环境中装 `numpy pillow`。检查 `ffmpeg -filters` 中的 ass、lut3d、exposure 和 `ffmpeg -encoders` 中的 libx264、aac。EEVEE 渲染还需要可用的图形设备。

```sh
export BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
export FFMPEG="$(command -v ffmpeg)"
python3 -c 'import numpy, PIL'
"$BLENDER" -v
"$FFMPEG" -version
command -v clang++
python3 campus-3d-modeling/scripts/rebuild.py pair "./练习一"
```

若提示 No module named numpy 或 PIL，先检查 `python3 -c "import sys; print(sys.executable)"`。可用已带依赖的解释器绝对路径替换下面每个 python3。若要新建隔离环境，在项目外运行 `python3 -m venv .venv`、`source .venv/bin/activate`、`python3 -m pip install numpy pillow`，然后重新检查导入。

FFmpeg 放在别处就将 FFMPEG 设为实际可执行文件路径。输出目录须为新路径，放在 Skill 外。脚本复制模板再操作，不改安装文件。只需可编辑模型或暂时没有 GPU，可将 `pair` 换成 `scene`。出现 Metal device unavailable 时先确认本机图形设备与执行环境，保留已经生成的工程。检查输出后，继续同一次构建可用下面的命令。

```sh
python3 campus-3d-modeling/scripts/rebuild.py film "./练习一" --resume
python3 ai-video-editing/scripts/flight_mix.py "./练习一/原图云霞版/雁山飞行·原图云霞_仅音效.mp4" "./练习混音" --stems "./练习一/work/audio"
```

- `scene` 输出 `雁山飞行·霞光_可编辑.blend` 和 `work/audio`。打开工程，看时间线的 14 台相机，拖到 120、121、390、470。打包了字体、环境纹理和原创《追风》。F12 显示三维场景。片中原图云霞、字幕和地图线在后期合成。
- `pair` 另出 `work/skycut/0120.png` 与 `0121.png`。上半部从暗底变为层云、太阳压在峰顶，校舍边缘不跳。脚本核对镜头参数、透明区和原图像素。这里是合成中间帧，白模尚未套片头调色。
- `film` 渲染 1–104、441–600 常规帧，105–120 留移轴准备，121–440 输出透明前景，最后合成、叠字、加音效。检查 `原图云霞版` 下的 25 秒 MP4，末段地图须保留署名。完整渲染会产生数 GB 缓存，先用两帧估算时间和空间。第二条命令需要剪辑 Skill，交独立的配乐和成片。
- `--resume` 只用于自己未改动的工程。源文件或打包场景变更会拒绝续跑。更换软件、渲染设置、光照、贴图或镜头时换新目录。勿把其他版本同名 PNG 放进缓存。内容被破坏但文件头尾完好的帧仍需逐帧看。

### 从实测结果倒查

在 Blender 5.3.1 重建后，按缩放到位的楼群部件计数，30、50、78、120 帧分别为 11、149、283、624。624 是部件数。390 和 391 帧跑者位置与形态键时间都变化。夜景至少有 23 帧七个标签同时可见，本例实测 35 帧。导出前 121 帧顶部 625 行与原图相应区域相同，320 帧天空覆盖日志末列应全为 0。改场地后用自己的真值，勿照搬数量。

### 素材边界

教学版用一张已确认的生成云景同时参与环境与合成，原片还用三张实拍作环境参考，两者的反射细节可能不同。未附原始人物照片、商业音乐或软件账号。校园模型为艺术重建，南门、东门、校友之家估放，背面、屋顶、高度、照明含推定。原始地图取证链接见 `assets/yanshan/geography.json` 的 sources 字段，未附卫星底图。保留 © OpenStreetMap contributors 及 https://www.openstreetmap.org/copyright 标注，OSM 数据及其衍生数据库按 ODbL 1.0 处理。地形来自 Mapzen Terrain Tiles / USGS，详见 terrain.json。Ma Shan Zheng 和 Noto Serif SC 字体子集随附各自 OFL 文件。分享前单独核对素材与用途许可。
