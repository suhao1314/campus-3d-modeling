# 清单与增量构建

## 五分钟练习

Python 3.9+ 标准库。JSON 体块还需 [Sculta](sculta.md)，仅盘点已有自包含 GLB 时不用安装它。令 SK 指向本包根目录，命令在项目工作区运行。Windows 可换用对应的路径与解释器。开始前检查脚本和数据来源。

```sh
SK="$HOME/.codex/skills/campus-3d-modeling"
cp -R "$SK/assets/play" ./sample
python3 "$SK/scripts/batch.py" sample/batch.json ./build-demo --plan
python3 "$SK/scripts/batch.py" sample/batch.json ./build-demo --jobs 2
python3 "$SK/scripts/batch.py" sample/batch.json ./build-demo
python3 "$SK/scripts/test_batch.py"
```

用新目录承接 sample，不往已有同名目录里合并。第一次应有 3 个摆放点、1 个构建、108 个三角形，第二次 1 个缓存命中。把一个 at 改远只改摆放，改 portal.json 的高度才重建。将 limits.triangles 调到 2，三项都应拦下。恢复后再做[路线检查](game.md)。回归测试在临时目录实跑 100 个点、10 个变体、损坏恢复和错误隔离。

## 新建一批

- [batch.json](../assets/play/batch.json) 中 version 固定 1。id 用稳定的小写英文开头，允许小写字母、数字和下划线。source 是清单目录内相对路径，指向 [site JSON](sculta.md) 或内嵌资源 GLB。后者额外写 credit 和 status（estimated 或 verified）。一栋多人复用的楼写一次局部几何，摆放记录只改 id、at 和 yaw。大批量用脚本从表格生成清单。别让模型重写几千份相同部件。
- 坐标为东、北、上，米。先用 site 自身变换，再绕批次局部原点逆时针转 yaw 度，再平移 at，缺省为零。GLB 中已含的场地坐标别再加。批次变换留在 index.json，需要消费方摆放。按街区拆清单，共享物在同一项目的受控输入树内引用。每个并发批次独占输出目录。
- limits 至少写一个每件上限，可选 triangles、primitives、materials、images、bytes。单项 limits 按字段覆盖。scene_limits 可控 triangles 与 primitives，按已取得统计的所有摆放累计，包括单件超限项。measured 小于 requested 时总量不完整。默认场景遍历节点，复用网格会按实例计三角形，材质、图像按文件条目计。primitives 不等于引擎绘制次数，文件体积不等于显存。只支持三角形列表，GPU 实例扩展需展开再计。外部 GLB 只盘点声明数据，另跑格式检查。先用目标机测代表房间，扣除角色、UI 和特效，再按最坏同屏量分配，不照抄示例上限。
- --plan 仅做输入预检和去重，沿用上次输出，不代表这批已构建。正常构建用 1–4 个进程槽位，低内存先 1。内容、工具版本或构建脚本变化会换缓存。重复输入只生成一次，缓存命中核文件散列。保留有效项，改错后原命令续跑。更换同版本自编译工具或怀疑缓存时用新输出目录。每个目录只允许一个写入者。
- 同时要求本次退出码 0 和 index.json 的 state 为 ready。checking 或 building 说明未结束，blocked 查看 errors 前几个 ID。只按本次 assets[].file 引用，不能遍历 cache 交货。损坏目录移入 invalid-*，旧件不自动删除。fingerprint 合并清单与各项构建键，last-ready.json 记录上次成功的批次索引，保留其引用的缓存。交接相对路径、fingerprint、工具版本、预算超限项和上次通过版本。脚本不会合并场景、自动减面或发布。

## Blender 一份工程批量导出

先另存静态副本，1 单位为 1 m。每个集合 ASSET_bench 只放一个无父级的空物体 pivot_bench 和它的网格或空物体子树。空物体只平移，位置为物件枢轴，添加字符串自定义属性 credit 与 status。用不同名字复制成第二组。应用修改器、处理负缩放、解除约束、转真实例并检查可见性。角色和动画另走专用导出，不套静态脚本。

```sh
"$BLENDER" -b --disable-autoexec ./source.blend --python-exit-code 1 -P "$SK/scripts/export_collections.py" -- ./exports
```

导出使用新目录，每个 GLB 的枢轴归零，原位保存在 exports/batch.json 的 at。填入实测 limits 后跑 batch.py。导出失败时留现场，修正后换新目录。已有 GLB 更新可只替换工作副本中的一件，复用原清单。重导整批时保留人工设定的预算。抽查原点、偏心件和最复杂件，重开校验缩放、姿态、UV、颜色与材质。优先参考 [Blender glTF 导出器](https://github.com/KhronosGroup/glTF-Blender-IO)。

## 换成校园体块测试

在项目目录运行 `python3 "$SK/scripts/batch.py" "$SK/assets/sculta/batch.json" ./campus-check`。南门、图书馆、教学楼群是三份独立练习，合计 249 个部件、2988 个三角形。它们没有在此清单中对齐成一张地图。再运行 `node "$SK/scripts/verify.cjs" ./campus-check` 查格式。署名和估放范围见 [Sculta](sculta.md)。
