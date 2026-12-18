"""Read-only check for local text replacements in existing Word paragraphs."""
import argparse
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

DOC = "word/document.xml"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
LIMIT = 32 * 1024 * 1024


def members(z):
    items = z.infolist()
    if len(items) != len({i.filename for i in items}):
        raise ValueError("duplicate package names")
    return {i.filename for i in items if not i.is_dir()}


def tree(z, name):
    if z.getinfo(name).file_size > LIMIT:
        raise ValueError("oversize XML part")
    data = z.read(name)
    if b"<!DOCTYPE" in data.replace(b"\x00", b"").upper():
        raise ValueError("DTD not allowed")
    return ET.fromstring(data)


def paragraphs(root):
    body = root.find(W + "body")
    if body is None:
        raise ValueError("requires standard Word main body")
    return list(body.iter(W + "p"))


def text_nodes(para):
    # A drawing can contain complete paragraphs inside its host paragraph.
    for child in para:
        if child.tag == W + "p":
            continue
        if child.tag == W + "t":
            yield child
        else:
            yield from text_nodes(child)


def same(a, b):
    # Ignore attribute order and namespace prefixes, preserve all text and props.
    return (a.tag == b.tag and a.attrib == b.attrib and a.text == b.text
            and a.tail == b.tail and len(a) == len(b)
            and all(same(x, y) for x, y in zip(a, b)))


def same_part(a, b, name):
    if name.endswith((".xml", ".rels")):
        return same(tree(a, name), tree(b, name))
    with a.open(name) as x, b.open(name) as y:
        while True:
            left, right = x.read(65536), y.read(65536)
            if left != right:
                return False
            if not left:
                return True


def compare(original, result, allowed):
    with ZipFile(original) as a, ZipFile(result) as b:
        names, final = members(a), members(b)
        root1, root2 = tree(a, DOC), tree(b, DOC)
        p1, p2 = paragraphs(root1), paragraphs(root2)
        if not allowed or min(allowed) < 1 or max(allowed) > len(p1):
            raise ValueError("allow original paragraph IDs starting at 1")
        if len(p1) != len(p2):
            return dict(ok=False, reason="paragraph count changed")
        changed = []
        for idx, (old, new) in enumerate(zip(p1, p2), 1):
            x, y = list(text_nodes(old)), list(text_nodes(new))
            if [t.text for t in x] != [t.text for t in y]:
                changed.append(idx)
            if idx in allowed and len(x) == len(y):
                for left, right in zip(x, y):
                    right.text = left.text
        other = sorted((names ^ final) | {n for n in (names & final) - {DOC}
                                          if not same_part(a, b, n)})
        out = sorted(set(changed) - allowed)
        body_diff = not same(root1, root2)
        return dict(ok=set(changed) == allowed and not (other or body_diff),
                    text_changed=changed, unexpected_paragraphs=out,
                    unedited_allowed=sorted(allowed - set(changed)),
                    other_parts=other, remaining_body_difference=body_diff)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("result", type=Path, nargs="?")
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--list", action="store_true", help="show local text previews")
    options.add_argument("--allow", type=int, nargs="+", help="1-based body paragraph IDs")
    args = parser.parse_args()
    if args.list:
        with ZipFile(args.original) as z:
            members(z)
            for idx, p in enumerate(paragraphs(tree(z, DOC)), 1):
                print(idx, "".join(t.text or "" for t in text_nodes(p))[:72])
        return 0
    if not args.result:
        parser.error("result file required")
    result = compare(args.original, args.result, set(args.allow))
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, BadZipFile, ET.ParseError,
            RuntimeError, LookupError) as error:
        print("Cannot verify:", error, file=sys.stderr)
        sys.exit(2)
