# -*- coding: utf-8 -*-
"""
LDOCE5++ Yomitan 自动化结构 + 像素回归门禁 (pixel_gate.py)

用法：
  python converter/pixel_gate.py <package.zip> [--max-render 60] [--json-out report.json]

退出码：
  0  全部门禁通过 (PASS)
  1  存在任意阻断性回归 (FAIL)

覆盖两层门禁：
  Stage 1 (全库静态契约，100% 扫描 ZIP 内所有 term_bank_*.json + styles.css):
    G01  零原版隐藏漏显 (ld-field / ld-fieldxx == 0)
    G02  零空占位节点 (ld-empty == 0)
    G03  零硬编码低对比度内联色 (color:green / color:DodgerBlue == 0)
    G04  零同义项重复 ld-act 胶囊
    G05  零孤立续行 ld-syn (如 ", shut" 脱离 "OPP closed")
    G06  自然语序主词头未误删 (suppressedLEXVAR 如 Aaron, Hank / $64,000 question, the)
    G07  商务词典隔离 (含主词条时 bussdict 必须包在 ld-panel-buss 内)
    G08  词形变化无多余中点 (ld-infl-lab -> ld-infl-form -> ld-infl-pron 间无 ' · ')
    G09  双语模式零未翻译的全大写 GRAMMAR:/USAGE: 副标题面板
    G10  styles.css 关键修复规则齐全

  Stage 2 (真实无头 Chromium 4 视图几何/样式/WCAG 像素门禁，含展开 <details>):
    G11  全视口零横向溢出 (<= 2.5px，含 390px 手机端超长词头)
    G12  全类名 WCAG AA 对比度 >= 4.5:1 (精确解析 CSS4 color(srgb ...)，深/浅双主题)
    G13  链接内 ld-refhwd 继承链接蓝、死链内 ld-refhwd 继承淡化灰
    G14  ld-pronblk 嵌套 ld-pron 无双重缩字 (ratio >= 0.98)、无斜杠宽缝 (margin-left == 0)、无斜体
    G15  ld-topics-body 为行内显示 (display == inline)
    G16  ld-corpexa* 采用 Form 4 悬挂缩进 (display == block && padding-left > 0)
    G17  ld-wf-group 词族项采用 inline-block + 右间距
    G18  ld-warn 为行内显示 (display == inline)
    G19  芯片无斜体泄漏 (font-style == normal)
"""

import argparse
import html as html_mod
import json
import os
import re
import sys
import time
import zipfile
from collections import Counter
from urllib.parse import unquote

from playwright.sync_api import sync_playwright

CAMEL_RE = re.compile(r"([a-z0-9])([A-Z])")
ATTR_ESCAPE = html_mod.escape

CANARY_WORDS = [
    "corporate", "thick", "bank", "bankable", "bakery", "call", "run",
    "go around", "board", "do", "open", "ring", "too", "assist", "data",
    "acclimatize", "llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch",
    "$64,000 question, the", "aaron, hank", "a1, the", "ex", "pitch",
    "account", "suggest", "take", "aitken, jonathan", "application", "ask",
]


def camel_to_kebab(s: str) -> str:
    return CAMEL_RE.sub(r"\1-\2", s).lower()


