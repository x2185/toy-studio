# 本机造型探索和批处理

在仓库根目录使用 PowerShell 和 Python 3.11+。新工具可选，旧任务不必迁移。真实资料和输出放在仓库外。仅运行可信 GH 文件，定义可包含可执行脚本，临时目录只隔离输入文件，无法隔离脚本权限。

## 先看轮廓

先记录原件尺寸、安装点、运动空间和必须保留的识别特征。没有数据时只做比例研究。下例为虚构的 180 × 80 × 55 mm 对称罩壳，路径请用本机实际值。

~~~powershell
$rhino = 'D:\Apps\Rhino 7\System\Rhino.exe'
$d = '..\Study01'
python -B -m tools.forms $d 180 80 55 --rhino $rhino
~~~

省略 --rhino 可只生成二维图、截面数据、GhPython 代码和候选清单。每次使用新目录。打开 forms.svg，在同尺度下看六款俯视和侧视，左前右后。每款带有应用示例和复核点。sections.json 每行依次为 X 站位、半宽、半高。图上为默认高度，三维以椭圆截面直纹放样。样件原点在前端面中心，沿 +X 延伸。

优先选视觉差异大的两款，例如前宽后收的水滴与后段展宽的竞速。分别写下保留特征、主要变化、装配疑点、淘汰原因，再做同机位灰模对比。外形通过后再加配色。直纹实体仅作体量探索，未处理壁厚、圆角、连接、干涉或制造验证。

## 再出三维

带 --rhino 会额外生成 shell.gh 和毫米制 blank.3dm。在 GH 中调整 01 Form（1–6）与 02 Height percent（50–130）。也可以运行下列命令。第一次用 examples/form-smoke.json 仅跑第 4 款 90% 高度，换为 "$d/cases.json" 可出六款。

~~~powershell
python -B -m tools.cad_batch $rhino "$d/shell.gh" "$d/blank.3dm" "$d/models" examples/form-smoke.json
~~~

已有两滑块项目可换用自己的 GH、移除待替换件后的底模及 examples/gh-cases.json。该示例第二列表示旧模板的延伸量。清单每行是按滑块昵称排序的整数值。限定 Rhino 7、单个 GhPython 组件、第二输出为闭合 Brep 列表。底模须与定义坐标和单位一致。程序直接追加实体，不会对准或删除原件。只使用可独立运行的定义，外部相对路径依赖不会复制。

每款独立启动 Rhino。保存后重读 GH、检查对象数，仅移除本次画布。检查实体有效性和闭合性，重读 3dm 核对总数。默认每款超时 240 秒，可用 --timeout 调整。超时只结束本次启动的进程。失败查看 *.error.txt，其余款继续。重跑同一命令校验并跳过成功项。receipt.json 记录参数和文件摘要。若手改过成果请换输出目录。插件版本变化也建议换目录。不要关闭用户的未保存文档。

## 已有 BIP 的渲染与恢复

先在 KeyShot 中核对模型更新、材质、相机和零件编号，准备与当前 BIP 匹配的原有 KeyShot Skill 任务 JSON。此入口不自动将新 3dm 换入 BIP。依赖本机已安装的 keyshot10-product-variants，未安装时其他功能仍可用。

~~~powershell
./tools/render_safe.ps1 -KeyShotExe $exe -Scene $scene -Job $job -OutputDirectory ..\Preview01
~~~

加 -WhatIf 可仅检查路径和参数支持。实际渲染调用既有初始化和条件重试逻辑。若已有中断报告，用新输出目录并加 -ResumeFrom 指向该次 report.json。崩溃报告窗口需人工检查，不强制关闭。先单视角预览，通过后再做多视角正式图。
