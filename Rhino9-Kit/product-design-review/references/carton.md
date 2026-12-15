# 箱规测算

用户给的是实物尺寸、CAD 或正在使用的 Rhino 选区时，由助手按 dispatch.md 的方式传 task=carton。source 取 dimensions、step、rhino7 或 live。仅输入尺寸只能估算直角包络，不能判断曲面嵌套。不要把照片像素或历史项目尺寸当成实测值。只对本地可信模型执行，不读写报价助手。

默认未指定数量时先按一件完整装配、不拆卸、无压缩给出几何尺寸。未说明衬垫与纸板时分别列几何下限和明确假设的试装示例；不要把示例当成长期偏好。单位统一为 mm。最小指已试候选中体积最小，不能宣称数学全局最优。报告内尺寸、估算外尺寸、每箱和单件 CBM，解释长宽高方向、允许的旋转、预留量、朝向和限制。内尺寸按占用尺寸加两侧保护量再向上取整；外尺寸按内尺寸加两侧纸板厚度估算。箱型、摇盖、接缝、装配公差、承重和运输状态要经纸箱厂与实物试装确认。单面留量小于数值误差时不可建议卡紧生产。

## 异形 STEP / STP

脚本在本 Skill 的 scripts 内。用独立 Python 3.13 环境检查 numpy、scipy、OCP。缺少时仅在单独环境安装 cadquery-ocp-novtk==8.0.1.1.0、scipy==1.18.1、numpy==2.5.5。现有依赖齐全则复用。不能运行时明确缺项，不用粗略控制点极值冒充尺寸。

1. 运行 python -B step_box.py 输入.stp 新目录。保持原装配关系，比较原方向、绕 Z 平转、三维自由旋转。仅允许水平旋转时加 --upright，先确认源 Z 为高度。检查实体数量、单位与部件范围。orientation.json 的 trials 依次为这些方案。读取 best、dimensions 和 matrix（列向量左乘，绕 Z 转角为 atan2(m10,m00)）。弧面通过凸包方向搜索、加密曲面采样和六个支撑平面到模型的距离复核。误差超限时停止。几何尺寸近似相同优先平放，避免不稳定垫块。
2. 按内尺寸向上取整后运行 python -B step_carton_export.py 输入.stp 计算目录 1 435 400 210。数字仅示例，分别为方案索引及三个内尺寸。输出新 STEP 装配文件与 SVG 两视图，线框表示内壁。严禁复用不同模型的姿态。单件导出居中，不生成真实纸箱厚度。
3. 多件 STEP 可先用选定角度的 dimensions 计算保守网格排列，或用转换后的原生 3DM 逐件检查。不要把输出中含纸箱线框的模型当产品输入。

## 多件与 Rhino

示例任务对象 {"count":6,"padding":5,"gap":3,"wall":5,"round_to":1,"turn":true,"nest":true,"flip":false,"side":false}。padding 每面余量、wall 单侧纸板厚度可按 XYZ 传三项数组。wall 未知省略，此时只有内体积。gap 件间净距，round_to 内尺寸向上取整步长。max_outer 可限制 XYZ 外尺寸。turn 允许绕 Z 直角转向，side 允许侧放，nest 才启用按零件包络缩减层距的搜索；翻面需要 nest 和 flip 均为 true。数量 1–100。拆件方案需用户明确允许并提供或确认拆后布局，以每套全部零件为一件，不自动拆分或改变结构。

- 仅尺寸：在 Python 中从 carton 导入 carton，任务增加 dimensions=[长,宽,高] 后调用 carton(job)。用 carton_report.report(result,新HTML路径) 生成独立对照页。
- Rhino 7 离线：仅当文件所有对象都属于一件产品时运行 python -B carton_file.py Rhino.exe位置 模型.3dm 任务.json 新目录。隐藏的实体也会计入，块、标注和辅助线需先在副本中处理。
- Rhino 9 现场：按 rhino9.md 读取选区指纹。在指定实例的同一 Python 命名空间依次加载 rhino9_live.py、carton.py、carton_rhino.py，再调用 packing_selection(token,job,新目录)。仅导出新文件，不调用 publish_copy。选中件整体作为一套。之后用 python -B carton_report.py 输出目录/packing.json 生成 HTML。
- 对比最多五种尺寸，推荐方案导出 packing.3dm，各件及内外框分层。用每一零件的轴向包围盒保守检查不同产品之间的分离和间距。相交的外接盒可能排除可行姿势，不能识别单一凹壳内部可用的全部空间。检查 open_or_unknown 并告知用户。envelope_fill 只表示整批外包络占内箱比。没有做实体布尔、跌落试验或装入路径验证。
