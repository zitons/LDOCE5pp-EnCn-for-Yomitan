"""Independent audit #3: does the CURRENT code reproduce the SHIPPED full zip?

Rebuilds the Pass-A index, replays the provisional alias plan exactly as
build() does, then re-renders a stratified sample of expressions taken from the
shipped package and byte-compares the resulting term rows against the shipped
ones. Does not trust or call the converter's own validator.
"""
import argparse
import json
import random
import re
import sys
import glob
import os
import zipfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ldoce2yomitan import (  # noqa: E402
    TermIndex, LdoceRenderer, classify_record, iter_records, strip_invisible,
    extract_tags, pos_tags_rules, sc, norm_target, sanitize_strings, drop_dups_in_tree, sc_has_text,
    ENTRY_SCORE, REDIRECT_SCORE,
    derivative_rules, redirect_rules,
)

SIDE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "extract", "LDOCE5++ V 2-15.mdx.txt")
def _find_zip():
    """Newest non-debug package in yomitan_full (an explicit argv[1] wins).

    The zip name carries the revision date, so a hardcoded path silently goes
    stale the moment the dictionary is rebuilt -- which then makes an audit
    report on the WRONG package. Discover it instead.
    """
    cands = [p for p in glob.glob(os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "yomitan_full", "LDOCE5pp_Yomitan_*.zip"))
             if '_DEBUG' not in p]
    if not cands:
        raise SystemExit('no package found in yomitan_full/')
    return max(cands, key=os.path.getmtime)


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("package", nargs="?", help="Full Yomitan ZIP to audit")
parser.add_argument("--source", default=SIDE, help="Extracted MDX text used to build the package")
args = parser.parse_args()
ZIP = args.package or _find_zip()
random.seed(11)

z = zipfile.ZipFile(ZIP)
target_language = json.loads(z.read("index.json")).get("targetLanguage")
if target_language not in {"zh", "en"}:
    raise SystemExit(f"unsupported targetLanguage: {target_language!r}")
banks = sorted((n for n in z.namelist() if re.fullmatch(r"term_bank_\d+\.json", n)),
               key=lambda n: int(re.search(r"\d+", n).group()))
entry_keys, alias_keys = {}, {}
for bn in banks:
    for r in json.loads(z.read(bn)):
        (entry_keys if r[4] > 0 else alias_keys)[r[0]] = None
all_exprs = set(entry_keys) | set(alias_keys)

named = ["run", "get", "the", "A", "second class", "child", "improve", "begin",
         "decision", "however", "and", "money of account", "children"]
sample = [e for e in named if e in all_exprs]
topics = [e for e in entry_keys if e.endswith("-topic")]
sample += random.sample(topics, min(6, len(topics)))
sample += random.sample(list(entry_keys), min(30, len(entry_keys)))
sample += random.sample(list(alias_keys), min(15, len(alias_keys)))
sample = list(dict.fromkeys(sample))
want = set(sample)
if not want:
    raise SystemExit("no entries to audit")
print(f"sampling {len(sample)} expressions: {len(want & entry_keys.keys())} entries, "
      f"{len(want & alias_keys.keys())} aliases")

# ---- replay Pass A + provisional alias plan (identical order to build()) ----
term_index = TermIndex()
alias_rows = []
for key, content in iter_records(args.source):
    k = strip_invisible(key).strip()
    if not k:
        continue
    kind, target = classify_record(k, content)
    if kind == "entry":
        term_index.add(k)
    elif kind == "redirect":
        alias_rows.append((k, target))
print("Pass A done: unique entries", len(term_index.exact))

target_map = {}
for word, target in alias_rows:
    if target and target != word:
        target_map.setdefault(word, []).append(target)


def resolve_with(word, reachable, fold, normm):
    out, seen = [], set()
    stack = list(target_map.get(word, []))
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        hit = current
        if hit not in reachable:
            alt = fold.get(hit.casefold()) or normm.get(norm_target(hit))
            if alt:
                hit = alt
        if hit in reachable:
            out.append(hit)
        elif current in target_map:
            stack.extend(target_map[current])
    return list(dict.fromkeys(out))


prov_fold = {k.casefold(): k for k in term_index.exact}
prov_norm = {norm_target(k): k for k in term_index.exact}
for word in target_map:
    if word in term_index.exact:
        continue
    if resolve_with(word, term_index.exact, prov_fold, prov_norm):
        term_index.add_alias_word(word)

# ---- re-render sampled entries and derive alias rules from their full targets ----
renderer = LdoceRenderer(term_index, mode="bilingual" if target_language == "zh" else "mono",
                         open_panels=False)
alias_targets = {word: resolve_with(word, term_index.exact, prov_fold, prov_norm)
                 for word in sample if word in alias_keys and word not in term_index.exact}
targets_needing_rules = {target for targets in alias_targets.values() for target in targets}
key_rules = {}
derivatives = {}
rebuilt = defaultdict(list)
empty_renders = 0
for key, content in iter_records(args.source):
    k = strip_invisible(key).strip()
    if k not in want and k not in targets_needing_rules:
        continue
    kind, _ = classify_record(k, content)
    if kind != "entry":
        continue
    pos_tokens, freq_tokens = extract_tags(content)
    tags, rules = pos_tags_rules(pos_tokens, freq_tokens)
    if k in targets_needing_rules:
        key_rules[k] = " ".join(dict.fromkeys(key_rules.get(k, "").split() + rules.split()))
        for name, own_rules in derivative_rules(content):
            derivatives.setdefault((k, name), []).extend(own_rules.split())
    if k in want:
        nodes = renderer.render_record(k, content)
        if nodes and sc_has_text(nodes):
            gloss = [{"type": "structured-content", "content": drop_dups_in_tree(sc("div", nodes, cls="ld"))}]
            rebuilt[k].append([k, "", tags, rules, ENTRY_SCORE, gloss, 0, ""])
        else:
            empty_renders += 1
            print("  !! sampled source record rendered empty:", repr(k))

