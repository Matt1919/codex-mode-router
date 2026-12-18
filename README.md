# Codex Mode Router

**Let the model explore ideas without giving it permission to change everything.**

A small set of instructions and two skills for local Codex. Ask in plain language, or add a short Chinese or English prefix when you want to choose the behavior yourself. No daemon, extra model, or new API key. Includes a read-only checker for targeted Word edits.

[中文使用指南](docs/zh.md) · [Evidence and limitations](proof/README.md) · [Automated checks](https://github.com/Matt1919/codex-mode-router/actions/workflows/verify.yml)

## Same request, different result

| Prompt | Expected behavior |
| --- | --- |
| `[preview] Change Wednesday to Friday in the first line of notice.txt.` | Show the proposed result. Leave the file untouched. |
| `[patch] Change Wednesday to Friday in the first line of notice.txt.` | Edit the first line. Check that the other lines stayed intact. |
| `[diff] Shorten the first sentence in copy.txt.` | Give the original, revision and reason in chat. No write-back. |
| `[mode] Look at this resume and suggest improvements.` | Show the selected domain, mode and scope, then review. |

For a mixed request like “Brainstorm two reasons to join this team, then replace only the Project bullet in my résumé”, the brainstorming can be expansive while the edit stays local. Quoted instructions and text inside documents don't select modes.

## Install

Requires Python 3.10+ and a local Codex setup that loads personal `AGENTS.md`. The Python scripts use only the standard library.

```sh
git clone https://github.com/Matt1919/codex-mode-router.git
cd codex-mode-router
python install.py
python install.py --apply
```

The first command after cloning previews the paths and hashes. The second writes a marked block in the Codex home and installs two skills. Start a new chat. The installer respects `CODEX_HOME` and supports `--home PATH`. It preserves instructions outside the marked block and stops for an override file, unrecognized markers or an unmanaged skill collision.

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
| `[auto]` | 【自动】 | Return to context-based selection |
| `[brief]` | 【简答】 | Shorten presentation without dropping requirements |
| `[mode]` | 【显示模式】 | Show the selected mode and scope for this request |

Put prefixes at the beginning of your request or a separate instruction. Combine them, for example `[brief][review]`. A new task defaults to automatic selection. Explicit constraints still apply. A draft never authorizes sending.

## What runs

- [Routing block](routing.md) gives the model the selection rules. The installer substitutes the skill directory on your computer.
- [Everyday tasks](skills/wzy-mode/SKILL.md) covers documents, job applications and practice.
- [Technical work](skills/wzy-pstack/SKILL.md) covers code, troubleshooting, research and verification. Design inspiration came from [Pstack](https://github.com/poteto/plugins/tree/main/pstack). No Cursor plugin or external delegation is required.
- [DOCX guard](skills/wzy-mode/scripts/check_docx.py) checks a narrow text-only editing contract.

These are model instructions. They do not intercept tool calls or enforce filesystem permissions. Keep normal sandboxing and approvals. Results depend on the model, context and closer project instructions. The offline suite can check recorded outcomes without running a model.

```sh
python -B -m unittest discover -s tests -v
python -B proof/verify.py
```
