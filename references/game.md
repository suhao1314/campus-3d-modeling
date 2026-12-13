# 从模型到可玩路线

## 先拿到一个可重复的结果

用[批量练习](batch.md)生成 build-demo。在可信的空白项目目录安装可选测试依赖。测试脚本从调用者当前目录解析 Node 模块，别从陌生仓库直接运行。已有环境核对版本，无需在 Skill 目录装包。无 Node 或不便安装时，仍可做 Python 批次检查，并转到目标引擎做下述验证，缺测项标明。

```sh
npm install --ignore-scripts --no-audit --no-fund --save-exact gltf-validator@2.0.0-dev.3.10 @dimforge/rapier3d-compat@0.21.0
node "$SK/scripts/verify.cjs" ./build-demo
node "$SK/scripts/verify.cjs" ./build-demo sample/route.json
python3 "$SK/scripts/test_batch.py" --physics
```

第一条 node 命令用 [Khronos Validator](https://github.com/KhronosGroup/glTF-Validator) 对每个唯一 GLB 检查一次。错误或报告截断即失败，警告需分类回看。第二条还用 [Rapier](https://github.com/dimforge/rapier) 测 [路线](../assets/play/route.json)。第三条连同失败反例一起测。示例是三个复用门洞的玩法原型，地点名只代表任务顺序。

- 静态障碍仅取 site.xy 中 solids 白名单的盒子，处理局部旋转与批次摆放。脚点沿 start → stops 连续扫掠，默认高 1.8 m、半径 0.35 m。门洞净宽 1.5 m、净高 2.4 m。预期三段畅通，左右柱、加高角色撞门楣各命中一次。改墙后要改控制样本，不能只删失败断言。
- zones 中心是相对摆放原点的坐标，stops 是世界脚点。站点用独立球形感应区，检查出生点、到达、跳站和重复到达。把触发区横移 5 m、删右柱碰撞、半径改 0.8 m 都应报错。三项反例各自从原配置出发。
- 此处测代理形状和指定采样点，未模拟地面、重力、坡道、输入、存档、渲染、多人同步与真实导航。外部 GLB 只跑格式检查。把项目里实用的碰撞尺寸导出比对，杜绝视觉换了门框、代理还没改。

## 接入实际项目（只读所选引擎一段）

保留可编辑母版。项目坐标使用米制东、北、上，GLB 为东、上、负北。先放原点、偏东 1 米、偏北 2 米和一个非对称标志，量尺、绕一周查镜像、背面和重复缩放。导入器可能已转轴，先量再校正。摆放表 at 与 yaw 只应用一次。用稳定 ID 关联可视层、碰撞、导航、交互和存档。导入模型作子节点，手工玩法留在独立父节点，重导后复测引用。

**Unity。** 沿用渲染管线与版本锁。GLB 可用 [glTFast](https://github.com/Unity-Technologies/com.unity.cloud.gltfast)，已有 FBX 和预制体按项目惯例。示例约定 Unity +X 东、+Y 上、+Z 北，放三组根节点于 (0,0,0)、(0,0,10)、(0,0,20)，末组绕 Y 旋转 180°。门柱 BoxCollider 设局部中心 (±1.25,1.5,0)、尺寸 (1,3,1)，门楣中心 (0,2.7,0)、尺寸 (1.5,0.6,1)。给障碍单独层，地面和玩家不在该层。

1. 复制 [CampusRouteProbe.cs](../assets/unity/CampusRouteProbe.cs) 到测试项目 Assets 下，挂空物体。feet 依次填 X、Y 均为 0，Z 为 -3、2、12、22 的脚点。solids 只勾障碍层。blockedFrom / blockedTo 的 X 取 1.25，Z 分别为 -3、2，Y 为 0，expectedWall 指向第一扇门右柱。
2. 给地面和障碍设置导航采集，按角色尺寸烘焙 [AI Navigation](https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/index.html)，确认默认代理与目标角色参数匹配。运行组件菜单 Verify campus route。会先查初始重叠，再做胶囊扫掠和完整路径检查。尚无导航时可关闭 requireNavigation 仅查障碍，报告导航未测。换自定义代理类型时改用项目的 NavMeshQueryFilter。删右柱或封门要失败。此模板需在目标 Unity 编译验证。
3. 单独设置 Trigger、玩家层和物理事件所需刚体，核[碰撞体类型](https://docs.unity3d.com/6000.0/Documentation/Manual/collider-types-introduction.html)。给三站设置可视反馈。编辑器外再跑构建包。分区复用参考 [Addressables 示例](https://github.com/Unity-Technologies/Addressables-Sample)，记录每个异步加载句柄的所有者与释放时点。

**Unreal。** 先验证米与厘米换算，标准 1 m 标尺应量出 100 cm。按 [FBX 流程](https://dev.epicgames.com/documentation/en-us/unreal-engine/fbx-static-mesh-pipeline-in-unreal-engine) 给静态网格配独立的 UCX_网格名_00 等凸体，门洞拆两柱和横梁。用碰撞视图、通道响应、Pawn 实走和导航显示交叉验。大世界按 [World Partition](https://dev.epicgames.com/documentation/en-us/unreal-engine/world-partition-in-unreal-engine) 评估流送源、Data Layers 与 HLOD。近景玩法独立于远景代理。小场景先测普通关卡。目标平台实测后再开昂贵特性。

**Godot 4。** 继承导入场景，玩法脚本放包装场景。按[后缀规则](https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_3d_scenes/node_type_customization.html)选静态三角网格或凸体，门洞保留多个基础形状。用 CharacterBody3D 走路线，Area3D 做触发，核 layer / mask，NavigationRegion3D 烘焙后等待同步再求路。可从 [官方示例](https://github.com/godotengine/godot-demo-projects) 同版本分支核 API。

## 从灰盒到大地图

1. **一条完整任务。** 出生 → 接任务 → 图书馆 → 食堂 → 教学楼 → 结算。地点稳定 ID 驱动状态，显示下一目标与到达反馈。只有期望站点才推进，重复进入不重复发奖励。切区、传送、读档和断线重连各复测一次。多人另测两玩家同时到达，服务端校验顺序、距离、权限和幂等键。单机先把本地状态跑通。参考 [Unity 玩法模式示例](https://github.com/Unity-Technologies/game-programming-patterns-demo)。
2. **碰撞分层。** 世界阻挡玩家，触发器只感应，镜头遮挡单独查询，装饰默认不挡。简单静态选盒子，动态选简形或复合凸体。高速物体测固定步长、连续碰撞和最大速度，别只查离散帧。测蹲起、楼梯上落、斜坡、门槛、转角、贴墙相机和出生脱困。门开关同时更新动画、阻挡、寻路与任务状态。
3. **导航分开验。** 角色半径、高度、台阶、最大坡度与烘焙设置对齐，检查体素化导致的窄路丢失。参考 [Recast / Detour](https://github.com/recastnavigation/recastnavigation) 的分块导航。测试完整 / 部分 / 不可达、门关闭重算、跨区链接和多代理拥堵。完整路径仍需真走，能寻路也可能走错楼层。
4. **按区加载。** 共享资源、可视、碰撞、导航、音频与任务状态分离。预取距离先按最高速度乘加载 P95 加余量。出生和传送先等地面与导航就绪，失败回安全点。跨边界往返、快速转身和取消加载时量峰值驻留，卸载只释放无人引用的资源。高斯泼溅只承担视觉，低档机准备地形网格与远景替代。
5. **按设备验收。** 开发机和最低目标机跑同一构建、画质、路线、镜头和时长。30/60 FPS 整帧约 33.3/16.7 ms，分别测 CPU 主线程、渲染线程、GPU、P95/P99 帧时、显存或共享内存、加载、包体与持续发热。记录冷启动、密集区、室内外切换和连续往返。CPU 慢查脚本、物理、提交次数，GPU 慢查像素、阴影、透明覆盖，内存高查纹理、冗余实例和未释放分区。一次只改一个因素，保留前后剖析记录。