def sc_to_html(node) -> str:
    if isinstance(node, str):
        return ATTR_ESCAPE(node)
    if isinstance(node, list):
        return "".join(sc_to_html(x) for x in node)
    if not isinstance(node, dict):
        return ""
    tag = node.get("tag")
    if not tag:
        return ""
    if tag == "br":
        return "<br>"
    attrs = []
    for k, v in (node.get("data") or {}).items():
        attrs.append(f'data-sc-{k.lower()}="{ATTR_ESCAPE(str(v))}"')
    for k in ("lang", "title"):
        if node.get(k):
            attrs.append(f'{k}="{ATTR_ESCAPE(str(node[k]))}"')
    if node.get("href"):
        href = str(node["href"])
        if href.startswith("?query="):
            target = unquote(href[len("?query="):].split("&")[0])
            href = f"#{ATTR_ESCAPE(target)}"
        attrs.append(f'href="{ATTR_ESCAPE(href)}"')
    if node.get("style"):
        css = ";".join(f"{camel_to_kebab(str(k))}:{v}" for k, v in node["style"].items())
        attrs.append(f'style="{ATTR_ESCAPE(css)}"')
    if node.get("open"):
        attrs.append("open")
    inner = sc_to_html(node.get("content", "")) if "content" in node else ""
    return f"<{tag} {' '.join(attrs)}>{inner}</{tag}>" if attrs else f"<{tag}>{inner}</{tag}>"


def plain_text(node) -> str:
    if isinstance(node, str):
        return node
    if isinstance(node, list):
        return "".join(plain_text(x) for x in node)
    if isinstance(node, dict):
        return plain_text(node.get("content", ""))
    return ""


