#!/usr/bin/env python3
"""Validate editorial candidates; prepare an append-only atomic catalog update.
This script never scrapes or republishes newspaper content. Provide independently
written dictionary entries for distinct headwords verified in public coverage.
"""
import argparse, datetime as dt, json, re, unicodedata, urllib.request, hashlib
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

def key(s):
    # Case, compatibility characters, spaces and hyphen variants cannot
    # create a separate headword. Candidate writers must supply the lemma.
    s = unicodedata.normalize("NFKC", s).casefold().strip()
    return re.sub(r"[\s\-‐‑‒–—−']", "", s.replace("’", "'"))

def read(base, name):
    if base.startswith("https://"):
        with urllib.request.urlopen(base.rstrip("/") + "/" + name, timeout=30) as r:
            raw = r.read(8_000_001)
            if len(raw) > 8_000_000: raise ValueError("Oversized catalog file")
            return json.loads(raw)
    return json.loads((Path(base) / name).read_text(encoding="utf-8"))

def assert_entry(e):
    for field in ("word", "pos", "meaning"):
        if not isinstance(e.get(field), str) or not e[field].strip():
            raise ValueError("Missing " + field)
    for field in ("synonyms", "examples"):
        if not isinstance(e.get(field), list) or not e[field] or not all(isinstance(x,str) and x.strip() for x in e[field]):
            raise ValueError("Missing " + field)
    if not isinstance(e.get("antonyms"), list) or not all(isinstance(x,str) and x.strip() for x in e["antonyms"]):
        raise ValueError("Invalid antonyms")
    if not e["antonyms"] and not e.get("antonym_note"):
        raise ValueError("Missing direct antonym explanation")

def validate(manifest, shards):
    if manifest["schema"] != 2 or len(shards) != len(manifest["parts"]):
        raise ValueError("Manifest mismatch")
    all_words = [e for part in shards for e in part]
    seen = set()
    for e in all_words:
        assert_entry(e)
        k = key(e["word"])
        if not k or k in seen: raise ValueError("Duplicate existing headword: " + e["word"])
        seen.add(k)
    if len(all_words) != manifest["count"] or sum(bool(e.get("editorial")) for e in all_words) != manifest["editorial_count"]:
        raise ValueError("Existing count mismatch")
    return seen

def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n",encoding="utf-8")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--catalog", required=True, help="Local catalog directory or pinned GitHub raw commit URL")
    p.add_argument("--candidates", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path, help="New empty directory for changed files only")
    args=p.parse_args()
    manifest=read(args.catalog,"catalog.json")
    if not all(re.fullmatch(r"catalog-[0-9]{2,3}\.json", n) for n in manifest["parts"]):
        raise ValueError("Unsupported shard name")
    shards=[read(args.catalog,n) for n in manifest["parts"]]
    seen=validate(manifest,shards)
    candidates=json.loads(args.candidates.read_text(encoding="utf-8"))
    if not isinstance(candidates,list) or len(candidates)>30: raise ValueError("Expected list of at most 30 reviewed candidates")
    accepted=[]; skipped=[]
    for e in candidates:
        word=unicodedata.normalize("NFKC",e["word"]).strip().casefold()
        k=key(word)
        if k in seen:
            skipped.append(word)
            continue
        e=dict(e,word=word,editorial=True,source="Original editorial-learning entry")
        if not re.fullmatch(r"[a-z]+(?:[- ][a-z]+)*",word):
            raise ValueError("Invalid candidate headword: "+word)
        assert_entry(e)
        if not all(isinstance(e.get(f),str) and e[f].strip() for f in ("urdu","topic","article")):
            raise ValueError("Missing Urdu, topic or source: "+word)
        u=urlparse(e["article"])
        if u.scheme!="https" or not (u.hostname=="dawn.com" or (u.hostname or "").endswith(".dawn.com")):
            raise ValueError("Expected verified Dawn source URL")
        if any(key(x)==k for x in e["synonyms"]):
            raise ValueError("Synonym equals headword: "+word)
        seen.add(k); accepted.append(e)
    print(json.dumps({"added":len(accepted),"duplicates_skipped":skipped,"new_total":manifest["count"]+len(accepted)},ensure_ascii=False))
    if not accepted: return
    if manifest["count"]+len(accepted)>100000: raise ValueError("App catalog limit reached")
    if args.out.exists() and any(args.out.iterdir()): raise ValueError("Output directory must be empty")
    args.out.mkdir(parents=True,exist_ok=True)
    changed=set()
    for e in accepted:
        if len(shards[-1])>=1000:
            if len(shards)>=120: raise ValueError("App shard limit reached")
            name=f"catalog-{len(shards)+1:02d}.json"
            if name in manifest["parts"]: raise ValueError("Existing shard name collision")
            manifest["parts"].append(name)
            shards.append([])
        shards[-1].append(e); changed.add(len(shards)-1)
    manifest["count"]+=len(accepted)
    manifest["editorial_count"]+=len(accepted)
    now=dt.datetime.now(ZoneInfo("Asia/Karachi"))
    manifest["generated_at"]=now.date().isoformat()
    manifest["version"]=now.strftime("%Y-%m-%d.%H%M%S")
    validate(manifest,shards)
    for i in sorted(changed):
        name=manifest["parts"][i]
        write(args.out/name,shards[i])
        manifest.setdefault("part_hashes",{})[name]=hashlib.sha256((args.out/name).read_bytes()).hexdigest()
    write(args.out/"catalog.json",manifest)

if __name__=="__main__": main()
