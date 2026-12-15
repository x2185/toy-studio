# Sculta 0.4.6 · 毫米制改款

本机使用独立的 Node.js 18+ 与 sculta-3d WASM。无需启动 MCP 或更改 Rhino、KeyShot 配置。脚本可从任意项目目录调用。输出选择项目内新的目录，不把工程写入 Skill。

## 使用

在 PowerShell 中定位当前 Skill。新电脑首次部署时，如下述引擎入口不存在，读取 references/sculta-runtime 下的锁文件，在全新的版本目录复制 package.json、package-lock.json 后运行 npm.cmd ci --prefix $runtime --ignore-scripts --no-fund --no-audit。已有版本不覆盖。只在用户授权安装后执行，模型数据留本机。

```powershell
$skill = Join-Path $HOME '.codex/skills/product-design-review'
$runtime = Join-Path $env:LOCALAPPDATA 'ToyStudio/sculta/0.4.6'
$cli = Join-Path $runtime 'node_modules/sculta-3d/bin/sculta.mjs'
node $cli spec
node "$skill/scripts/sculta-review.mjs" "$skill/references/sculta-wheel.json" "./wheel-demo"
```

对于实际需求，在项目中自行写任务 JSON，按示例调用，将示例路径换为实际文件。不要照搬示例参数。默认 step、glb、stl、svg，formats 可选 obj、3mf，可用空数组仅生成预览、源码和记录。每款自动附等轴测 PNG、四视图 PNG、.sculta 和 report.json 中的几何数据。完整场景导出会包含所有命名实体，避免把辅助体或未修改的原件叠在方案里。

## 已有模型

仅导入实测支持的 GLB、OBJ 或 STL，输入相对于任务 JSON。先核对原始文件、坐标轴、方向及尺寸依据。GLB 按米换算，OBJ/STL 数值以毫米解释。inputSize 是改前外包长宽高，顺序为 X、Y、Z，单位毫米。缺失时运行器先报告读入尺寸再停止。与已知值任一轴差超过 0.05 mm 时先查单位或坐标，不要直接把测值填回去绕过检查。这个阈值只用于筛查源文件，不是生产公差。示例使用中心在原点、轴沿 Z 的 48 × 48 × 12 毫米轮盘。

```json
{
  "unit":"mm",
  "input":"wheel/A.glb",
  "inputSize":[48,48,12],
  "variants":[
    {"id":"C","code":"wheel = load(\"base.glb\") | cut(cyl(4,18),at=[(14,0,0),(-14,0,0),(0,14,0),(0,-14,0)])"}
  ]
}
```

所有改款从同一个原件独立读取，使用 base.glb、base.obj 或 base.stl 作为运行时别名。保留原件和任务 JSON 以便重放，.sculta 单独运行时需另供同名网格。原件自动另存 original 组作对照。已有 .sculta 源码时先复制，核实单位后把毫米制表达式填入 code，移除单位声明。多个方案使用不同字母开头的编号。

## 验收

- 对照原件和方案的外包尺寸、体积、拓扑、警告与同角度图，逐项核对要求保留的特征。只报告已核实结果。视图自动取景，尺寸变化时不可按画面像素直接量测。
- 检查实体闭合与导出文件。几何失败应回查网格和布尔参数，不自动降为宽松模式。多部件逐件闭合不等于装配通过。
- STEP 可能含大量平面碎面，尤其是导入网格后。不能保证获得 Rhino 可编辑的原生曲面或 CAD 参数历史。涉及尺寸交付时另按 engineering-review.md 在 CAD 中重新导入复测。3DM/STEP 原件要保留，只将用户需要的几何副本导出为网格作参考。
