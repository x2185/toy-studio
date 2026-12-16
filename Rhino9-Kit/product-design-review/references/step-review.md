# 结构改款与离线三维对照

由 Codex 执行。复用箱规 STEP 环境中的 OCP、NumPy、SciPy，把本技能 scripts 目录加入 Python 模块路径。网页引擎已内置，无需设计师配置 Node。

1. 分清设计建议、实际改件、只看两版。先读取附件，列清零件、坐标、单位、开口面和多个重叠方案。爆炸图按接触面复位，记录变换。确认固定对象、可动件和装拆顺序，缺关键条件才询问。
2. 通过相互垂直的截面、曲面和端面复核尺寸。区分实测、装配假设和试设值。设计时说明保留部位、改动原因和失效风险。
3. 按该产品在工作目录编写可复跑的 OCP 脚本，用实体布尔、倒角等改独立副本。每件检查实体数及有效性。修补开口需说明位置和假设。用 export_copy 将整理好的实体列表导出至新路径并回读。只对照时直接读两份 STEP，不导出。多版本按零件身份和参照面匹配，不能默认枚举顺序一致。
4. 复核关键尺寸，接触和碰撞沿真实路径检查，镜像件分别求交。记录角度、位置、最小余量和未验证项。分离滑块仅作展示。若要求动作演示或剖面，按本件轴线、行程和接触条件另外制作，不套用其他产品的尺寸。未验证的预压、材料、公差须标明。
5. 用下列接口生成单文件。向量为分离终点的 XYZ 位移，单位 mm。每个标签可放一对完整零件或同一局部的截取体。仅展示局部时明确标注范围。单边新增件可和所属组件各自组成对应组合体。

```python
from step_review import export_copy, review

verified = export_copy(changed_solids, new_path)
# 对照前先核对配对和坐标。示例假定首件为顶盖。
review(html_path, "顶盖改款", [
    ("顶盖", original_lid, verified[0], measured_change, [0, 0, lift_mm]),
], outstanding_checks)
```

打开 HTML 离线检查切换、缩放、复位及分离。先给可看的网页，附改后 STEP 和关键差异。仅交付指定内容，勿把客户模型、临时脚本或 HTML 放进代码库。浏览器需支持 WebGL 2 和 DecompressionStream。

引擎基于 Three.js 0.170.0，许可在 scripts/three-LICENSE.txt。维护时从 three 导出模板使用的类，从 three/addons/controls/OrbitControls.js 导出 OrbitControls，用 esbuild --bundle --minify --global-name=CAD 生成 review_engine.js。
