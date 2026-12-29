"""Offline scene admission against a trusted reviewed manifest."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import sys

TARGETS = {"local": "internal_allowed", "repo": "private_repository_allowed",
           "farm": "third_party_render_allowed"}
TEXT = """kind role source_url author rights_holder license_url license_checked_at
attribution format sha256 path restrictions""".split()
FIELDS = set(TEXT + ["asset_id", "depends_on", "byte_size", "verification_status"])


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate key " + key)
        result[key] = value
    return result


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][\w.-]*", value, re.ASCII),
            "invalid asset ID")
    return value


def refs(values):
    require(isinstance(values, list), "expected ID array")
    return sorted(set(map(identifier, values)))


def resolve(doc):
    require(isinstance(doc, dict) and set(doc) == {"assets", "scene"}
            and isinstance(doc["assets"], list), "invalid manifest")
    index = {}
    paths = set()
    for item in doc["assets"]:
        require(isinstance(item, dict), "invalid record")
        key = identifier(item.get("asset_id"))
        require(key not in index, "duplicate ID " + key)
        path = item.get("path")
        require(isinstance(path, str) and path not in paths, key + ": missing or duplicate path")
        paths.add(path)
        index[key] = item

    pending = [(key, False) for key in refs(doc["scene"])]
    require(pending, "empty scene")
    active, done = set(), set()
    while pending:
        key, leaving = pending.pop()
        if leaving:
            active.remove(key)
            done.add(key)
        elif key not in done:
            require(key in index, "missing record " + key)
            require(key not in active, "cycle at " + key)
            active.add(key)
            pending.append((key, True))
            pending.extend((child, False) for child in refs(index[key].get("depends_on")))
    return [index[key] for key in sorted(done)]


def verify(root, item):
    key = item["asset_id"] + ": "
    require(FIELDS <= item.keys() <= FIELDS.union(TARGETS.values()), key + "invalid fields")
    for field in TEXT:
        value = item[field]
        require(isinstance(value, str) and value.strip().lower() not in
                {"", "unknown", "pending", "hold", "tbd", "?", "n/a"}, key + field)
    stamp = item["license_checked_at"]
    require(datetime.date.fromisoformat(stamp).isoformat() == stamp, key + "invalid date")
    require(item["verification_status"] == "verified", key + "unverified")
    require(type(item["byte_size"]) is int and item["byte_size"] > 0, key + "size")
    require(re.fullmatch("[0-9a-f]{64}", item["sha256"]), key + "invalid digest")

    path = root
    for part in item["path"].split("/"):
        require(part not in ("", ".", "..") and "\\" not in part and ":" not in part,
                key + "unsafe path")
        path = path / part
        require(not path.is_symlink(), key + "link")
    require(path.resolve(strict=True).is_relative_to(root) and path.is_file()
            and path.stat().st_nlink == 1, key + "unsafe file")
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    require(digest == item["sha256"], key + "hash mismatch")
    require(path.stat().st_size == item["byte_size"], key + "size mismatch")


def check(manifest, target):
    require(not manifest.is_symlink() and manifest.is_file(), "invalid manifest file")
    root = manifest.resolve(strict=True).parent
    items = resolve(json.loads(manifest.read_text(encoding="utf8"), object_pairs_hook=unique))
    for item in items:
        verify(root, item)
    blockers = {}
    for destination, field in TARGETS.items():
        blockers[destination] = [item["asset_id"] for item in items if item.get(field) is not True]
    return {"assets": [item["asset_id"] for item in items], "blocked_by": blockers,
            "status": "HOLD" if blockers[target] else "PASS"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("target", choices=TARGETS)
    args = parser.parse_args()
    try:
        result = check(args.manifest, args.target)
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        result = {"status": "ERROR", "reason": str(exc)}
    print(json.dumps(dict(result, target=args.target), sort_keys=True))
    return {"PASS": 0, "HOLD": 1, "ERROR": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
