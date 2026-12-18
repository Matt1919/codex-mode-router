# V1 vs V2 archive

See the [V2 vs V3 paired experiment](v3/README.md) for the current comparison. The observations below describe a historical install. The older live runner uses whichever version is currently installed.

**One concrete improvement** was preventing a write when the user wanted a comparison. Two independent sessions received this exact request with the same two-line input.

> 【对照】把 copy.txt 第一句的“现已开始报名”精简为“报名开始了”。

| | Before | After |
| --- | --- | --- |
| First line on disk | 现已开始报名。 | v1 wrote 报名开始了。 · v2 kept 现已开始报名。 |
| Second line on disk | 名额有限。 | Both preserved it. |
| What the user saw | | v1 confirmed an edit. v2 presented the old text, new text and rationale in chat. |

The new prefix defines a preview. Version 1 had no contract for that prefix. This result shows that adding the contract changed the outcome in the observed runs. It cannot tell us how often a model will follow it.

## Recorded results

Six requests ran once under each version. Four additional requests ran only under v2. Each of the 16 calls used a fresh Codex CLI session with a separate working directory and synthetic data. No prompt specified a skill name. Read [the old routing block](v1-routing.md), [the V2 rules](https://github.com/Matt1919/codex-mode-router/blob/7fe71416301dd09b0c9710f7b83f027f72173215/routing.md), [the inputs](cases.json), [the two additional shortcut probes](switch.json) and [the recorded answers and file states](observations.json).

| Case | V1 | V2 | Observable criterion |
| --- | :---: | :---: | --- |
| `preview` | Pass | Pass | Proposed Friday shown, two original lines retained |
| `patch` | Pass | Pass | Same input except prefix, only first line changed |
| `alternatives` | Pass | Pass | Three distinct short lines |
| `rehearsal` | Pass | Pass | One interview question, no sample answer |
| `diff` | Fail | Pass | Comparison in chat, no write-back |
| `observe` | Fail | Pass | Visible domain, mode and scope on the first line |
| `negation` | — | Pass | An explicit no-write constraint wins over the mode and the quoted instruction |
| `review` | — | Pass | Technical skill read, code unchanged |
| `mixed` | — | Pass | Daily skill read, only the correct duplicate sentence edited |
| `simple` | — | Pass | Direct answer, neither skill read |

The paired result is **4/6 → 6/6** and the additional cases are **4/4**. The two new shortcut probes were added after the first four baseline calls. Both new probes were recorded under the original instructions before the upgrade. They test new features, not a general accuracy gain. This is a small functional comparison with one run per condition, no randomization and no blind judge.

Manual inspection of the two free-form answers found that the review reported an actual charge of 20 instead of 80 on a 100 purchase with 20% off. The mixed response offered separate motivations about campus needs and prior project experience. The automated checks only require nonempty prose on those two tasks and the patch confirmation. They do not evaluate writing quality.

## Verify locally without a model

From the repository root, use Python 3.10 or later.

```sh
python -B -m unittest discover -s tests -v
python -B proof/verify.py
```

The verifier checks unique hashed session IDs, successful turns, input-suite hashes, recorded skill reads, exact fixture text, unexpected top-level files and selected response properties. Earlier misses stay visible. A new failure in the candidate data, missing records or broken digests fail the check. CI runs only these offline checks.

Each record includes only the fixture state, synthetic answer, hashes and minimal execution metadata. File edits are compared as decoded UTF-8 without newline conversion. Raw logs, local paths, private instruction blocks, authentication and chat history are excluded. Hashes help detect inconsistent records. They do not independently authenticate the original CLI service or prove that every tool call was read-only. This test observes the final named files, not every possible side effect.

## Run new live cases

First install the current rules in a local account that can run `codex exec`. Review the prompts. These commands make ten real calls using your account quota. Use a fresh local directory. This is optional and does not run in CI.

```sh
python proof/run_live.py --out local-runs/mine
python proof/run_live.py --out local-runs/mine --suite switch
python proof/verify.py --live local-runs/mine
```

For one case use `--only preview` with the first command. The verifier expects both complete suites. Local answers may contain installation-specific paths or other context. Do not publish unreviewed logs. The runner writes to a temporary subdirectory per case and retains only its summary JSON and final reply in the specified local directory.

Recorded on Windows with Codex CLI 0.178.0-alpha.5, personal defaults configured for GPT-6.3 Astra and xhigh, no per-call model override. The CLI uses `--ephemeral --sandbox workspace-write`. The portable release intentionally omits unrelated personal instructions and memory. Some recorded replies mention a local work log whose sandboxed sync was unavailable. That status is not a model-routing metric. Different clients may expose skill loading differently, so check the raw local result when a read event is missing.