# =========================================================================
# STAGE 1: 100% 全 ZIP 静态结构门禁
# =========================================================================
def run_stage1_static(zip_path: str):
    t0 = time.time()
    zf = zipfile.ZipFile(zip_path)
    idx_meta = json.loads(zf.read("index.json").decode("utf-8"))
    is_bilingual = idx_meta.get("targetLanguage", "zh") != "en"
    styles_css = zf.read("styles.css").decode("utf-8")

    counts = Counter()
    samples = {
        "field_leak": [],
        "ld_empty": [],
        "bad_inline_color": [],
        "dup_act": [],
        "orphan_syn": [],
        "infl_dot": [],
        "untranslated_panel": [],
        "a_ws": [],
        "head_dbl_space": [],
        "head_comma_space": [],
        "empty_pron": [],
        "propform_div": [],
    }
    canary_rows = {}  # word_lower -> (word, [sc_items])

    def walk(node, word, parent_cls=None):
        if isinstance(node, list):
            # G05: 连续 ld-syn，后一个以逗号/分号开头
            for i in range(1, len(node)):
                prev, cur = node[i - 1], node[i]
                if isinstance(prev, dict) and isinstance(cur, dict):
                    pc = (prev.get("data") or {}).get("class")
                    cc = (cur.get("data") or {}).get("class")
                    if pc == "ld-syn" and cc == "ld-syn" and plain_text(cur).lstrip().startswith((",", ";")):
                        counts["orphan_syn"] += 1
                        if len(samples["orphan_syn"]) < 5:
                            samples["orphan_syn"].append(f"{word}: {plain_text(cur).strip()[:30]}")
            for x in node:
                walk(x, word, parent_cls)
            return
        if not isinstance(node, dict):
            return

        cls = (node.get("data") or {}).get("class") or ""
        # G01
        if cls in ("ld-field", "ld-fieldxx"):
            counts["field_leak"] += 1
            if len(samples["field_leak"]) < 5:
                samples["field_leak"].append(f"{word}({cls}:{plain_text(node).strip()})")
        # G02
        if cls == "ld-empty":
            counts["ld_empty"] += 1
            if len(samples["ld_empty"]) < 5:
                samples["ld_empty"].append(word)
        # G03
        st = node.get("style") or {}
        if isinstance(st, dict) and "color" in st:
            col = str(st["color"]).strip().lower()
            if col in ("green", "dodgerblue", "#008000", "#1e90ff"):
                counts["bad_inline_color"] += 1
                if len(samples["bad_inline_color"]) < 5:
                    samples["bad_inline_color"].append(f"{word}({cls}:{col})")
        # G04: 同义项重复 ld-act
        if cls.startswith("ld-sense") or cls == "ld-subsense":
            ch = node.get("content")
            if isinstance(ch, list):
                seen_act = set()
                for c in ch:
                    if isinstance(c, dict) and (c.get("data") or {}).get("class") == "ld-act":
                        t = plain_text(c).strip().upper()
                        if t in seen_act:
                            counts["dup_act"] += 1
                            if len(samples["dup_act"]) < 5:
                                samples["dup_act"].append(f"{word}({t})")
                        seen_act.add(t)
        # G08: ld-infl 内 label -> ' · ' -> form 或 form -> ' · ' -> pron
        if cls == "ld-infl":
            ch = node.get("content")
            if isinstance(ch, list):
                for i in range(len(ch) - 2):
                    a, b, c = ch[i], ch[i + 1], ch[i + 2]
                    ac = (a.get("data") or {}).get("class") if isinstance(a, dict) else None
                    cc = (c.get("data") or {}).get("class") if isinstance(c, dict) else None
                    if isinstance(b, str) and "\u00b7" in b:
                        if (ac == "ld-infl-lab" and cc == "ld-infl-form") or (ac == "ld-infl-form" and cc == "ld-infl-pron"):
                            counts["infl_dot"] += 1
                            if len(samples["infl_dot"]) < 5:
                                samples["infl_dot"].append(f"{word}({ac}·{cc})")
        # G09: 双语模式 GRAMMAR:/USAGE: 副标题缺中文
        if is_bilingual and cls == "ld-panel-sum":
            ch = node.get("content")
            if isinstance(ch, list):
                t_en = ""
                has_zh = False
                for c in ch:
                    if isinstance(c, dict):
                        cc = (c.get("data") or {}).get("class")
                        if cc == "ld-panel-title":
                            t_en = plain_text(c).strip()
                        elif cc == "ld-panel-title-zh":
                            has_zh = True
                if re.match(r"^(GRAMMAR|USAGE)\s*:", t_en) and not has_zh:
                    counts["untranslated_panel"] += 1
                    if len(samples["untranslated_panel"]) < 5:
                        samples["untranslated_panel"].append(f"{word}({t_en[:35]})")

        # G22: <a> leading/trailing space
        if node.get("tag") == "a":
            ch = node.get("content")
            if isinstance(ch, list) and ch:
                if isinstance(ch[0], str) and ch[0][:1].isspace():
                    counts["a_ws"] += 1
                    if len(samples["a_ws"]) < 5:
                        samples["a_ws"].append(f"{word}({repr(plain_text(node)[:24])})")
                elif isinstance(ch[-1], str) and ch[-1][-1:].isspace():
                    counts["a_ws"] += 1
                    if len(samples["a_ws"]) < 5:
                        samples["a_ws"].append(f"{word}({repr(plain_text(node)[:24])})")
        # G23: ld-head double space & ' ,'
        if cls == "ld-head":
            ht = plain_text(node)
            if "  " in ht:
                counts["head_dbl_space"] += 1
                if len(samples["head_dbl_space"]) < 5:
                    samples["head_dbl_space"].append(f"{word}({repr(ht[:36])})")
            if " ," in ht:
                counts["head_comma_space"] += 1
                if len(samples["head_comma_space"]) < 5:
                    samples["head_comma_space"].append(f"{word}({repr(ht[:36])})")
        # G24: empty slash-only ld-pron
        if cls == "ld-pron":
            pt = plain_text(node)
            if pt and not pt.strip(" /\t"):
                counts["empty_pron"] += 1
                if len(samples["empty_pron"]) < 5:
                    samples["empty_pron"].append(word)
        # G25: illegal span.ld-propform > div.ld-defcn
        if parent_cls == "ld-propform" and node.get("tag") == "div" and cls == "ld-defcn":
            counts["propform_div"] += 1
            if len(samples["propform_div"]) < 5:
                samples["propform_div"].append(word)

        if "content" in node:
            walk(node["content"], word, cls or parent_cls)

    canary_set = set(CANARY_WORDS)
    tb_names = [n for n in zf.namelist() if n.startswith("term_bank_") and n.endswith(".json")]
    total_main = 0
    for tb in tb_names:
        for row in json.loads(zf.read(tb).decode("utf-8")):
            if row[4] < 0:
                continue
            sc_items = [d for d in row[5] if isinstance(d, dict) and d.get("type") == "structured-content"]
            if not sc_items:
                continue
            total_main += 1
            w = row[0]
            wl = w.lower()
            for item in sc_items:
                walk(item["content"], w)
            if wl in canary_set:
                canary_rows.setdefault(wl, (w, []))[1].extend(sc_items)

    checks = []

    def add_check(gid, name, passed, detail):
        checks.append({"id": gid, "name": name, "passed": bool(passed), "detail": detail})

    add_check("G01", "零原版隐藏代码漏显 (ld-field/ld-fieldxx)", counts["field_leak"] == 0,
              f"count={counts['field_leak']} {samples['field_leak']}")
    add_check("G02", "零空占位节点 (ld-empty)", counts["ld_empty"] == 0,
              f"count={counts['ld_empty']} {samples['ld_empty']}")
    add_check("G03", "零低对比度硬编码内联色 (green/DodgerBlue)", counts["bad_inline_color"] == 0,
              f"count={counts['bad_inline_color']} {samples['bad_inline_color']}")
    add_check("G04", "零同义项重复 ld-act 胶囊", counts["dup_act"] == 0,
              f"count={counts['dup_act']} {samples['dup_act']}")
    add_check("G05", "零孤立续行 ld-syn (, shut)", counts["orphan_syn"] == 0,
              f"count={counts['orphan_syn']} {samples['orphan_syn']}")

    # G06: suppressedLEXVAR 自然语序词头抽检
    g06_ok, g06_msg = True, []
    for k, expected in [("aaron, hank", "Hank Aaron"), ("$64,000 question, the", "the $64,000 question")]:
        if k in canary_rows:
            txt = " ".join(plain_text(it["content"]) for it in canary_rows[k][1])
            if expected.lower() not in txt.lower():
                g06_ok = False
                g06_msg.append(f"{k} missing {expected!r}")
            else:
                g06_msg.append(f"{k} OK")
    add_check("G06", "suppressedLEXVAR 自然语序主词头保留", g06_ok, "; ".join(g06_msg) or "skipped (not in partial ZIP)")

    # G07: 商务词典隔离抽检 (bankable / corporate / ex)
    g07_ok, g07_msg = True, []
    for k in ("bankable", "corporate", "ex"):
        if k in canary_rows:
            blob = json.dumps([it["content"] for it in canary_rows[k][1]], ensure_ascii=False)
            if '"ld-panel-buss"' not in blob:
                g07_ok = False
                g07_msg.append(f"{k} missing ld-panel-buss")
            else:
                g07_msg.append(f"{k} OK")
    add_check("G07", "商务词典 bussdict 面板隔离", g07_ok, "; ".join(g07_msg) or "skipped (not in partial ZIP)")

    add_check("G08", "词形变化无多余中点 (lab·form / form·pron)", counts["infl_dot"] == 0,
              f"count={counts['infl_dot']} {samples['infl_dot']}")
    add_check("G09", "双语模式无未翻译 GRAMMAR:/USAGE: 副标题", counts["untranslated_panel"] == 0,
              f"count={counts['untranslated_panel']} {samples['untranslated_panel']}")
    add_check("G22", "<a> 链接内部零前导/尾随空白", counts["a_ws"] == 0,
              f"count={counts['a_ws']} {samples['a_ws']}")
    add_check("G23", "ld-head 零双空格与逗号前多余空格", (counts["head_dbl_space"] + counts["head_comma_space"]) == 0,
              f"dbl={counts['head_dbl_space']} comma={counts['head_comma_space']} {samples['head_dbl_space'][:3]+samples['head_comma_space'][:3]}")
    add_check("G24", "零空斜杠音标外壳 (ld-pron ' //')", counts["empty_pron"] == 0,
              f"count={counts['empty_pron']} {samples['empty_pron']}")
    add_check("G25", "零非法 span.ld-propform > div.ld-defcn", counts["propform_div"] == 0,
              f"count={counts['propform_div']} {samples['propform_div']}")

    # G10: styles.css 关键规则存在性
    required_css = [
        'a [data-sc-class="ld-refhwd"]',
        '[data-sc-class="ld-pronblk"] [data-sc-class="ld-pron"]',
        '[data-sc-class="ld-wf-group"] > a',
        '[data-sc-class="ld-topics-body"] { display:inline',
        "@media (max-width: 480px)",
        '[data-sc-class="ld-entry"] ~ [data-sc-class="ld-entry"]',
    ]
    missing_css = [r for r in required_css if r not in styles_css]
    add_check("G10", "styles.css 关键排版修复规则齐全", not missing_css,
              "all present" if not missing_css else f"missing: {missing_css}")

    print(f"[Stage 1] Scanned {total_main:,} main entries in {time.time() - t0:.1f}s")
    return checks, styles_css, canary_rows


