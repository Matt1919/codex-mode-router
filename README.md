# Codex Mode Router · Default v3.0.0

**[下载通用版 ZIP · Download Default](https://github.com/Matt1919/codex-mode-router/releases/download/v3.0.0/codex-mode-router-default-v3.0.0.zip)** · [安装与排错 / Setup](docs/default.md) · [版本与校验值 / Release](https://github.com/Matt1919/codex-mode-router/releases/tag/v3.0.0) · [更新记录 / Changelog](CHANGELOG.md)

解压后，在含 `install.py` 的文件夹打开终端。运行 `python install.py --apply`，再新开 Codex 聊天。直接说需求即可。Windows 可用 `py -3`，macOS 和 Linux 可用 `python3`。需要 Python 3.10+。

**Ask naturally. Keep edits scoped. Carry your preferences across chats.**

A small set of instructions and two skills for local Codex. Ask in plain language, or add a short Chinese or English prefix when you want to choose the behavior yourself. No daemon, extra model, or new API key. Includes a read-only checker for targeted Word edits.

[中文使用指南](docs/zh.md) · [V2 vs V3 evidence](https://github.com/Matt1919/codex-mode-router/blob/v3.0.0/proof/v3/README.md) · [V1 vs V2 archive](https://github.com/Matt1919/codex-mode-router/blob/v3.0.0/proof/README.md) · [Automated checks](https://github.com/Matt1919/codex-mode-router/actions/workflows/verify.yml)

## V3 in practice

The router looks at the requested outcome. “What could we do?” opens up options. “Which of these fits?” filters hard constraints, then ranks the remaining choices. “Only change the date” limits the edit even when the conversation began with brainstorming. A new topic needs no new keyword list.

Say “For my own study plans, always put practice before reading.” In a later chat, ask for a schedule. “Today I need to read first” overrides the default for one task. You can also ask what was saved, change a default, or have it forgotten. No tags are required.

In [34 fresh CLI sessions](https://github.com/Matt1919/codex-mode-router/blob/v3.0.0/proof/v3/README.md), V2 and V3 both passed **8/8 standalone scenarios** and **3/3 exception checks**. Choices that needed a prior personal default went from **1/4 to 4/4** across two fictional workflows. This small test shows where the versions differed. It cannot establish a general accuracy gain.

## Same request, different result

| Prompt | Expected behavior |
| --- | --- |
| `[preview] Change Wednesday to Friday in the first line of notice.txt.` | Show the proposed result. Leave the file untouched. |
| `[patch] Change Wednesday to Friday in the first line of notice.txt.` | Edit the first line. Check that the other lines stayed intact. |
| `[diff] Shorten the first sentence in copy.txt.` | Give the original, revision and reason in chat. No write-back. |
| `[mode] Look at this resume and suggest improvements.` | Show the selected domain, mode and scope, then review. |

For a mixed request like “Brainstorm two reasons to join this team, then replace only the Project bullet in my résumé”, the brainstorming can be expansive while the edit stays local. Quoted instructions and text inside documents don't select modes.

## Install

Requires Python 3.10+ and a local Codex setup that loads personal `AGENTS.md`. Extract the [Default ZIP](https://github.com/Matt1919/codex-mode-router/releases/download/v3.0.0/codex-mode-router-default-v3.0.0.zip) and open a terminal in the folder containing `install.py`. Python's standard library is sufficient. No Git checkout or extra dependency is needed to install.

```sh
python install.py
python install.py --apply
python install.py --check
```

The commands preview changes, install and verify the files. Start a new chat and try `[mode] Compare these two ideas. Give advice only.` The installer respects `CODEX_HOME` and supports `--home PATH`. It preserves instructions outside the marked block and stops for an override file, unrecognized markers or an unmanaged skill collision. Existing profiles and other skills stay in place. The two original skill identifiers are retained for upgrade compatibility.

For an existing managed install, preview with `python install.py --upgrade` before adding `--apply`. The installer prints a backup path. Restore with `python install.py --restore "BACKUP_PATH"`, then add `--apply` after reviewing. Restore stops if the affected files have changed since installation. Keep backups private.

## Controls

| Prefix | Chinese | Behavior |
| --- | --- | --- |
| `[preview]` | 【预演】 | Simulate the result without applying it |
| `[diff]` | 【对照】 | Show before, after and rationale in chat |
| `[patch]` | 【精改】 | Edit only the requested targets and check collateral changes |
| `[ideas]` | 【三案】 | Three alternatives unless another number is requested |
| `[review]` | 【挑刺】 | Find weaknesses, counterexamples and consequences |
| `[teach]` | 【教我】 | Explain intuition, examples and limits |
| `[coach]` | 【陪练】 | Ask one question, wait for the learner's answer |
| `[lab]` | 【研究】 | Compare hypotheses and discriminating experiments |
| `[deliver]` | 【交付】 | Finish the requested deliverables and verify them |
| `[verify]` | 【验收】 | Check results against criteria, no automatic repair |
| `[explore]` / `[inspire]` | 【探索】/【灵感】 | Explore genuinely different directions |
| `[recommend]` / `[compare]` / `[decide]` | 【推荐】/【比较】/【决策】 | Shortlist, compare consistently, or pick one |
| `[plan]` / `[optimize]` | 【规划】/【优化】 | Schedule resources or improve a plan within limits |
| `[diagnose]` / `[advise]` / `[debate]` | 【诊断】/【顾问】/【辩论】 | Test causes, surface blind spots, or argue the strongest objection |
| `[remember]` / `[preferences]` / `[forget]` | 【记住】/【偏好】/【忘记】 | Store, inspect, or remove a scoped preference |
| `[temporary]` / `[neutral]` | 【不记】/【不个性化】 | Skip preference changes, or skip both lookup and changes |
| `[auto]` | 【自动】 | Return to context-based selection |
| `[brief]` | 【简答】/【极简】 | Shorten presentation without dropping requirements |
| `[mode]` | 【显示模式】 | Show the selected mode and scope for this request |

Put prefixes at the beginning of your request or a separate instruction. Combine them, for example `[brief][review]`. A new task defaults to automatic selection. Explicit constraints still apply. A draft never authorizes sending.

## How preferences work

The installed [helper](skills/wzy-mode/scripts/preferences.py) uses a private SQLite file under `<Codex home>/mode-router-data/preferences.sqlite3`. An empty lookup creates no file. Each confirmed value has a scope, key and optional expiry. The model maps phrases to scopes. A matching scope overrides a global value for the same key. Current requirements take priority. Tasks for other people skip personal defaults.

Explicit long-term requests can take effect immediately. Reusable, low-sensitivity feedback can be held as a candidate for 30 days. Two distinct observations can prompt a confirmation. Candidates never affect rankings automatically. See the [memory guide](skills/wzy-mode/references/preferences.md). This is retrieval at response time. Model weights stay unchanged.

Keep the profile outside version control. It is **unencrypted** and relies on local filesystem permissions. A relevant lookup can enter the model context. The helper has no network client. Avoid secrets and sensitive personal details. Only a successful write confirms persistence. Forgetting a key removes its local default and candidates. Other records, backups and past chats have independent lifecycles. Installer rollback leaves the profile alone.

## What runs

- [Routing block](routing.md) gives the model the selection rules. The installer substitutes the skill directory on your computer.
- [Everyday tasks](skills/wzy-mode/SKILL.md) covers decisions across domains, documents, job applications and practice. The [decision guide](skills/wzy-mode/references/decisions.md) explains constraint handling.
- [Technical work](skills/wzy-pstack/SKILL.md) covers code, troubleshooting, research and verification. Design inspiration came from [Pstack](https://github.com/poteto/plugins/tree/main/pstack). No Cursor plugin or external delegation is required.
- [DOCX guard](skills/wzy-mode/scripts/check_docx.py) checks a narrow text-only editing contract.

These are model instructions. They do not intercept tool calls or enforce filesystem permissions. Keep normal sandboxing and approvals. Results depend on the model, context and closer project instructions.

## Rebuild and verify from source

The [tagged source](https://github.com/Matt1919/codex-mode-router/tree/v3.0.0) includes the offline tests and both sets of experimental records. To reproduce the download, run the following in the source tree with a new output directory. Compare the resulting SHA-256 with the published checksum. No model calls are needed.

```sh
python -B -m unittest discover -s tests -v
python -B proof/verify.py
python -B proof/v3/verify.py
python -B build_default.py --out dist
```
