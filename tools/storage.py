"""Inventory ignored output/storage. Only explicitly released redundant files can go."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from collections import defaultdict

REPO = Path(__file__).resolve().parents[1]
ORIGIN = "https://github.com/RajaKapau/riffat-ai-animation-studio-public.git"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(repo):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True,
                                       timeout=30).strip()

    branch = git("symbolic-ref", "HEAD")
    commit = git("rev-parse", "HEAD")
    if git("remote", "get-url", "origin") != ORIGIN or git("status", "--porcelain"):
        raise ValueError("unexpected origin or dirty checkout")
    for name in ("tools/storage.py", "tools/storage.json", "STATUS.json"):
        if git("rev-parse", "HEAD:" + name) != git("hash-object", "--no-filters", name):
            raise ValueError("unverified " + name)
    if git("ls-files", "output/storage"):
        raise ValueError("tracked storage")
    if git("ls-remote", "--exit-code", "origin", branch) != commit + "\t" + branch:
        raise ValueError("remote mismatch")
    return commit


def category(path):
    if path.suffix.lower() == ".zip":
        return "zip"
    if path.suffix.lower() in (".mp4", ".webm", ".mov"):
        return "preview"
    if path.suffix in (".tmp", ".part", ".blend1"):
        return "temporary"
    return "cache" if "cache" in path.parts else "other"


def run(repo, required=0, apply=False):
    policy = json.loads((repo / "tools/storage.json").read_text())
    status = json.loads((repo / "STATUS.json").read_text())
    root = repo / "output/storage"
    if root.resolve() != root or not root.is_dir():
        raise ValueError("expected real output/storage directory")
    count = policy["keep_previous"]
    order = [policy["active"], *policy["previous"]]
    if (type(count) is not int or not 0 <= count <= 2 or required < 0
            or order[0] != status["snapshot"] or len(set(order)) != len(order)):
        raise ValueError("invalid retention or snapshot")
    keep = set(order[:count + 1]) | set(policy["unreproducible"])
    disk = shutil.disk_usage(root)
    groups = defaultdict(list)
    files, protected, released = {}, {}, {}
    assets = status["assets"]
    hashes = {a["sha256"] for a in assets.values()}
    inventory = {rev: {"retain": rev in keep, "bytes": 0, "files": 0} for rev in order}
    report = dict(disk=disk._asdict(), required=required, space_ok=disk.free >= required,
                  checkpoints=inventory, files=files, protected=protected,
                  recovery_expected=assets, mode="apply" if apply else "dry-run",
                  candidates={}, deleted=[], verified=None, blocked=None)

    def fail(error):
        raise error

    for folder, dirs, names in os.walk(root, onerror=fail):
        dirs.sort()
        for name in sorted(dirs + names):
            path = Path(folder) / name
            rel = path.relative_to(root)
            key = str(rel)
            if path.is_symlink() or path.is_mount() or name == ".git":
                raise ValueError("unsafe path " + key)
            if name in dirs:
                continue
            if not path.is_file():
                raise ValueError("special file " + key)
            sha = digest(path)
            size = path.stat().st_size
            kind = category(rel)
            files[key] = dict(bytes=size, sha256=sha, kind=kind)
            groups[sha].append(key)
            rev = rel.parts[0]
            if rev in inventory:
                inventory[rev]["bytes"] += size
                inventory[rev]["files"] += 1
            receipt = policy["disposable"].get(key, {})
            if rev not in inventory or rev in keep or rev in ("sources", "recovery"):
                protected[key] = "retained or unmanaged"
            elif (name in assets or sha in hashes or "sources" in rel.parts
                  or any(rel.is_relative_to(p) for p in policy["protected"])):
                protected[key] = "source or recovery"
            elif (kind == "other" or receipt.get("sha256") != sha
                  or receipt.get("dependency_free") is not True
                  or not receipt.get("summary", "").strip()):
                protected[key] = "no matching release"
            else:
                released[key] = sha

    report["recovery_matches"] = {
        name: sorted(k for k in groups.get(asset["sha256"], [])
                     if files[k]["bytes"] == asset["bytes"])
        for name, asset in assets.items()
    }
    report["duplicates"] = [sorted(g) for _, g in sorted(groups.items()) if len(g) > 1]
    report["bytes"] = sum(f["bytes"] for f in files.values())
    for key, sha in sorted(released.items()):
        copies = sorted(k for k in groups[sha] if k in protected)
        if copies:
            report["candidates"][key] = copies[0]
        else:
            protected[key] = "last copy"
    report["potential_bytes"] = sum(files[k]["bytes"] for k in report["candidates"])
    try:
        report["verified"] = verify(repo)
        if not report["space_ok"]:
            raise ValueError("insufficient space")
        if apply:
            for key, copy in sorted(report["candidates"].items()):
                for item in (key, copy):
                    path = root / item
                    if (path.resolve() != path or path.stat().st_nlink != 1
                            or digest(path) != files[key]["sha256"]):
                        raise ValueError("changed or linked file " + item)
                (root / key).unlink()
                report["deleted"].append(key)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        report["blocked"] = str(error)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--required-bytes", type=int, default=0)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        result = run(REPO, args.required_bytes, args.apply)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        result = {"blocked": str(exc)}
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(int(result["blocked"] is not None))
