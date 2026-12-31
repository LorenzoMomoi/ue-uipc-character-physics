"""Strict full-tree SHA-256 inventory plus a static portability screen."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
import stat
import sys

MANIFEST = "SHA256SUMS.txt"
TEXT = set((".py .ps1 .bat .cmd .sh .ini .cfg .toml .json .jsonl .yaml .yml "
            ".csv .tsv .txt .md .html .js .xml .uproject .uplugin .cs .cpp .h").split())
SUSPECT = re.compile(
    r"""(?ix)
    (?<![a-z0-9_])[a-z]:[\\/] | file:[/]{1,3} | \\\\[\w.-]+[\\/] |
    (?:^|[\s='"(<\[]|:(?!//)) (?: /{1,2}[\w.-]+/ | ~[\\/] | %[\w]+%[\\/] |
                            \$(?:env:)?[\w]+[\\/] ) |
    (?<![\w.])\.\.[\\/]
    """
)


def reject_link(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
        raise ValueError(f"link or reparse point: {path}")
    return info


def inventory(root):
    items = {}
    keys = set()

    def visit(folder):
        for path in folder.iterdir():
            info = reject_link(path)
            name = path.relative_to(root).as_posix()
            if name.casefold() in keys:
                raise ValueError(f"case collision: {name}")
            keys.add(name.casefold())
            if stat.S_ISDIR(info.st_mode):
                visit(path)
            elif stat.S_ISREG(info.st_mode):
                items[name] = path
            else:
                raise ValueError(f"special file: {name}")

    visit(root)
    return items


def read_manifest(path):
    entries = {}
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        if not match:
            raise ValueError(f"invalid manifest line {number}")
        digest, name = match.groups()
        if (name == MANIFEST or name in entries or PureWindowsPath(name).anchor
                or "\\" in name or ":" in name
                or any(p in ("", ".", "..") or p.endswith((" ", ".")) for p in name.split("/"))):
            raise ValueError(f"duplicate or unsafe path at line {number}")
        entries[name] = digest.lower()
    if not entries:
        raise ValueError("empty manifest")
    return entries


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        yield from value.keys()
        for child in value.values():
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)


def inspect_text(path, forbidden):
    hits = []
    with path.open(encoding="utf-8-sig") as stream:
        for n, line in enumerate(stream, 1):
            if SUSPECT.search(line) or any(term in line.casefold() for term in forbidden):
                hits.append(n)
    if path.suffix.lower() in (".json", ".uproject", ".uplugin"):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for value in strings(data):
            if SUSPECT.search(value) or any(term in value.casefold() for term in forbidden):
                hits.append("decoded")
                break
    return hits


def verify(root, forbidden):
    files = inventory(root)
    if MANIFEST not in files:
        raise ValueError("missing " + MANIFEST)
    expected = read_manifest(files.pop(MANIFEST))
    errors = 0
    scanned = 0
    for name in sorted(files.keys() | expected.keys()):
        if name not in files:
            print("MISSING", name)
            errors += 1
            continue
        path = files[name]
        if name not in expected:
            print("UNLISTED", name)
            errors += 1
        elif sha256(path) != expected[name]:
            print("HASH", name)
            errors += 1
        if any(term in name.casefold() for term in forbidden):
            print("FORBIDDEN NAME", name)
            errors += 1
        if path.suffix.lower() in TEXT:
            scanned += 1
            hits = inspect_text(path, forbidden)
            if hits:
                print("PATH REVIEW", name, hits[:10])
                errors += 1
    print(f"listed={len(expected)} found={len(files)} text={scanned} errors={errors}")
    return int(bool(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--forbid", action="append", default=[], help="literal legacy marker")
    args = parser.parse_args()
    try:
        root = args.root.absolute()
        if ".." in root.parts:
            raise ValueError("choose a root without parent traversal")
        for part in (*reversed(root.parents), root):
            reject_link(part)
        return verify(root, [x.casefold() for x in args.forbid if x])
    except (OSError, ValueError, RecursionError) as error:
        print("FAIL", error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