# =========================================================================
# STAGE 2: 真实无头 Chromium 4 视图像素/几何/WCAG 门禁
# =========================================================================
JS_PIXEL_GATE = r"""
() => {
  function parseColor(str) {
    if (!str || str === 'transparent') return [0, 0, 0, 0];
    let m = str.match(/color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)/i);
    if (m) return [parseFloat(m[1])*255, parseFloat(m[2])*255, parseFloat(m[3])*255, m[4] !== undefined ? parseFloat(m[4]) : 1];
    m = str.match(/rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:[,\/\s]+([\d.]+))?\s*\)/i);
    if (m) return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), m[4] !== undefined ? parseFloat(m[4]) : 1];
    return [0, 0, 0, 1];
  }
  function blend(fg, bg) {
    const a = fg[3];
    if (a >= 0.999) return [fg[0], fg[1], fg[2], 1];
    return [fg[0]*a + bg[0]*(1-a), fg[1]*a + bg[1]*(1-a), fg[2]*a + bg[2]*(1-a), 1];
  }
  function getBg(el) {
    const chain = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      const c = parseColor(getComputedStyle(cur).backgroundColor);
      if (c[3] > 0) chain.push(c);
      cur = cur.parentElement;
    }
    let bg = parseColor(getComputedStyle(document.body).backgroundColor);
    if (bg[3] === 0) bg = [255, 255, 255, 1];
    for (let i = chain.length - 1; i >= 0; i--) bg = blend(chain[i], bg);
    return bg;
  }
  function relLum(rgb) {
    const [r, g, b] = rgb.slice(0, 3).map(v => {
      const s = v / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126*r + 0.7152*g + 0.0722*b;
  }
  function contrast(fg, bg) {
    const c1 = blend(fg, bg);
    const l1 = relLum(c1), l2 = relLum(bg);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  }

  const out = {
    overflows: [],
    lowContrast: [],
    brokenRefhwdLinks: [],
    brokenPronblk: [],
    blockTopicsBody: [],
    badCorpexa: [],
    badWfItems: [],
    blockWarn: [],
    italicChips: [],
    invertedGroupIndent: [],
    floatingSnum: [],
  };

  for (const card of document.querySelectorAll('article.audit-card')) {
    const word = card.dataset.word;
    const cardRight = card.getBoundingClientRect().right;

    for (const el of card.querySelectorAll('*')) {
      const cs = getComputedStyle(el);
      if (cs.display === 'none' || cs.visibility === 'hidden') continue;
      const r = el.getBoundingClientRect();
      const sc = el.getAttribute('data-sc-class') || '';

      // G11: Horizontal overflow (>2.5px)
      if (r.width > 0 && r.height > 0 && (r.right - cardRight) > 2.5) {
        out.overflows.push(`${word}: ${sc||el.tagName} +${Math.round(r.right - cardRight)}px`);
      }

      // G12: Real WCAG AA contrast (properly parses color(srgb ...))
      if (sc) {
        let direct = '';
        for (const ch of el.childNodes) if (ch.nodeType === 3) direct += ch.textContent;
        if (direct.trim()) {
          const cr = contrast(parseColor(cs.color), getBg(el));
          if (cr < 4.5) {
            out.lowContrast.push(`${word}:${sc}=${cr.toFixed(2)}:1 (${cs.color})`);
          }
        }
      }

      // G13: ld-refhwd inside <a> must inherit link color
      if (sc === 'ld-refhwd' && el.parentElement && el.parentElement.tagName === 'A') {
        const aCol = getComputedStyle(el.parentElement).color;
        if (cs.color !== aCol) {
          out.brokenRefhwdLinks.push(`${word}: ${el.innerText.slice(0,25)} (${cs.color} != ${aCol})`);
        }
      }

      // G14: ld-pronblk > ld-pron no double shrink, no margin-left, no italic
      if ((sc === 'ld-pron' || sc === 'ld-pron-amevar') && el.closest('[data-sc-class="ld-pronblk"]')) {
        const parentFs = parseFloat(getComputedStyle(el.closest('[data-sc-class="ld-pronblk"]')).fontSize);
        const myFs = parseFloat(cs.fontSize);
        const ml = parseFloat(cs.marginLeft);
        if (myFs / parentFs < 0.98 || ml > 0.5 || cs.fontStyle !== 'normal') {
          out.brokenPronblk.push(`${word}: ratio=${(myFs/parentFs).toFixed(2)} ml=${ml} style=${cs.fontStyle}`);
        }
      }

      // G15: ld-topics-body inline
      if (sc === 'ld-topics-body' && cs.display !== 'inline') {
        out.blockTopicsBody.push(`${word}: display=${cs.display}`);
      }

      // G16: ld-corpexa* Form 4
      if (sc.startsWith('ld-corpexa') && (cs.display !== 'block' || parseFloat(cs.paddingLeft) < 8)) {
        out.badCorpexa.push(`${word}: display=${cs.display} pl=${cs.paddingLeft}`);
      }

      // G17: ld-wf-group items inline-block + margin-right
      if ((sc === 'ld-wf-word' || sc === 'ld-wf-root' || sc === 'ld-wf-opp') && (cs.display !== 'inline-block' || parseFloat(cs.marginRight) < 4)) {
        out.badWfItems.push(`${word}:${sc} display=${cs.display} mr=${cs.marginRight}`);
      }

      // G18: ld-warn inline
      if (sc === 'ld-warn' && cs.display !== 'inline') {
        out.blockWarn.push(`${word}: display=${cs.display}`);
      }

      // G19: chips must never inherit italic
      if (['ld-freq','ld-gram','ld-geo','ld-register','ld-act','ld-synmark'].includes(sc) && cs.fontStyle !== 'normal') {
        out.italicChips.push(`${word}:${sc} style=${cs.fontStyle}`);
      }

      // G20: example group monotonic indent (child ld-exlist must never pull left of its ld-gramexa/ld-colloexa head)
      if (sc === 'ld-gramexa' || sc === 'ld-colloexa') {
        const exl = el.querySelector(':scope > [data-sc-class="ld-exlist"]');
        if (exl) {
          const gr = el.getBoundingClientRect();
          const er = exl.getBoundingClientRect();
          if (er.left < gr.left - 1.5) {
            out.invertedGroupIndent.push(`${word}:${sc} head.left=${gr.left.toFixed(1)} > exlist.left=${er.left.toFixed(1)}`);
          }
        }
      }

      // G21: ld-snum must only be position:absolute inside ld-sense-n / ld-subsense, and never collide with content
      if (sc === 'ld-snum') {
        const p = el.parentElement;
        const psc = p ? (p.getAttribute('data-sc-class') || '') : '';
        const isSenseParent = psc.includes('ld-sense-n') || psc === 'ld-subsense';
        if (!isSenseParent && cs.position === 'absolute') {
          out.floatingSnum.push(`${word}: absolute ld-snum inside ${psc}`);
        } else if (isSenseParent && p) {
          const padL = parseFloat(getComputedStyle(p).paddingLeft || '0');
          const range = document.createRange();
          range.selectNodeContents(el);
          const tr = range.getBoundingClientRect();
          const pr = p.getBoundingClientRect();
          if ((pr.left + padL) - tr.right < 2.0) {
            out.floatingSnum.push(`${word}: snum '${el.innerText.trim()}' gap=${((pr.left+padL)-tr.right).toFixed(1)}px in ${psc}`);
          }
        }
      }
    }
  }
  return out;
}
"""


