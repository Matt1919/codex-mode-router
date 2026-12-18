# Changelog

## Default v3.0.0

First packaged Default release. [Download the ZIP](https://github.com/Matt1919/codex-mode-router/releases/download/v3.0.0/codex-mode-router-default-v3.0.0.zip) · [安装与回退](docs/default.md) · [English instructions](README.md)

- The routing block, two skills, preference helper and DOCX guard match [the evaluated V3 runtime](https://github.com/Matt1919/codex-mode-router/tree/b88eb3d44b7490abe2684dcec7e77b0123a0af46). Existing V3 users can check their installation without reinstalling.
- A deterministic ZIP bundles only the files on the [build list](https://github.com/Matt1919/codex-mode-router/blob/v3.0.0/build_default.py). Each installation starts with its own preferences or retains its existing local profile.
- The installer supports `--version` and a read-only `--check`. It still previews by default, creates backups on change and guards against unrecognized or concurrently modified files.
- The release includes bilingual setup instructions, recovery steps and SHA-256 verification. The [source and offline tests](https://github.com/Matt1919/codex-mode-router/tree/v3.0.0/tests) remain available separately.

[Paired V2 and V3 results](https://github.com/Matt1919/codex-mode-router/blob/v3.0.0/proof/v3/README.md) cover 34 sessions. The observed gain was in reusing saved preferences. Standalone outcomes were tied. Replaying the records checks the data, without making new model calls.

## Earlier source versions

- V3 added cross-domain decisions and scoped local preferences. Current task constraints take priority.
- V2 added explicit modes, protected previews, local edit checks and managed installation. [V1 and V2 comparison](https://github.com/Matt1919/codex-mode-router/blob/v3.0.0/proof/README.md).

The technical workflow draws design inspiration from [Pstack](https://github.com/poteto/plugins/tree/main/pstack). The package is independent and does not install that plugin or a separate research log.
