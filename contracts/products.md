# ToyProjects 产品资料中心

在 toy-studio 根目录使用 Python 3.10+。工具只读写本地文件。仓库同级的 ToyProjects 保存真实资料，不随代码提交，请另行备份。以下 P001 是示例编号。

## 建立档案

```powershell
python -B tools/products.py list
python -B tools/products.py new P001 "示例产品"
```

每个产品有独立目录。编号以大写字母开头，只用大写字母、数字、下划线、短横线，最多 40 位。已有目录不会覆盖。首次体验可用 demo 命令创建 DEMO01，本机已建好时直接查看。

## 登记素材

把认可使用的素材放在该产品的 01_原始素材 至 06_反馈与复盘 子目录内。下面的命令以已放入的文件为例。路径用正斜杠。

```powershell
python -B tools/products.py add P001 A01 "01_原始素材/front.jpg" photo "正面实拍" "仅限内部"
python -B tools/products.py add P001 A02 "01_原始素材/push.mp4" footage "侧面手推" "仅限内部" --actions "手推|松手" --timecode "00:03-00:07"
```

00_产品资料/assets.csv 用 UTF-8 编码。id 为 A 加数字，path 为相对路径，kind 可选 photo 实拍图、footage 实拍视频、document 资料、concept 概念图、render 渲染图、model 模型。description 写内容，rights 写使用限制，actions 用 | 分隔，timecode 写可用时间段，sha256 由工具生成。只有实拍图片或视频能作为动作依据。工具不识别画面，不判定授权是否充分。

文件发生变化会阻止构建。先确认变更，优先保留原件并按新编号登记新版。hash 命令后接产品编号和相对路径可复核指纹。避免两人同时编辑同一档案。

## 维护事实

编辑 00_产品资料/product.json，保存为 UTF-8。保留 schema 和 product_id，修改资料时手动递增 version。name 是产品名，market、audience、language、duration_seconds、product_url 分别为市场、受众、语言、目标秒数和链接。留空代表未提供，时长可填 null。

将以下示例按真实证据调整后放入 claims 数组。

```json
[
  {"text":"外壳为蓝色","status":"confirmed","evidence":["A01"]},
  {"text":"可能有其他颜色","status":"inferred","evidence":[]},
  {"text":"是否自带动力","status":"unknown","evidence":[]}
]
```

只有 confirmed 进入已确认区，至少引用一份实拍或资料。证据强弱、事实表述由人复核。required_actions 填必须展示的动作，与素材表逐字匹配。restrictions、creative_inputs、questions、disclosures 分别记录限制、创意、问题、披露事项，均为文本数组。cta 填行动引导语。

## 输出和追溯

```powershell
python -B tools/products.py build P001
python -B tools/products.py run P001 tiktok-planning
```

build 重新生成 brief.md，不要在生成文件中手改。若构建报错，旧简报可能仍存在，请先修正再使用。可把简报交给现有 Skill，按素材编号附原件。run 会先构建，有未匹配的必需动作时只列缺项，不建任务。

runs 下每次保存单独的 product.json、assets.csv、brief.md 及 run.json。任务记录包含 UTC 时间、工作流、版本、输入编号、快照指纹和 prepared 状态。后续使用的技能版本、选定方案和输出位置暂由人工填写。快照不复制原片，不启动软件或付费服务。
