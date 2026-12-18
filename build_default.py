"""Build the portable Default release from the explicit installer allowlist."""
import argparse
import hashlib
from pathlib import Path
import zipfile

import install

ROOT = install.ROOT
FOLDER = "codex-mode-router-default"
ASSET = f"{FOLDER}-v{install.VERSION}.zip"
SUMS = "SHA256SUMS.txt"
CONTENTS = ("README.md", "CHANGELOG.md", "docs/zh.md", "docs/default.md",
            "install.py", "routing.md", *install.FILES[1:])


def build(output):
    output.mkdir(parents=True, exist_ok=True)
    target = output / ASSET
    if target.exists() or (output / SUMS).exists():
        raise FileExistsError("Choose a fresh output directory.")
    # Text-only input, LF line endings and stored entries avoid platform-specific
    # file times, permission flags and compressor version differences.
    entries = {}
    for name in sorted(CONTENTS):
        raw = install.read(ROOT, name)
        if not raw:
            raise ValueError(f"Missing or empty release file: {name}")
        entries[name] = raw.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
    with zipfile.ZipFile(target, "x") as archive:
        for name, data in entries.items():
            info = zipfile.ZipInfo(f"{FOLDER}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    with (output / SUMS).open("x", encoding="ascii", newline="\n") as f:
        f.write(f"{digest}  {ASSET}\n")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(build(args.out))
    print((args.out / SUMS).read_text(encoding="ascii").strip())