missed_aliases = set()
for word, targets in alias_targets.items():
    if not targets:
        print("  !! alias no longer resolvable:", repr(word))
        missed_aliases.add(word)
        continue
    rules = redirect_rules(word, targets, key_rules, derivatives)
    rebuilt[word].append([word, "", "non-lemma", rules, REDIRECT_SCORE,
                          [[t, ["redirect"]] for t in targets], 0, ""])

# ---- independent structural checks (not the converter's validator) ----
ALLOWED = {
    "br": {"tag", "data"},
    **{t: {"tag", "content", "data", "lang"} for t in
       ("ruby", "rt", "rp", "table", "thead", "tbody", "tfoot", "tr")},
    **{t: {"tag", "content", "data", "colSpan", "rowSpan", "style", "lang"} for t in ("td", "th")},
    **{t: {"tag", "content", "data", "style", "title", "open", "lang"} for t in
       ("span", "div", "ol", "ul", "li", "details", "summary")},
    "img": {"tag", "data", "path", "width", "height", "title", "alt"},
    "a": {"tag", "content", "href", "lang"},
}


def bad_keys(node, out):
    if isinstance(node, list):
        for x in node:
            bad_keys(x, out)
    elif isinstance(node, dict):
        t = node.get("tag")
        if t not in ALLOWED:
            out.append(("tag", t))
        else:
            for kk in set(node) - ALLOWED[t]:
                out.append((t, kk))
        for kk, v in node.items():
            # "style" holds a property dict (fontWeight/...), not an SC node --
            # descending into it produced a false ('tag', None) on every styled span.
            if kk not in ("data", "style"):
                bad_keys(v, out)


viol = Counter()
link_targets = set()
redirect_targets = set()
bad_redirect = 0
seqs = []
shipped = defaultdict(list)
for bn in banks:
    for r in json.loads(z.read(bn)):
        seqs.append(r[6])
        if r[0] in want:
            shipped[r[0]].append(r)
        if r[4] <= 0:
            for it in r[5]:
                if isinstance(it, list):
                    redirect_targets.add(it[0])
                    if it[0] not in entry_keys:
                        bad_redirect += 1
        for it in r[5]:
            if isinstance(it, dict) and it.get("type") == "structured-content":
                bad = []
                bad_keys(it["content"], bad)
                for b in bad:
                    viol[b] += 1
                stack = [it["content"]]
                while stack:
                    n = stack.pop()
                    if isinstance(n, list):
                        stack.extend(n)
                    elif isinstance(n, dict):
                        if n.get("tag") == "a":
                            import urllib.parse as up
                            href = n.get("href") or ""
                            if href.startswith("?query="):
                                link_targets.add(up.unquote(href[7:].split("&")[0]))
                        stack.extend(v for kk, v in n.items() if kk != "data")
def norm(row):
    return json.dumps(sanitize_strings(row[:6] + [row[7]]), ensure_ascii=False)


ok = diff = 0
for k in sample:
    expected = Counter(map(norm, shipped[k]))
    actual = Counter(map(norm, rebuilt[k]))
    matched = sum((expected & actual).values())
    ok += matched
    different = max(len(shipped[k]), len(rebuilt[k])) - matched
    if different:
        diff += different
        print(f"\n=== MISMATCH {k!r} ({different} row(s))")
        expected_example = next(iter(expected - actual), "")
        actual_example = next(iter(actual - expected), "")
        print("  shipped:", expected_example[:400])
        print("  rebuilt:", actual_example[:400])
print(f"\nreproducible rows: {ok}  mismatched: {diff}  empty source renders: {empty_renders}")

print("\n== independent structural scan ==")
contiguous = bool(seqs) and len(set(seqs)) == len(seqs) and min(seqs) == 0 and max(seqs) == len(seqs) - 1
bad_links = link_targets - all_exprs
print(f"  rows={len(seqs)}  seq unique={len(set(seqs))} range={min(seqs)}..{max(seqs)} "
      f"contiguous={contiguous}")
print(f"  SC key violations: {dict(viol) if viol else 'none'}")
print(f"  link targets: {len(link_targets)}  not-a-row: {len(bad_links)}")
print(f"  redirect targets: {len(redirect_targets)}  without definition rows: {bad_redirect}")

css = z.read("styles.css").decode("utf-8")
defined = set()
for m in re.findall(r'\[data-sc-class="([^"]+)"\]', css):
    defined.update(m.split())
for m in re.findall(r'\[data-sc-class~="([^"]+)"\]', css):
    defined.update(m.split())
used = set()
for bn in banks:
    for r in json.loads(z.read(bn)):
        blob = r[5]
        def walk(n):
            if isinstance(n, list):
                for x in n:
                    walk(x)
            elif isinstance(n, dict):
                c = (n.get("data") or {}).get("class")
                if c:
                    used.update(c.split())
                for kk, v in n.items():
                    if kk != "data":
                        walk(v)
        walk(blob)
print(f"  CSS classes used={len(used)} defined={len(defined)} missing={sorted(used-defined)}")
sys.exit(int(bool(diff or missed_aliases or empty_renders or not contiguous
                  or viol or bad_links or bad_redirect or used - defined)))
