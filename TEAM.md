# Toy Studio 团队工具 · v0.4.0

## 设计团队

请把 [设计模块链接](https://github.com/x2185/toy-studio/tree/main/Rhino9-Kit) 或完整的 Rhino9-Kit 文件夹交给 Codex。按模块说明同时安装产品改款和 KeyShot 渲染两个 Skill。升级时沿用同一入口。下方 ToyStudio.cmd 管理内容策划组合。

## 内容策划团队第一次使用

1. 在 Windows 上准备 Python 3.10 或更高版本及 Codex。解压完整 ZIP 到普通本地文件夹。不要放进技能目录，不需要管理员权限。
2. 双击 ToyStudio.cmd。先看「目标」和每个技能的状态。目标固定为当前用户的 %USERPROFILE%\.codex\skills。使用自定义 Codex 目录的电脑请先核对，不一致时退出。
3. 选择岗位。核对新增、跳过和版本变化。输入 Y 后执行，直接回车取消。完成后在新会话里检查需要的技能。

| 序号 | 岗位 | 分发内容 |
| --- | --- | --- |
| 1 | 资料整理 brief | 产品资料 |
| 2 | 编导 writer | 产品资料、创意、动作参考、脚本分镜 |
| 3 | 提示词 prompt | 动作参考、即梦提示词 |
| 4 | 完整策划 planning | 上述五项去重合并 |
| 5 | 本地更新 | 使用当前解压包中更高版本的受管技能 |
| 6 | 在线检查与更新 | 使用 GitHub 私有仓库稳定标签中的更高版本 |
| 7 | 回滚 | 撤销最后一批有实际变更的安装或升级 |
| 8 | 恢复 | 异常中断后按最近成功提交的状态修复 |

安装组合可以叠加，不会卸载其他组合。已有同名目录即使内容相同也不接管。它们仍按原方式维护。若显示没有需要变更的文件，无须重复安装。安装包不含项目总调度、KeyShot、剪映、即梦生产程序、第三方软件和产品档案。

## 更新与异常处理

本地安装和更新不需要登录 GitHub。管理员提供新包后，解压到新目录，选择 5。在线更新另需 GitHub CLI、已登录且拥有 x2185/toy-studio 读取权限的账号。仅访问仓库，按最近 100 个标签中最高的 v主.次.补丁 版本读取固定提交，不执行下载包内的安装程序。工具自身升级请换新 ZIP。

只有安装器新增的技能受管。每个技能只管理 SKILL.md 和 agents/openai.yaml 两个文件。升级与回滚会先检查受影响文件，有本地改动时停止。请先备份个人修改并与团队版本比较，不要强制覆盖。其他文件（例如个人记忆）保留原位。回滚首次安装会移除当批新增的受管文件，只清理空目录。含个人文件的残留目录会在下次安装时被视为已有目录。

历史保存在当前用户 .codex/.toy-studio-team/history.json，包含受管文件的版本、校验值和恢复副本。请勿编辑或单独删除，丢失后不会接管已安装的目录。每次回滚消耗一条记录。意外中断时先关闭仍在运行的安装窗口，再选 8。遇到无法识别的文件变化会停止，请保留现场和 pending.json。不要将备份传到仓库。

## 命令行

在解压目录运行。默认只预览，安装、更新、回滚与恢复均需显式加 --apply 才会写入。在线获取使用 --online。

```powershell
python -I -B tools/team.py status
python -I -B tools/team.py install --profile writer
python -I -B tools/team.py update --online
python -I -B tools/team.py rollback
python -I -B tools/team.py recover
```

## 维护者

在完整源码仓库内修改技能时同步递增 catalog/skills.json 中对应技能的独立版本号并更新哈希。仓库标签升级不自动提高技能版本。同版本内容变化会被拒绝。运行 python -B tools/check.py 和 python -B -m unittest discover -s tests 后执行 python -B tools/package_team.py。分发前将 ZIP 的 SHA-256 与可信渠道提供的校验值核对。仅向获准使用内部技能的同事提供包。
