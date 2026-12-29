"""Local, metadata-only comparison. No network operations."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys | set(optional.split()),
            "invalid schema, expected " + required)


def string(s):
    require(isinstance(s, str) and s.strip() == s and s and s.isprintable(), "invalid text")
    return s


def url(s):
    p = urlsplit(string(s))
    require(p.scheme == "https" and p.hostname and not p.query and not p.fragment
            and p.username is None and " " not in s and "\\" not in s and p.port in (None,443),
            "expected clean HTTPS permalink")


def utc(s):
    require(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", string(s)),
            "expected UTC seconds with Z")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "duplicate JSON key")
    return dict(pairs)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)


CONTEXT = "provider metric region scope synthetic"


def snapshot(doc):
    fields(doc, CONTEXT + " utc approved_manual items")
    require(doc["approved_manual"] is True and type(doc["synthetic"]) is bool, "unapproved input")
    for key in ("provider", "metric", "scope"):
        string(doc[key])
    require(re.fullmatch("[A-Z]{2}", string(doc["region"])), "invalid region")
    require(isinstance(doc["items"], list), "expected items list")
    items = {}
    for row in doc["items"]:
        fields(row, "trend_id source_url idea", "counter")
        key = string(row["trend_id"])
        require(key not in items, "duplicate trend_id")
        url(row["source_url"])
        string(row["idea"])
        count = row.get("counter")
        require(count is None or (type(count) is int and 0 <= count < 2**64), "invalid counter")
        items[key] = row
    return utc(doc["utc"]), items


def links(registry, context, ids):
    fields(registry, "provider synthetic assets")
    require(registry["provider"] == context["provider"] and
            registry["synthetic"] is context["synthetic"], "registry context mismatch")
    require(isinstance(registry["assets"], list), "expected assets list")
    seen = set()
    result = {key: [] for key in ids}
    for asset in registry["assets"]:
        fields(asset, "trend_id asset_id source_url license attribution destinations status",
               "reviewer submitted_by reviewed_utc evidence_url sha256")
        key = string(asset["trend_id"])
        aid = string(asset["asset_id"])
        require(key in ids and aid not in ids and aid not in seen, "invalid asset link")
        seen.add(aid)
        url(asset["source_url"])
        string(asset["license"])
        string(asset["attribution"])
        dest = asset["destinations"]
        require(isinstance(dest, list) and all(string(d) for d in dest), "invalid destinations")
        require(asset["status"] in ("HOLD", "REVIEWED"), "invalid status")
        if asset["status"] == "REVIEWED":
            require(dest and string(asset.get("reviewer")).casefold() !=
                    string(asset.get("submitted_by")).casefold(), "independent review required")
            utc(asset.get("reviewed_utc"))
            url(asset.get("evidence_url"))
            require(re.fullmatch("[0-9a-f]{64}", string(asset.get("sha256"))), "invalid hash")
        result[key].append({**asset, "automatic_permission": False})
    return result


def compare(before, after, registry=None):
    t0, a = snapshot(before)
    t1, b = snapshot(after)
    context = {k: before[k] for k in CONTEXT.split()}
    require(all(after[k] == v for k, v in context.items()), "snapshot context mismatch")
    seconds = int((t1-t0).total_seconds())
    require(seconds > 0, "timestamps must increase")
    ids = a.keys() | b.keys()
    assets = links(registry, context, ids) if registry is not None else {}
    rows = []
    for key in sorted(ids):
        x, y = a.get(key, {}), b.get(key, {})
        if x and y:
            require(x["source_url"] == y["source_url"], "changed source permalink")
        p, q = x.get("counter"), y.get("counter")
        delta = None if None in (p, q) else q-p
        rows.append(dict(trend_id=key, source_url=(y or x)["source_url"], idea=(y or x)["idea"],
                         present=[bool(x), bool(y)], counters=[p,q], delta=delta,
                         per_hour=None if delta is None else delta*3600/seconds,
                         trend_rights="HOLD", linked_assets=assets.get(key, [])))
    return dict(**context, utc=[before["utc"],after["utc"]], elapsed_seconds=seconds,
                purpose="REFERENCE_ONLY", rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--registry")
    args = parser.parse_args()
    try:
        data = read(args.registry) if args.registry else None
        require(not args.registry or data is not None, "empty registry")
        print(json.dumps(compare(read(args.before), read(args.after), data), indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