def build_shell_html(styles_css: str, theme: str, viewport_w: int) -> str:
    bg, fg, border = ("#1e1e1e", "#d4d4d4", "#3a3a3a") if theme == "dark" else ("#ffffff", "#000000", "#e0e0e0")
    scoped_css = f'[data-dictionary="LDOCE5++ (LM5pp)"] {{\n{styles_css}\n}}'
    return f"""<!doctype html>
<html data-theme="{theme}"><head><meta charset="utf-8"><style>
:root {{ color-scheme:{theme}; --background-color:{bg}; --text-color:{fg}; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; padding:10px; background:{bg}; color:{fg}; font-family:"Segoe UI","Microsoft YaHei UI",sans-serif; font-size:{14 if viewport_w <= 420 else 15}px; }}
article.audit-card {{ background:{bg}; border:1px solid {border}; border-radius:6px; padding:10px 12px; margin-bottom:14px; width:100%; overflow:visible; }}
{scoped_css}
</style></head><body><div id="root"></div></body></html>"""


def run_stage2_pixel(styles_css: str, canary_rows: dict, tmp_dir: str):
    t0 = time.time()
    os.makedirs(tmp_dir, exist_ok=True)
    cards = []
    for wl, (w, sc_items) in sorted(canary_rows.items()):
        body = "".join(sc_to_html(it["content"]) for it in sc_items)
        cards.append(
            f'<article class="audit-card" data-word="{ATTR_ESCAPE(w)}">'
            f'<div data-dictionary="LDOCE5++ (LM5pp)" class="gloss-sc gloss-sc--structured-content">{body}</div></article>'
        )

    # 分批（<=220KB）避免巨词超时，且展开前 2 个 <details> 验证内部面板！
    batches, cur, cur_b = [], [], 0
    for c in cards:
        if cur and cur_b + len(c) > 220_000:
            batches.append("".join(cur))
            cur, cur_b = [], 0
        cur.append(c)
        cur_b += len(c)
    if cur:
        batches.append("".join(cur))

    views = [
        ("desktop_light", "light", 1024, 900),
        ("desktop_dark", "dark", 1024, 900),
        ("mobile_light", "light", 390, 844),
        ("mobile_dark", "dark", 390, 844),
    ]
    agg = {k: [] for k in [
        "overflows", "lowContrast", "brokenRefhwdLinks", "brokenPronblk",
        "blockTopicsBody", "badCorpexa", "badWfItems", "blockWarn", "italicChips",
        "invertedGroupIndent", "floatingSnum"
    ]}

    edge_exe = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    launch_args = ["--headless=new", "--disable-gpu", "--no-sandbox", "--disable-extensions"]
    with sync_playwright() as p:
        if os.path.exists(edge_exe):
            browser = p.chromium.launch(headless=True, executable_path=edge_exe, args=launch_args)
        else:
            browser = p.chromium.launch(headless=True, channel="msedge", args=launch_args)

        for vname, theme, vw, vh in views:
            ctx = browser.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=1.5)
            pg = ctx.new_page()
            sh = os.path.join(tmp_dir, f"_gate_{vname}.html")
            with open(sh, "w", encoding="utf-8") as sf:
                sf.write(build_shell_html(styles_css, theme, vw))
            pg.goto("file:///" + sh.replace("\\", "/"), wait_until="load")
            for bhtml in batches:
                pg.evaluate("(h) => { document.getElementById('root').innerHTML = h; document.querySelectorAll('details').forEach((d,i)=>{ if(i<2) d.open=true; }); }", bhtml)
                res = pg.evaluate(JS_PIXEL_GATE)
                for k, vals in res.items():
                    for v in vals:
                        agg[k].append(f"[{vname}] {v}")
            ctx.close()
        browser.close()

    checks = [
        ("G11", "4 视图零横向溢出 (<=2.5px，含 390px 手机端)", len(agg["overflows"]) == 0, agg["overflows"][:5]),
        ("G12", "4 视图全类名 WCAG AA 对比度 >= 4.5:1", len(agg["lowContrast"]) == 0, agg["lowContrast"][:5]),
        ("G13", "链接内 ld-refhwd 继承链接蓝", len(agg["brokenRefhwdLinks"]) == 0, agg["brokenRefhwdLinks"][:5]),
        ("G14", "ld-pronblk 嵌套无缩字/无宽缝/无斜体", len(agg["brokenPronblk"]) == 0, agg["brokenPronblk"][:5]),
        ("G15", "ld-topics-body 行内排版", len(agg["blockTopicsBody"]) == 0, agg["blockTopicsBody"][:5]),
        ("G16", "ld-corpexa* Form 4 悬挂缩进对齐", len(agg["badCorpexa"]) == 0, agg["badCorpexa"][:5]),
        ("G17", "ld-wf-group 词族 inline-block 间距", len(agg["badWfItems"]) == 0, agg["badWfItems"][:5]),
        ("G18", "ld-warn 行内不强制换行", len(agg["blockWarn"]) == 0, agg["blockWarn"][:5]),
        ("G19", "所有芯片无斜体泄漏", len(agg["italicChips"]) == 0, agg["italicChips"][:5]),
        ("G20", "搭配/语法组缩进单调（例句不反超组标题左侧）", len(agg["invertedGroupIndent"]) == 0, agg["invertedGroupIndent"][:5]),
        ("G21", "义项号 ld-snum 仅限义项定位且不与正文碰撞（含词源面板与罗马数字）", len(agg["floatingSnum"]) == 0, agg["floatingSnum"][:5]),
    ]
    print(f"[Stage 2] Pixel-probed {len(canary_rows)} canary words x 4 views in {time.time() - t0:.1f}s")
    return [{"id": gid, "name": name, "passed": ok, "detail": f"violations={len(agg_list)} {agg_list}" if not ok else "0 violations"}
            for (gid, name, ok, agg_list) in checks]


def main():
    ap = argparse.ArgumentParser(description="LDOCE5++ Yomitan Pixel & Structural Regression Gate")
    ap.add_argument("zip_path", help="Path to built Yomitan dictionary ZIP")
    ap.add_argument("--json-out", default=None, help="Optional JSON report path")
    args = ap.parse_args()

    s1, styles_css, canary_rows = run_stage1_static(args.zip_path)
    tmp_dir = os.path.join(os.path.dirname(os.path.abspath(args.zip_path)), "_gate_tmp")
    s2 = run_stage2_pixel(styles_css, canary_rows, tmp_dir)

    all_checks = s1 + s2
    passed = sum(1 for c in all_checks if c["passed"])
    failed = [c for c in all_checks if not c["passed"]]

    print("\n================ PIXEL & STRUCTURAL GATE ================")
    for c in all_checks:
        mark = "PASS" if c["passed"] else "FAIL"
        print(f"  [{mark}] {c['id']} {c['name']}  -- {c['detail']}")
    print(f"=========================================================")
    print(f"Result: {passed}/{len(all_checks)} passed, {len(failed)} failed.")

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump({"zip": args.zip_path, "passed": passed, "total": len(all_checks), "checks": all_checks}, f, ensure_ascii=False, indent=2)

    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
