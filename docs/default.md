# Default v3.0.0 安装指南

[下载 ZIP](https://github.com/Matt1919/codex-mode-router/releases/download/v3.0.0/codex-mode-router-default-v3.0.0.zip) · [校验值和发布说明](https://github.com/Matt1919/codex-mode-router/releases/tag/v3.0.0) · [全部模式与示例](zh.md) · [English guide](../README.md)

适用于会加载个人 `AGENTS.md` 的本地 Codex 和 Python 3.10+。只用 Python 标准库，无需 Git 或额外 API 密钥。安装包没有预填偏好、账号、个人工作记录、历史对话或后台服务。没有安装 `research-work-loop` 也能运行。

## 快速开始

下载名为 `codex-mode-router-default-v3.0.0.zip` 的附件，解压到普通文件夹。在含 `install.py` 的目录打开终端。不要直接解压进 Codex 主目录。下面三步分别预览、安装和核对文件，只有中间一步写入。

| 系统 | 预览 | 安装 | 检查 |
| --- | --- | --- | --- |
| Windows | `py -3 install.py` | `py -3 install.py --apply` | `py -3 install.py --check` |
| macOS / Linux | `python3 install.py` | `python3 install.py --apply` | `python3 install.py --check` |

如果使用 `python` 命令，请先用 `python --version` 确认版本。保留安装时打印的 `Backup` 路径。核对看到 `OK: Default 3.0.0` 后，在相同的 Codex 主目录下**新开聊天**。

> 【显示模式】把“报名活动现已正式开始”压缩成一句更短的话，只在聊天里对照展示。

预期会说明模式和范围，给出原文和修改建议。平时直接说需求，不必加标签。比如“先列三个思路，再选一个写成 80 字的通知，不发送”。

## 默认行为和数据

| 位置（相对于 Codex 主目录） | 用途 |
| --- | --- |
| `AGENTS.md` | 增加或更新有起止标记的路由段，保留其他指令 |
| `skills/wzy-mode/`、`skills/wzy-pstack/` | 公开 V3 的两套技能，保留原有标识以便升级 |
| `mode-router-backups/` | 每次实际变更前保存需要还原的内容，可能含本机私有指令 |
| `mode-router-data/preferences.sqlite3` | 有需要保存的偏好时才创建，安装和空查询都不创建 |

主目录优先使用 `--home PATH`，其次是 `CODEX_HOME`，最后是当前用户的 `~/.codex`。使用自定义目录时，对每个命令都传同一个 `--home`。`--check` 只比较安装文件和路由块，无法验证模型每次都会执行。

说“以后安排我的学习计划时，先练习再阅读”可以设置偏好。确认保存成功后可在新会话要求“查看我的学习偏好”。说“今天先阅读”只影响本次。随时可以说“忘掉学习计划里练习与阅读的顺序”。【不记】禁止本次偏好变更，【不个性化】也跳过读取。

偏好保存在本机，未加密，检索到的内容可能进入模型上下文。请勿提供敏感记录。安装和还原均不删除偏好库。若想移除某条偏好，请在还原前用“忘掉……”并核查结果。聊天、其他记忆系统与备份各自独立。路由不更改沙箱、审批或其他项目权限。

## 升级和回退

以下示例中的 `python` 可以换成上表的命令。升级已有托管版本前先检查预览，手动修改过的托管文件可能被替换。

```sh
python install.py --upgrade
python install.py --upgrade --apply
python install.py --check
```

还原使用对应那次安装打印的备份目录。将 `BACKUP_PATH` 替换为真实路径，保留双引号。

```sh
python install.py --restore "BACKUP_PATH"
python install.py --restore "BACKUP_PATH" --apply
```

还原首次安装可移除本包新增的文件，升级备份只退回上一个版本。还原后新开聊天。安装后又改过的文件会触发保护，此时请先比较本地差异。保留安装包和备份便于以后还原。

## 排错与反馈

| 现象 | 建议 |
| --- | --- |
| 找不到 Python，或 Windows 打开商店 | 用 `py -3 --version` 或 `python3 --version` 检查解释器，需 3.10 或更新版本 |
| `--check` 返回 1 | 检查打印的缺失或差异路径、主目录和冲突提示。它不会自行修复 |
| 提示已有同名技能、重复标记、`AGENTS.override.md` | 先查已有文件的来源和优先级。不要直接删除用户规则或强制覆盖 |
| 新聊天似乎没生效 | 核对 Codex 主目录、项目级指令、指令字节上限，再试【显示模式】。安装检查通过只证明文件匹配 |
| 偏好没有保存 | 查看是否有写入回执、是否用了临时限制、当前环境是否允许写入该目录。替别人安排时默认跳过本人偏好 |

可在下载目录计算 ZIP 的 SHA-256，和同版 `SHA256SUMS.txt` 中的值比对。Windows 用 `Get-FileHash -Algorithm SHA256 .\codex-mode-router-default-v3.0.0.zip`，macOS 用 `shasum -a 256 codex-mode-router-default-v3.0.0.zip`，Linux 用 `sha256sum -c SHA256SUMS.txt`。

[报告问题](https://github.com/Matt1919/codex-mode-router/issues)时请附系统、Python 版本、`python install.py --version`、脱敏后的复现步骤与预期结果。不要上传个人配置、备份、凭据、偏好库或原始对话。[查看对照实验、适用范围及局限](https://github.com/Matt1919/codex-mode-router/blob/v3.0.0/proof/v3/README.md)。
