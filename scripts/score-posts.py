#!/usr/bin/env python3
"""全量文章质量评分 —— 为 AdSense「低价值内容」整改生成 noindex 候选清单。

评分逻辑围绕 AdSense 判定「实质性独特价值」的可观测代理指标：
  1. 深度      : 去代码块后的正文字数、小标题数
  2. 一手性    : 代码块数量、正文外部引用（GitHub / arXiv / 官方文档）
  3. 具体性    : 数字/基准数据密度（无数值 = 泛泛而谈）
  4. 时效结构  : 发布时间（2026-10-21 降频前的批量稿风险更高）
  5. 主题重复  : 标题实体与已有文章的撞车次数

用法：
  python3 scripts/score-posts.py                  # 打印分布 + 候选清单
  python3 scripts/score-posts.py --csv out.csv    # 同时导出全量评分
  python3 scripts/score-posts.py --json out.json  # 导出机器可读结果
"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = ROOT / "src" / "content" / "posts"

# 降频分界：此日期之前的批量日更稿风险更高
CUTOVER = date(2026, 10, 21)

FENCE = re.compile(r"^```", re.M)
CODE_FENCE = re.compile(r"```[\s\S]*?```")
INLINE_CODE = re.compile(r"`[^`\n]*`")
MD_LINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
HEADING = re.compile(r"^#{2,4}\s+\S", re.M)
HTML_TAG = re.compile(r"<[^>]+>")
NUMBER = re.compile(r"\d+(?:\.\d+)?")

QUALITY_DOMAINS = (
    "github.com",
    "arxiv.org",
    "huggingface.co",
    "openreview.net",
    "docs.",
    "pytorch.org",
    "python.org",
    "npmjs.com",
    "pypi.org",
)

# 标题里出现的实体（模型/公司/框架），用于发现同主题重复
ENTITY = re.compile(
    r"(GPT-?\d[\w.]*|Claude[\w.\-]*|Gemini[\w.\-]*|Llama[\w.\-]*|DeepSeek[\w.\-]*|"
    r"Qwen[\w.\-]*|Mistral[\w.\-]*|Phi-?\d[\w.\-]*|Gemma[\w.\-]*|gpt-oss|"
    r"OpenAI|Anthropic|DeepMind|Meta|Nvidia|Apple|Google|Microsoft)",
    re.I,
)


def parse_frontmatter(text):
    """极简 YAML frontmatter 解析，只取本脚本需要的标量字段。"""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    head = text[3:end]
    body = text[end + 4 :]
    data = {}
    for line in head.splitlines():
        m = re.match(r"^([A-Za-z_][\w]*):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if val.startswith('"') and val.endswith('"') and len(val) >= 2:
            val = val[1:-1]
        elif val.startswith("'") and val.endswith("'") and len(val) >= 2:
            val = val[1:-1]
        data[key] = val
    return data, body


def analyze(path):
    raw = path.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(raw)

    fname = path.stem
    m = re.match(r"^(\d{4}-\d{2}-\d{2})-(.+)$", fname)
    pub = None
    # Astro legacy content collections 的 slug 是完整文件名（含日期前缀），
    # 站点 canonical 形如 /posts/2026-05-09-ai-weekly-001，清单必须用同一套标识。
    slug = fname
    stem = fname
    if m:
        try:
            pub = date.fromisoformat(m.group(1))
        except ValueError:
            pub = None
        stem = m.group(2)

    code_blocks = CODE_FENCE.findall(body)
    prose = CODE_FENCE.sub(" ", body)
    prose = INLINE_CODE.sub(" ", prose)

    links = MD_LINK.findall(prose)
    ext_quality = sum(
        1 for _, url in links if any(d in url for d in QUALITY_DOMAINS)
    )
    ext_any = sum(1 for _, url in links if url.startswith("http"))

    prose_plain = HTML_TAG.sub(" ", prose)
    prose_plain = re.sub(r"[#>*|\-`]+", " ", prose_plain)
    cjk = len(re.findall(r"[\u4e00-\u9fff]", prose_plain))
    latin_words = len(re.findall(r"[A-Za-z]{2,}", prose_plain))
    # 中英混合按「等效中文字」折算：一个英文词约等于 1.6 个汉字的信息量
    prose_chars = cjk + int(latin_words * 1.6)

    headings = len(HEADING.findall(body))
    numbers = NUMBER.findall(prose_plain)
    num_density = round(len(numbers) / max(cjk, 1) * 1000, 1)  # 每千字数值个数

    fm_raw = raw[3 : raw.find("\n---", 3)]
    faq_count = len(re.findall(r"^\s{0,6}-\s+q:", fm_raw, re.M))

    title = fm.get("title", "")
    entities = sorted({e.lower() for e in ENTITY.findall(title)})

    return {
        "file": path.name,
        "slug": slug,
        "stem": stem,
        "pub": pub.isoformat() if pub else "",
        "column": fm.get("column", "").strip('"'),
        "template": fm.get("template", "classic").strip('"'),
        "title": title,
        "prose_chars": prose_chars,
        "code_blocks": len(code_blocks),
        "headings": headings,
        "ext_links": ext_any,
        "ext_quality": ext_quality,
        "num_density": num_density,
        "numbers": len(numbers),
        "faq": faq_count,
        "entities": entities,
        "featured": fm.get("featured", "").strip('"').lower() == "true",
        "pre_cutover": bool(pub and pub < CUTOVER),
    }


def score(p, entity_freq, today=None):
    """0-100 分，越高越值得保留。"""
    s = 0.0

    # 深度：1500 字是项目规范下限，3000 字以上才算真有内容
    pc = p["prose_chars"]
    if pc >= 4000:
        s += 26
    elif pc >= 3000:
        s += 23
    elif pc >= 2000:
        s += 18
    elif pc >= 1500:
        s += 13
    elif pc >= 900:
        s += 6
    else:
        s += 1

    # 结构：小标题体现组织度
    h = p["headings"]
    s += 8 if h >= 10 else 6 if h >= 7 else 3 if h >= 4 else 1

    # 一手性：代码块（workshop/long-form 有实跑代码是强信号）
    cb = p["code_blocks"]
    s += 12 if cb >= 4 else 8 if cb >= 2 else 4 if cb == 1 else 0

    # 一手性：权威外部引用
    eq = p["ext_quality"]
    s += 12 if eq >= 4 else 8 if eq >= 2 else 4 if eq == 1 else 0

    # 具体性：数值密度
    nd = p["num_density"]
    s += 10 if nd >= 8 else 7 if nd >= 5 else 4 if nd >= 3 else 1 if nd >= 1 else 0

    # 完整性：FAQ 5 条是规范要求
    s += 5 if p["faq"] >= 5 else 1

    # 时间加权：近期产出代表站点当前状态，应优先保留
    if p["pub"]:
        age = ((today or date.today()) - date.fromisoformat(p["pub"])).days
        if age <= 90:
            s += 18
        elif age <= 180:
            s += 10
        elif age <= 365:
            s += 3

    # 主题重复：标题实体被大量共用，说明在同一个点上反复出货
    for e in p["entities"]:
        n = entity_freq.get(e, 0)
        if n >= 12:
            s -= 8
            break
        if n >= 8:
            s -= 5
            break
        if n >= 4:
            s -= 2
            break

    return max(0.0, min(100.0, round(s, 1)))


# 各栏目保留配额 —— 目标索引量 ~180 篇
QUOTA = {
    "paper": 55,
    "workshop": 45,
    "long-form": 40,
    "tools": 38,
    "weekly": 5,
}
# 同一标题实体最多保留的篇数，用于削掉同题重复
ENTITY_CAP = 7


def select(posts, entity_freq):
    """栏目配额 + 主题去重，选出核心保留集。

    三轮认领：
      0. 强制保留：featured / welcome / 首页锚点文章
      1. 实体代表：每个高频标题实体至少留 1 篇分数最高的
      2. 按分数填满各栏目剩余配额
    """
    for p in posts:
        p["keep"] = False

    taken = Counter()
    claimed = Counter()

    def try_take(p, force=False):
        col = p["column"]
        quota = QUOTA.get(col, 10)
        if not force and taken[col] >= quota:
            return False
        ents = p["entities"]
        if ents and any(claimed[e] >= ENTITY_CAP for e in ents):
            return False
        if p["keep"]:
            return False
        p["keep"] = True
        taken[col] += 1
        for e in ents:
            claimed[e] += 1
        return True

    ordered = sorted(posts, key=lambda x: (-x["score"], x["pub"]))

    # 0. 强制保留：featured / welcome / 降频后（站点当前状态）的全部文章
    for p in ordered:
        if p.get("featured") or p["stem"] == "welcome" or p["pub"] >= CUTOVER.isoformat():
            try_take(p, force=True)

    # 1. 实体代表：高频实体至少 1 篇
    for e, n in entity_freq.most_common():
        if n < 3:
            continue
        if claimed[e] > 0:
            continue
        reps = [p for p in ordered if e in p["entities"] and not p["keep"]]
        for p in reps:
            if try_take(p):
                break

    # 2. 按分数填满剩余配额
    for p in ordered:
        try_take(p)

    keep = [p for p in posts if p["keep"]]
    drop = [p for p in posts if not p["keep"]]
    return keep, drop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    ap.add_argument("--json")
    ap.add_argument("--out", help="写出 noindex 清单 JSON（供站点使用）")
    ap.add_argument("--scale", type=float, default=1.0,
                    help="配额缩放系数，1.0=保留约 180 篇；0.7 更激进；1.5 更保守")
    args = ap.parse_args()

    if args.scale != 1.0:
        for k in QUOTA:
            QUOTA[k] = max(3, int(round(QUOTA[k] * args.scale)))

    files = sorted(POSTS_DIR.glob("*.mdx"))
    if not files:
        sys.exit("no posts found")

    posts = [analyze(f) for f in files]

    entity_freq = Counter()
    for p in posts:
        for e in set(p["entities"]):
            entity_freq[e] += 1

    for p in posts:
        p["score"] = score(p, entity_freq)

    keep, drop = select(posts, entity_freq)
    total = len(posts)
    print(f"总计 {total} 篇  ->  保留 {len(keep)} 篇 / noindex {len(drop)} 篇 "
          f"({len(keep)/total*100:.0f}% / {len(drop)/total*100:.0f}%)")
    print("=" * 66)

    print("\n各栏目保留情况")
    for col in sorted({p["column"] for p in posts}):
        k = sum(1 for p in keep if p["column"] == col)
        d = sum(1 for p in drop if p["column"] == col)
        print(f"  {col:10s} 保留 {k:3d}   移出 {d:3d}   配额 {QUOTA.get(col,10)}")

    print("\n保留集中最近 5 篇（确认新稿没被误伤）")
    for p in sorted(keep, key=lambda x: x["pub"])[-5:]:
        print(f"  {p['score']:5.1f} {p['pub']} {p['column']:9s} {p['title'][:44]}")

    print("\n被移出中分数最高的 5 篇（确认没误删好东西）")
    for p in sorted(drop, key=lambda x: -x["score"])[:5]:
        print(f"  {p['score']:5.1f} {p['pub']} {p['column']:9s} {p['title'][:44]}")

    print("\n保留集按月分布")
    mon = Counter(p["pub"][:7] for p in keep)
    for m in sorted(mon):
        print(f"  {m}  {mon[m]:3d}")

    print("\n标题实体撞车 Top8（已按上限削峰）")
    for e, n in entity_freq.most_common(8):
        kept = sum(1 for p in keep if e in p["entities"])
        print(f"  {e:14s} 全站 {n:2d} 篇  ->  保留 {kept} 篇")

    print("\n移出清单按分数升序前 20（最该先砍的）")
    print(f"  {'score':>5}  {'date':10s}  {'col':9s} {'字数':>5} {'码':>2} {'链':>2} {'数值':>4}  slug")
    for p in sorted(drop, key=lambda x: x["score"])[:20]:
        print(
            f"  {p['score']:5.1f}  {p['pub']:10s}  {p['column']:9s} "
            f"{p['prose_chars']:5d} {p['code_blocks']:2d} {p['ext_quality']:2d} {p['num_density']:4.1f}  {p['stem'][:50]}"
        )

    if args.csv:
        import csv
        cols = ["score", "keep", "pub", "column", "template", "prose_chars",
                "code_blocks", "headings", "ext_links", "ext_quality", "num_density",
                "numbers", "faq", "entities", "slug", "title"]
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for p in sorted(posts, key=lambda x: (not x["keep"], -x["score"])):
                row = dict(p)
                row["entities"] = "|".join(p["entities"])
                w.writerow(row)
        print(f"\nCSV -> {args.csv}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(sorted(posts, key=lambda x: -x["score"]), fh, ensure_ascii=False, indent=1)
        print(f"JSON -> {args.json}")

    if args.out:
        payload = {
            "generated": date.today().isoformat(),
            "policy": "AdSense 低价值内容整改：保留核心精选集，其余页面 noindex 并移出 sitemap",
            "counts": {"total": total, "keep": len(keep), "noindex": len(drop)},
            "quota": QUOTA,
            "entity_cap": ENTITY_CAP,
            "noindex": sorted(p["slug"] for p in drop),
        }
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
        print(f"noindex 清单 -> {args.out}  ({len(drop)} 条)")


if __name__ == "__main__":
    main()
