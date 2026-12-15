# Toy Studio

玩具产品设计与内容生产的 Skill 源码仓库 · v0.5.0

**设计助手 V3.2（含 KeyShot 10 渲染）**　[交给 Codex 安装或升级](Rhino9-Kit/使用说明.md) · [箱规测算](Rhino9-Kit/product-design-review/references/carton.md)。独立可选，常规团队安装流程不自动更新它。支持 STEP 实体间距、深度套叠、混装和顶部直放检查。仅在使用 STEP 精算时检查相应 Python 依赖。

可选扩展见 [本机造型探索和批处理](DESIGN.md)，支持六款轮廓对比、Grasshopper 分款保存与续跑、KeyShot 渲染恢复。

第五阶段新增 [本机管理后台与经验库](DASHBOARD.md)。Windows 双击 Dashboard.cmd 启动。只读展示技能入口，反馈按产品独立保存，采纳后仍由用户决定是否用于新任务。

第四阶段提供 [团队安装与回滚手册](TEAM.md)。Windows 解压后双击 ToyStudio.cmd，先看变更清单，再确认。现有同名 Skill 保留原状，不纳入管理。

第三阶段新增 [项目总调度 Skill](.agents/skills/toy-studio-manager/SKILL.md) 和 [多技能工作流](workflows/README.md)。在本项目中可请求「用 $toy-studio-manager 预览 DEMO01 的分镜流程」。预览只读，执行时由 Codex 逐步工作并登记成果。

第二阶段新增 [ToyProjects 产品资料中心](contracts/products.md)。支持产品建档、素材登记、证据校验、简报与任务快照。真实档案保存在仓库外，不自动同步到技能目录。

第一阶段保存五个策划技能的可追溯副本。日常使用仍从原有 Codex 安装目录加载。克隆、校验和提交都不会安装技能或触发视频生成。

## 内容策划的五个步骤

| 顺序 | 技能 | 交付与复核 |
| --- | --- | --- |
| 1 | [产品资料](skills/product-brief-builder/SKILL.md) | 区分已证实的功能和待确认信息 |
| 2 | [创意方向](skills/tiktok-creative-styles/SKILL.md) | 根据证据选择可拍的场景 |
| 3 | [脚本分镜](skills/tiktok-script-storyboard/SKILL.md) | 逐镜注明时间和来源 |
| 4 | [操作参考](skills/physical-product-action-references/SKILL.md) | 涉及机械动作时在策划前先查素材，写提示词前再核对 |
| 5 | [即梦提示词](skills/jimeng-prompt-variants/SKILL.md) | 输出提示词及变体，缺素材的部分单列 |

[虚构样车案例](examples/demo-car/case.json) 展示字段如何传递。样车可确认蓝色和手推画面，动力方式未知，因此镜头不宣称电动。每行分镜依次为开始秒、结束秒、素材编号、事实键、动作键、口播。空字符串表示无需引用该类证据。这里只做结构与引用检查，不判断自然语言真伪，也不运行生成模型。

## 离线验收

工作台基础检查使用 Python 3.10 或以上。设计模块单独运行 `python -B -m unittest discover -s Rhino9-Kit`，STEP 集成测试需要安装几何依赖。

```powershell
python -B tools/check.py
python -B -m unittest discover -s tests -v
```

本机可选运行 `python -B tools/check.py --compare-installed`，只读比较五个包与当前用户安装目录中的同名文件。其他机器未安装时跳过此项。

## 版本与边界

- [源码清单](catalog/skills.json) 记录引入来源及逐文件 SHA-256。0.1.0 是本仓库初始版本，不代表上游版本。五个包没有必装的其他技能。
- [策划组合](catalog/profiles.json) 记录工作顺序，暂不自动调度或安装。
- [依赖登记](catalog/dependencies.json) 仅保存其余技能的入口指纹。设计和渲染两项已收录在 Rhino9-Kit，其源码及版本以模块内两份校验清单为准。其他条目的 pending 表示待评估导入，independent 表示独立发布，external 表示外部维护。bundled 表示随父包管理。入口指纹不代表整个包的版本。
- 后续维护先在分支中修改源码，逐文件审查并更新清单，再运行检查。仓库与已安装版发生差异时先比较，不自动覆盖。详见 [维护约定](AGENTS.md)。
