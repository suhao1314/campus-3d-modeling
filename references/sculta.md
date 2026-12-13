# 小模型直接用 Sculta

普通静态物件、规则建筑、白模与批量变体默认从 Sculta 开始，在这里交付可修改的 .sculta 源、GLB 和 PNG 预览。可用布尔、圆柱、挤出、阵列和倒角，复杂形状直接写 Sculta-Pipe。只交静态模型时不必开 Blender。若用户指定其他格式、原生工程或工具，按指定目标做。

## 最短练习

先在新工作目录设置 SK 指向建模 Skill。需要已安装的 sculta。Mac 示例用官方 npm 跨平台 CLI，实测 0.4.6。运行 `sculta --version`，找不到时确认 PATH 和 Node（本版要求 Node 18+）。新机器获得安装授权后可用 `npm install --global --prefix "$HOME/.local" --ignore-scripts sculta-3d@0.4.6`，确保 ~/.local/bin 在 PATH。只使用命令行即可，无须注册 MCP 或启动服务。

```sh
SK="$HOME/.codex/skills/campus-3d-modeling"
sculta eval --strict --scene --out arch.glb --render arch.png --view iso "$SK/assets/sculta/arch.sculta"
python3 "$SK/scripts/sculta_site.py" "$SK/assets/sculta/gate.json" "门楼练习" --view quad
```

第一个练习用布尔开门洞。第二个用 Python 3.9+ 标准库把已量好的几何输入写成模型，输出文件夹必须是新路径。可换成 `library.json`、`schools.json` 或 `assets/site-example.json`。每次输出包括 model.sculta、model.glb、preview.png 和 report.json。用 `sculta spec` 查本机语法。改尺寸后换名输出。

## 从尺寸表到实物

- 拿一张正面和一张斜角图，先锁单位、门洞、主轮廓和遮挡。拍照核位见[建模方法](model.md)。用 `assets/sculta/gate.json` 作为可修改的分件样例。三个校园例子均为演示用简化体块，教学楼使用近似 U 形，不能当作实测立面。地理数据来自教学包中的 geography.json，保留 © OpenStreetMap contributors 和 https://www.openstreetmap.org/copyright 标注。
- 每个 site 要有唯一 id、source 和 status（estimated 或 verified）、xy、rotation、parts。坐标单位米，X 东 Y 北 Z 上，局部正面朝 -Y，rotation 为逆时针度数。可改用 lonlat 加顶层 origin（经度、纬度），仅用于小范围近似。每项 parts 写 [部件名, 中心X, 中心Y, 底高, 宽, 深, 高]。名称用英文字母开头，拼接后只用字母、数字、下划线。颜色用 0 至 1 的 sRGB 三元组，color 为默认色，colors 按部件名覆盖。相机字段在静态导出时忽略。
- `box` 默认中心定位，转换脚本已把底高加半个高度并绕场地原点旋转。自写脚本时切穿实体的刀具体积要超过两侧边界，避免共面。多部件加 `--scene`，否则本版只导出最后修改的部件。--strict 校验各实体拓扑，多个实体相交并不等于一个可打印整体。打印前另做合并、壁厚与净空检查。
- 查看四视图、门洞净宽、屋盖厚度和地面接触。验证脚本对自身生成的盒体 GLB 逐节点解码顶点，应用缩放、旋转、平移后将 Y 向上坐标还原为 Z 向上。位置与外框容差为 1 mm，检查文件转换误差，不能证明原始测量精度。多个实例可能共用一张网格，单看网格局部范围会把左右门柱错判到同一处。

## 交给 Blender 的时机

需要沿用 .blend、装配动画、角色步态、相机穿越、烘焙、复杂材质和最终光影时，再将命名 GLB 单向导入工程副本。检查单位、朝向、节点变换、实例共享、颜色和枢轴，装配前将原点设回部件支点。场地坐标若已写入 GLB 就不再偏移。保留 Blender 主工程，避免把相机、材质网络与角色动画绕经几何工具。新项目可直接复用同一 site-example.json 跑 blockout.py 检查动态通道。

参考 [Sculta 官方仓库](https://github.com/wrong-nebula/sculta) 和 [格式说明](https://github.com/wrong-nebula/sculta/blob/main/docs/reference/language-and-formats.md)。
