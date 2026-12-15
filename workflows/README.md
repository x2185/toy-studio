# Toy Studio 调度使用指南

在 toy-studio 项目中打开新会话，示例请求为「用 $toy-studio-manager 预览 DEMO01 的脚本流程」。如果当前会话未列出新技能，直接指定 [项目内技能文件](../.agents/skills/toy-studio-manager/SKILL.md)。只在这个项目内提供入口，不接管用户目录中的技能。

| 需求 | 路线 | 交付范围 |
| --- | --- | --- |
| 写分镜 | script | 资料核对、动作依据、创意、脚本 |
| 全套策划 | planning | 分镜加提示词 |
| 改款评审 | design | 资料核对与设计评审 |
| 实际渲染 | render | 评审后使用已登记为 model 的 .bip 场景 |
| 按定稿准备即梦 | jimeng | 指定 document 编号，核对资料和动作，生成提示词与离线包 |
| 原片剪辑 | footage | 资料核对后交给实拍粗剪技能 |

仅在档案或素材有动作标注时加入动作核对步骤。使用前先按 [产品资料说明](../contracts/products.md) 登记素材。非策划步骤需要本机已安装的技能和对应软件。已登记文件并不保证素材内容、授权和软件环境符合要求，执行者仍须核实。

设计和渲染流程使用 [Rhino9-Kit](../Rhino9-Kit/使用说明.md) 中的两个 Skill。单独测算箱规或检查当前选区时，直接在 Codex 中调用产品改款助手即可。只有明确要求正式出图时才进入 render 路线。

## 命令行

在仓库根目录运行。预览只读取资料。start 创建独立记录，保留产品主简报。status 返回当步指令和已完成成果。示例中的 RUNID 替换为任务目录名。

```powershell
python -B -m tools.studio preview DEMO01 script
python -B -m tools.studio start DEMO01 script --request "按确认的事实出一版分镜草案"
python -B -m tools.studio status DEMO01 RUNID
# 执行当前 Skill 并写好返回的 deliverable 后才推进
python -B -m tools.studio done DEMO01 RUNID brief
```

调度器负责核验输入、步骤、交付文件和内容指纹。Codex 在会话中阅读对应 Skill 并创作，命令本身不会调用模型、打开软件或花费点数。外部技能仅记录入口指纹。分镜与提示词需人工或模型复核，文件存在不保证内容合格。

在 ToyProjects/产品编号/runs/任务编号 下查看快照及 run.json。一次只让一个执行者推进同一任务。修改已登记输入或交付物会阻止续接，请保留历史，另开任务。旧版 prepared 快照没有调度状态，仍可直接阅读。
