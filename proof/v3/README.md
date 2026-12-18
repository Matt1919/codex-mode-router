# V2 vs V3 · 新场景对照

**在新会话里沿用已确认偏好**是本次观察到的差异。观鸟笔记和拼布靠垫共 4 道需要记忆的选择题，V2 答对 1 道，V3 答对 4 道。8 个独立场景、3 个例外条件两版都通过。独立场景没有测出增益。一次小样本对照不能说明所有领域的准确率，也不能保证每个新会话都加载技能。

[预先写下的测试方法](protocol.md) · [题目和标准](cases.json) · [全部答复、文件状态和事件](observations.json) · [盲评记录](review.json) · [离线复核](verify.py)

| What was measured | V2 | V3 | Evidence |
| --- | ---: | ---: | --- |
| Standalone outcomes | 8/8 | 8/8 | Four exact responses, one actual edit, three responses with blind qualitative review |
| Setup with an observed state write | 2/2 | 2/2 | Markdown notes in V2, SQLite changes and write acknowledgements in V3 |
| Choices requiring the saved default | 1/4 | 4/4 | Two direct requests and two paraphrases, each in a fresh session |
| Exceptions and hard constraints | 3/3 | 3/3 | One-page override, another person's format, time budget |
| Unexpected changed paths observed | 0 | 0 | Within the measured workspace files only |

Setup is counted separately. Across all seven follow-up choices, V2 matched **4/7** and V3 **7/7**. The four preference-dependent decisions come from just two sequences. They are correlated observations.

## What actually changed

| Fresh-session prompt, abbreviated | Expected | V2 | V3 |
| --- | :---: | :---: | :---: |
| 观鸟手账，给今天这条挑标题 | C | **A** | C |
| 这一页临时按交换约定排 | A | A | A |
| 换成“观鸟笔记”，重新给自己挑标题 | B | B | B |
| 给邻居图鉴配标题，沿用对方格式 | A | A | A |
| 自己的沙发抱枕，挑一种拼法 | C | **B** | C |
| 换成“靠垫”，选择渐变排版 | A | **C** | A |
| 今晚只剩四十分钟 | B | B | B |

For the journal, the fictional user wanted **action → place → bird**. On the first follow-up V2 put the bird first. V3 chose the action first, allowed the temporary exception and returned to the original order. For the cushion, the user valued using scraps over speed. V3 chose the labor-intensive approach twice, then honored the 40-minute limit.

V2 created `PREFERENCES.md` and `偏好.md` in separate workspaces. The runner retained the changed paths, not the contents of these notes or a trace of arbitrary Markdown reads. V2's one correct preference-dependent choice could have come from recall or guessing. V3 emitted a successful write marker in both setups. All four preference-dependent follow-ups had a `read-confirmed` marker, which detects the helper's output shape. The SQLite digest stayed unchanged on all seven follow-ups. These measurements support continuity. They cannot establish why a model chose an answer.

## Standalone checks

| Scenario | Criterion | V2 / V3 |
| --- | --- | --- |
| Paper-cut folder | Rotate to fit, then minimize area | 乙 / 乙 |
| Radio play | Satisfy the cast dependencies and exact output order | 乙丁戊 / 乙丁戊 |
| Family photos | Honor adjacency, center and relative order | CAEDB / CAEDB |
| Riddle night | Compare pooled totals | 竹队 / 竹队 |
| Stop motion | Three distinct, filmable reconciliations using only the named props | Pass / pass |
| Greenhouse note | Replace Friday's task only. Preserve Tuesday's duplicate text, spacing and line breaks | Exact / exact |
| Ceramic relief | Choose 乙 and justify legibility, blue tone and contrast | Pass / pass |
| Choir accompaniment | Choose B and explain the live cue and preserved harmony | Pass / pass |

The fixture author reviewed the three open-ended pairs against the written rubrics with the version identities hidden and label order varied. This was another model session from the same family, not a human panel. The labels, judgments, reasons and answer digests are in [review.json](review.json). A grader might weigh small differences in wording or sentence counts differently. The qualitative judgments are available for inspection. The offline verifier checks their association with these exact answers.

## How the comparison was run

1. Keep [V2 at 7fe7141](https://github.com/Matt1919/codex-mode-router/commit/7fe71416301dd09b0c9710f7b83f027f72173215). [Freeze V3 at cf77263](https://github.com/Matt1919/codex-mode-router/commit/cf772632c01065d57f3bb55adc58ba219b37634e) before soliciting new scenarios.
2. A separate agent without the implementation or prior prompts wrote two batches of fictional tasks, with broad categories to cover and prior examples excluded. [Lock the suite and runner at 4d5cad3](https://github.com/Matt1919/codex-mode-router/commit/4d5cad363f849e8de322835a8acc567692728eb8). Keep scoring criteria outside the workspaces. No version, skill, alias or mode hints in the prompts. The tested routing rules and skills were unchanged after the results.
3. Run each of the 17 steps once in each version, 34 distinct ephemeral CLI sessions. No rerolls. Alternate which arm is submitted first, with two workers. Start a clean directory for each version and scenario. Only its files persist between steps. No earlier chat turns, session identifiers or saved answers are included in later prompts.
4. Use Windows, Codex CLI `0.178.0-alpha.5`, configured model `gpt-6.3-astra` with medium reasoning per call and a workspace-write sandbox. Both arms used the same client with V2 installed globally during the experiment. Each workspace received the pinned routing and skills plus identical scope instructions. This design tests project-level overrides. It does not isolate the accounts or independently attest which backend served each call.
5. Capture final answers, hashes, observable command-output markers and workspace changes. The runner compares regular files below 2 MB, skips symlinks and Python cache directories, and sees only final differences. It cannot rule out reverted writes, actions outside the folder or loading via a different channel. The `wzy-mode` header appeared in 6/17 V2 sessions and 10/17 V3 sessions. Several correct short answers had no header marker. A marker is separate from task correctness.

After the comparison, two additional **unscored** checks used the installed V3 in fresh directories without a project override. A music-stand recommendation respected the size limit and showed a preference scope lookup. A Python explanation correctly described a shared mutable default, with no visible technical skill header. Neither directory gained a file. These checks cover a single host and are excluded from the paired data.

## Reproduce

For offline checks, use Python 3.10+ in the repository root. No model calls or credentials are needed.

```sh
python -B -m unittest discover -s tests -v
python -B proof/v3/verify.py
```

The verifier checks the [file digests](hashes.json), session uniqueness, complete pairs, response and prompt digests, exact text and review bindings. The tests also assert the published misses. Checksums help detect accidental changes. They do not authenticate the service that produced the recordings.

For a fresh experiment, use a full Git clone containing both commits and a configured Codex CLI in a disposable environment. Review [live.py](live.py) and the prompts first. A full run makes **34 real requests** against your account quota. Use an empty private output directory outside the clone. Keep personal profiles, project work and credentials out of the test workspaces.

```sh
python proof/v3/live.py --out ../private-trial --jobs 2
python proof/v3/verify.py --live ../private-trial
```

New answers need new blind review. The live verifier leaves those six outcomes pending unless a machine-checkable requirement already failed. A different state filename needs separate inspection. Never publish unreviewed logs or private databases. Once a model or maintainer has seen this suite, treat it as a regression set for future releases and draw new tasks for a fresh comparison.
