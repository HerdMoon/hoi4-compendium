import html
import json
import pathlib
import re

PROJ = pathlib.Path(r"C:\Users\seepath\.gemini\antigravity\scratch\hoi4-compendium")
CONTENT = PROJ / "content"
DATA = PROJ / "data"
DOCS = PROJ / "docs"
ASSETS = DOCS / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
ASSET_VER = "20261231a"

NAV_HUBS = [
    ("index.html", "总览与导览 · Overview", "var(--olive)", "home"),
    ("doctrines.html", "★ 新版学说与 90 子学说浏览器", "var(--p-doctrine)", "doctrines"),
    ("lab.html", "★ 四合一实战公式计算器", "var(--p-supply)", "lab"),
    ("achievements.html", "★ 全成就 35 档交互路线图", "var(--p-ach)", "achievements"),
]

NAV_CHAPTERS = [
    ("ch01-meta.html", "01 · 三军编制、装甲与空战交换比", "var(--p-land)", "ch01"),
    ("ch02-land-combat.html", "02 · 陆战破防、防空炮与泡泡算法", "var(--p-warn)", "ch02"),
    ("ch03-supply.html", "03 · 地块补给、指挥部与突破点", "var(--p-supply)", "ch03"),
    ("ch04-air-peace.html", "04 · 空战效率与和平谈判点数", "var(--p-air)", "ch04"),
    ("runs-01-10.html", "05 · 前十档深度攻略与防废档", "var(--p-ach)", "runs"),
]


# ============================================================
# Clean LaTeX-to-HTML + Markdown-to-HTML Renderer
# ============================================================
def latex_to_html(expr: str) -> str:
    s = expr.strip()
    # 1. Strip \text / \mathrm / \mathbf first so nested \frac{\text{...}}{\text{...}} has fewer braces
    for _ in range(3):
        s = re.sub(r"\\(?:text|mathrm)\{([^{}]*)\}", r"\1", s)
        s = re.sub(r"\\mathbf\{([^{}]*)\}", r"<strong>\1</strong>", s)
    # 2. Convert subscripts/superscripts before \frac so V_{我} becomes V<sub>我</sub> (no braces left!)
    s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([0-9.]+)", r"<sup>\1</sup>", s)
    # 3. Handle \frac{a}{b} iteratively now that inner braces are gone
    for _ in range(5):
        m = re.search(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", s)
        if not m:
            break
        s = s[: m.start()] + f"({m.group(1)}) / ({m.group(2)})" + s[m.end() :]
    # 4. \sum_{a}^{b} or \sum<sub>...</sub><sup>...</sup>
    s = re.sub(r"\\sum(?:<sub>([^<]*)</sub>)?(?:<sup>([^<]*)</sup>)?", lambda m: f"Σ<sub>{m.group(1) or ''}..{m.group(2) or ''}</sub>" if m.group(1) or m.group(2) else "Σ", s)
    # 5. Symbols
    repl = [
        (r"\\times", "×"),
        (r"\\approx", "≈"),
        (r"\\le\b", "≤"),
        (r"\\ge\b", "≥"),
        (r"\\neq\b", "≠"),
        (r"\\pm\b", "±"),
        (r"\\cdot", "·"),
        (r"\\to\b", "→"),
        (r"\\rightarrow", "→"),
        (r"\\Delta", "Δ"),
        (r"\\min\b", "min"),
        (r"\\max\b", "max"),
        (r"\\left", ""),
        (r"\\right", ""),
        (r"\\big(?=[(\[|)\]\}])", ""),
        (r"\\Big(?=[(\[|)\]\}])", ""),
        (r"\\qquad", " &nbsp;&nbsp; "),
        (r"\\quad", " &nbsp; "),
        (r"\\;", " "),
        (r"\\,", " "),
        (r"\\!", ""),
        (r"\\%", "%"),
        (r"\\_", "_"),
    ]
    for pat, rep in repl:
        s = re.sub(pat, rep, s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def inline_md(text: str) -> str:
    # Protect inline code first
    tokens = []

    def stash(html_snip):
        idx = len(tokens)
        tokens.append(html_snip)
        return f"\x00TOK{idx}\x00"

    # Inline code `...`
    text = re.sub(r"`([^`]+)`", lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"), text)
    # Inline math $...$ (not escaped \$)
    text = re.sub(
        r"(?<!\\)\$([^$\n]+?)(?<!\\)\$",
        lambda m: stash(f"<span class='math-inline'>{latex_to_html(html.escape(m.group(1)))}</span>"),
        text,
    )
    # Links [label](url)
    def link_rep(m):
        lbl = html.escape(m.group(1))
        url = m.group(2).strip()
        if url.startswith("http://") or url.startswith("https://"):
            return stash(f'<a href="{html.escape(url)}" target="_blank" rel="noopener">{lbl}</a>')
        return stash(f'<a href="{html.escape(url)}">{lbl}</a>')

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_rep, text)

    # Escape remaining HTML
    text = html.escape(text)
    text = text.replace(r"\$", "$")

    # Bold + Italic
    text = re.sub(r"\*\*\*([^\*]+)\*\*\*", r"<strong><em>\1</em></strong>", text)
    text = re.sub(r"\*\*([^\*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^\*\n]+)\*(?!\*)", r"<em>\1</em>", text)

    # Restore tokens
    for idx, snip in enumerate(tokens):
        text = text.replace(f"\x00TOK{idx}\x00", snip)
    return text


def slugify(text: str, used: set, prefix: str = "sec") -> str:
    clean = re.sub(r"[`*_~<>()（）【】\[\]:：，。、？！?!\"'—–/]+", " ", text).strip()
    # Keep ASCII letters/digits or CJK
    base = re.sub(r"\s+", "-", clean)[:36].strip("-").lower()
    if not base:
        base = prefix
    # Special readable ID for #1..#10 runs
    m_run = re.match(r"^#(\d+)\b", text.strip())
    if m_run:
        base = f"run-{m_run.group(1)}"
    cand = base
    n = 2
    while cand in used:
        cand = f"{base}-{n}"
        n += 1
    used.add(cand)
    return cand


def render_markdown_sections(md_text: str):
    """
    Splits markdown by H2 (## ) into styled .mech-section cards,
    returns (sections_html, toc_items[(id, title, level)], search_sections[(id, title, excerpt)]).
    """
    lines = md_text.splitlines()
    # Skip leading H1 if present
    start = 0
    while start < len(lines) and not lines[start].strip():
        start += 1
    if start < len(lines) and lines[start].startswith("# "):
        start += 1

    # Split into chunks by H2
    chunks = []
    cur_title = None
    cur_lines = []
    for line in lines[start:]:
        if line.startswith("## "):
            if cur_title is not None or any(l.strip() for l in cur_lines):
                chunks.append((cur_title, cur_lines))
            cur_title = line[3:].strip()
            cur_lines = []
        else:
            cur_lines.append(line)
    if cur_title is not None or any(l.strip() for l in cur_lines):
        chunks.append((cur_title, cur_lines))

    used_ids = set()
    toc = []
    search_items = []
    html_parts = []

    for title, body_lines in chunks:
        sec_id = slugify(title or "intro", used_ids)
        if title:
            plain_title = re.sub(r"[`*_]", "", title)
            toc.append((sec_id, plain_title, 2))
        body_html, sub_tocs, excerpt = render_block_lines(body_lines, used_ids)
        if not title and not body_html.strip():
            continue
        toc.extend(sub_tocs)
        if title:
            search_items.append((sec_id, re.sub(r"[`*_]", "", title), excerpt[:140]))
        head_html = f'<h2 id="{sec_id}">{inline_md(title)}</h2>' if title else ""
        html_parts.append(f'<section class="mech-section" id="{sec_id}-box">{head_html}\n{body_html}\n</section>')

    return "\n".join(html_parts), toc, search_items


def render_block_lines(lines, used_ids):
    out = []
    sub_tocs = []
    plain_excerpt_parts = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Horizontal rule
        if re.match(r"^[-*_]{3,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            out.append(f'<pre><code class="lang-{html.escape(lang)}">{html.escape(chr(10).join(code_lines))}</code></pre>')
            continue

        # Display math block $$...$$
        if stripped.startswith("$$"):
            if stripped.endswith("$$") and len(stripped) > 4:
                expr = stripped[2:-2]
                i += 1
            else:
                math_lines = [stripped[2:]]
                i += 1
                while i < n and "$$" not in lines[i]:
                    math_lines.append(lines[i])
                    i += 1
                if i < n:
                    math_lines.append(lines[i].replace("$$", ""))
                    i += 1
                expr = " ".join(math_lines)
            out.append(f'<div class="formula-box">{latex_to_html(html.escape(expr))}</div>')
            continue

        # Headings H3 / H4
        if stripped.startswith("### "):
            ht = stripped[4:].strip()
            hid = slugify(ht, used_ids)
            plain_ht = re.sub(r"[`*_]", "", ht)
            sub_tocs.append((hid, plain_ht, 3))
            out.append(f'<h3 id="{hid}">{inline_md(ht)}</h3>')
            i += 1
            continue
        if stripped.startswith("#### "):
            ht = stripped[5:].strip()
            out.append(f"<h4>{inline_md(ht)}</h4>")
            i += 1
            continue

        # Table
        if "|" in stripped and i + 1 < n and re.match(r"^\s*\|?[\s:\-|]+\|[\s:\-|]*$", lines[i + 1].strip()):
            t_lines = []
            while i < n and "|" in lines[i] and lines[i].strip():
                t_lines.append(lines[i].strip())
                i += 1
            out.append(render_table(t_lines))
            continue

        # Blockquote / Alert
        if stripped.startswith(">"):
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            cls = ""
            if q_lines and re.match(r"^\[!(WARNING|CAUTION|IMPORTANT)\]", q_lines[0].strip(), re.I):
                cls = " warn"
                q_lines[0] = re.sub(r"^\[!\w+\]\s*", "", q_lines[0].strip())
            elif q_lines and re.match(r"^\[!(TIP|NOTE)\]", q_lines[0].strip(), re.I):
                cls = " tip"
                q_lines[0] = re.sub(r"^\[!\w+\]\s*", "", q_lines[0].strip())
            elif q_lines and ("⚠️" in q_lines[0] or "警告" in q_lines[0] or "误区" in q_lines[0]):
                cls = " warn"
            q_html = "".join(f"<p>{inline_md(ql)}</p>" for ql in q_lines if ql.strip())
            out.append(f'<blockquote class="{cls.strip()}">{q_html}</blockquote>')
            continue

        # List (unordered or ordered, supporting 1 level nesting)
        if re.match(r"^(\s*)([-*+]|\d+\.)\s+", line):
            list_lines = []
            while i < n and (
                re.match(r"^(\s*)([-*+]|\d+\.)\s+", lines[i])
                or (lines[i].startswith("  ") and lines[i].strip() and not lines[i].strip().startswith("|"))
            ):
                list_lines.append(lines[i])
                i += 1
            out.append(render_list(list_lines))
            continue

        # Paragraph
        p_lines = []
        while i < n:
            s = lines[i].strip()
            if (
                not s
                or s.startswith("#")
                or s.startswith(">")
                or s.startswith("```")
                or s.startswith("$$")
                or re.match(r"^[-*_]{3,}$", s)
                or re.match(r"^(\s*)([-*+]|\d+\.)\s+", lines[i])
                or ("|" in s and i + 1 < n and re.match(r"^\s*\|?[\s:\-|]+\|[\s:\-|]*$", lines[i + 1].strip()))
            ):
                break
            p_lines.append(s)
            i += 1
        p_txt = " ".join(p_lines)
        if len(plain_excerpt_parts) < 2:
            plain_excerpt_parts.append(re.sub(r"[`*_$\[\]]", "", p_txt))
        out.append(f"<p>{inline_md(p_txt)}</p>")

    return "\n".join(out), sub_tocs, " ".join(plain_excerpt_parts)


def split_table_row(row: str):
    r = row.strip()
    if r.startswith("|"):
        r = r[1:]
    if r.endswith("|"):
        r = r[:-1]
    return [c.strip() for c in r.split("|")]


def render_table(t_lines):
    headers = split_table_row(t_lines[0])
    aligns = []
    if len(t_lines) >= 2:
        for cell in split_table_row(t_lines[1]):
            if cell.startswith(":") and cell.endswith(":"):
                aligns.append("center")
            elif cell.endswith(":"):
                aligns.append("right")
            else:
                aligns.append("left")
    th_html = "".join(
        f'<th style="text-align:{aligns[idx] if idx < len(aligns) else "left"}">{inline_md(h)}</th>'
        for idx, h in enumerate(headers)
    )
    rows_html = []
    for rline in t_lines[2:]:
        cells = split_table_row(rline)
        tds = []
        for idx in range(len(headers)):
            val = cells[idx] if idx < len(cells) else ""
            al = aligns[idx] if idx < len(aligns) else "left"
            tds.append(f'<td style="text-align:{al}">{inline_md(val)}</td>')
        rows_html.append("<tr>" + "".join(tds) + "</tr>")
    return f'<div class="table-wrap"><table class="data-table"><thead><tr>{th_html}</tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>'


def render_list(list_lines):
    first = list_lines[0].lstrip()
    top_tag = "ol" if re.match(r"^\d+\.\s+", first) else "ul"
    items = []
    cur = None
    sub_items = []
    base_indent = len(list_lines[0]) - len(list_lines[0].lstrip())

    def flush():
        nonlocal cur, sub_items
        if cur is not None:
            if sub_items:
                sub_html = "<ul>" + "".join(f"<li>{inline_md(si)}</li>" for si in sub_items) + "</ul>"
                items.append(f"<li>{inline_md(cur)}{sub_html}</li>")
            else:
                items.append(f"<li>{inline_md(cur)}</li>")
        cur = None
        sub_items = []

    for raw in list_lines:
        indent = len(raw) - len(raw.lstrip())
        s = raw.strip()
        m_item = re.match(r"^(?:[-*+]|\d+\.)\s+(.*)$", s)
        if indent > base_indent and m_item:
            sub_items.append(m_item.group(1))
        elif m_item:
            flush()
            cur = m_item.group(1)
        else:
            # Continuation line (e.g. display math or wrapped text inside list item)
            if cur is not None:
                if s.startswith("$$") and s.endswith("$$") and len(s) > 4:
                    cur += " " + f"`{latex_to_html(s[2:-2])}`"
                else:
                    cur += " " + s
    flush()
    return f"<{top_tag}>{''.join(items)}</{top_tag}>"


# ============================================================
# Page Shell
# ============================================================
def render_sidebar(active_key: str) -> str:
    hub_links = "".join(
        f'<a href="{href}" class="nav-link{" active" if key == active_key else ""}"><span class="nav-dot" style="background:{dot}"></span><span>{label}</span></a>'
        for href, label, dot, key in NAV_HUBS
    )
    ch_links = "".join(
        f'<a href="{href}" class="nav-link{" active" if key == active_key else ""}"><span class="nav-dot" style="background:{dot}"></span><span>{label}</span></a>'
        for href, label, dot, key in NAV_CHAPTERS
    )
    return f"""<aside class="sidebar" aria-label="主导航">
  <a href="index.html" class="brand-box">
    <div class="brand-mark">HOI4</div>
    <div class="brand-meta">
      <strong>钢铁雄心 4 · 机制典</strong>
      <small>HOI4 v1.20.2.0 · POSTERN</small>
    </div>
  </a>
  <div class="sidebar-controls">
    <button type="button" class="btn-pill btn-search" data-open-search>
      <span>秒查公式 / 学说 / 成就</span>
      <span class="kbd">Ctrl+K</span>
    </button>
    <button type="button" class="btn-pill" data-theme-toggle title="切换明暗主题">☾</button>
  </div>
  <div class="nav-group">
    <div class="nav-caption">枢纽与交互工具</div>
    {hub_links}
  </div>
  <div class="nav-group">
    <div class="nav-caption">五大专题 · 源码核验精讲</div>
    {ch_links}
  </div>
  <div class="sidebar-foot">
    基准版本：HOI4 <strong>v1.20.2.0 (Operation Postern)</strong><br>
    底层直采：<code>00_defines.lua</code> / 14 轨道 90 子学说 / <code>ai_equipment</code> / Steam 229/298 进度
  </div>
</aside>"""


def render_page(
    filename: str,
    title: str,
    short_title: str,
    active_key: str,
    body_html: str,
    toc_items=None,
    wide: bool = False,
    extra_scripts=None,
    pager=None,
):
    toc_html = ""
    if toc_items and not wide:
        links = "".join(
            f'<a href="#{tid}" class="{"toc-sub" if lvl == 3 else ""}">{html.escape(tname)}</a>'
            for tid, tname, lvl in toc_items[:45]
        )
        toc_html = f"""<aside class="toc-panel" aria-label="本页目录">
  <div class="toc-title">本页目录</div>
  <nav class="toc-list">{links}</nav>
</aside>"""

    pager_html = ""
    if pager:
        prev_l, next_l = pager
        left = f'<a href="{prev_l[0]}" class="btn-pill">← {prev_l[1]}</a>' if prev_l else "<span></span>"
        right = f'<a href="{next_l[0]}" class="btn-pill primary">{next_l[1]} →</a>' if next_l else "<span></span>"
        pager_html = f'<nav class="ch-pager">{left}{right}</nav>'

    scripts_html = "".join(f'<script defer src="assets/{s}?v={ASSET_VER}"></script>\n  ' for s in (extra_scripts or []))

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} · 钢铁雄心 4 机制典 (v1.20.2.0)</title>
  <meta name="description" content="Hearts of Iron IV v1.20.2.0 (Operation Postern) 三军配置、陆海空战斗与补给公式、新版学说浏览器与全成就 40 档攻略">
  <link rel="stylesheet" href="assets/styles.css?v={ASSET_VER}">
  <script defer src="assets/search-index.js?v={ASSET_VER}"></script>
  {scripts_html}<script defer src="assets/app.js?v={ASSET_VER}"></script>
  <script defer src="assets/interactive.js?v={ASSET_VER}"></script>
</head>
<body data-page="{active_key}">
  <a class="skip-link" href="#main">跳到正文</a>
  <header class="mobile-bar">
    <button type="button" class="btn-pill" data-nav-toggle>☰ 目录</button>
    <strong style="font-size:14px">{html.escape(short_title)}</strong>
    <div style="display:flex;gap:6px">
      <button type="button" class="btn-pill" data-open-search>搜</button>
      <button type="button" class="btn-pill" data-theme-toggle>☾</button>
    </div>
  </header>
  <div class="app-shell">
    {render_sidebar(active_key)}
    <main id="main" class="main-area">
      <div class="content-grid{" wide" if wide or not toc_html else ""}">
        <div class="article-col">
          {body_html}
          {pager_html}
        </div>
        {toc_html}
      </div>
    </main>
  </div>
  <div id="cmd-modal" class="cmd-backdrop" role="dialog" aria-modal="true" aria-label="全局快速检索">
    <div class="cmd-dialog">
      <div class="cmd-input-wrap">
        <span style="color:var(--ink-muted)">🔎</span>
        <input id="cmd-input" class="cmd-input" type="search" placeholder="搜索公式、学说、防空、补给、泡泡、和会、成就或国家..." autocomplete="off">
        <span class="kbd">ESC</span>
      </div>
      <div id="cmd-results" class="cmd-results"></div>
    </div>
  </div>
</body>
</html>
"""
    (DOCS / filename).write_text(doc, encoding="utf-8")


# ============================================================
# Build All Pages
# ============================================================
def build_index():
    body = """<section class="hero-banner">
  <div class="eyebrow">HEARTS OF IRON IV · MECHANICS &amp; ACHIEVEMENT COMPENDIUM · v1.20.2.0</div>
  <h1>钢铁雄心 4 · 机制图谱、三军配置与全成就速查典</h1>
  <p class="subtitle">直采本机 <strong>Hearts of Iron IV v1.20.2.0 (Operation Postern)</strong> 游戏源码（<code>00_defines.lua</code>、<code>common/doctrines/</code>、<code>common/units/</code>、<code>common/ai_equipment/</code>、<code>00_static_modifiers.txt</code>），融合 <code>@钢4ocea</code> 现版本实战配置与 Steam 实时成就进度（<strong>229 / 298</strong>），一站覆盖 <strong>三军编制、陆海空战斗公式、地块补给站、指挥部与突破点、新版四层学说体系、和平谈判与全成就 35 档随机化路线图</strong>。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">基准版本：v1.20.2.0 (1ca0)</span>
    <span class="meta-chip">14 学说轨道 · 90 子学说直采</span>
    <span class="meta-chip">4 合 1 实战公式实算器</span>
    <span class="meta-chip">全成就 35 档随机化（229/298）</span>
    <span class="meta-chip">按 Ctrl+K 或 / 全站秒搜</span>
  </div>
</section>

<div class="card-grid">
  <a href="doctrines.html" class="card" style="border-top:4px solid var(--p-doctrine)">
    <h3>★ 新版学说与 90 子学说浏览器</h3>
    <p>拆解母学说、轨道里程碑、精通度与精通银行机制，交互筛选陆/空/海/特种全部 14 轨道与 90 个子学说的触发与增益条件。</p>
  </a>
  <a href="lab.html" class="card" style="border-top:4px solid var(--p-supply)">
    <h3>★ 四合一实战公式计算器</h3>
    <p>实时实算：多师打 1 师破防与小时组织度伤害、师级防空炮 CAS/红空收益、地块补给逐步衰减、空战 3v1 探测与交换比。</p>
  </a>
  <a href="achievements.html" class="card" style="border-top:4px solid var(--p-ach)">
    <h3>★ 全成就 35 档交互路线图（12/31 新随机）</h3>
    <p>基于最新 Steam 229/298 进度（已含 To The Bitter End）重新随机规划剩余 69 项成就：35 档全可玩，支持检索、筛选与本地打勾记录。</p>
  </a>
  <a href="runs-01-10.html" class="card" style="border-top:4px solid var(--p-warn)">
    <h3>★ 前十档深度攻略与防废档</h3>
    <p>#1 伊朗至 #10 国民政府逐档拆解：历史/非历史开局选型、AI 预设路线核验、核心卡点与 30 秒铁人刷局验货法。</p>
  </a>
</div>

<div class="card" style="margin-bottom:22px">
  <h3 style="margin:0 0 10px">常见实战卡点 · 症状一秒直达</h3>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>你遇到的实战问题</th><th>核心底层根因（v1.20.2.0 源码）</th><th>直达精讲 / 实算器</th></tr></thead>
    <tbody>
      <tr><td>为什么 100 攻打不掉多少组织度 / 多师打 1 师怎么破防</td><td>未破防仅 10% 命中（0.1325 组织度/h）；防守防御是共享池，多师总攻溢出部分吃 40% 暴击</td><td><a href="ch02-land-combat.html">Ch02 陆战公式</a> · <a href="lab.html#calc-land">破防实算器</a></td></tr>
      <tr><td>为什么会出现「绿 18」「红 82」或「绿 86 瞬间跳红 31」</td><td>数字=前排组织度现状占比（不含预备队），颜色=耗光耗时趋势；预备队进场瞬间拉大分母</td><td><a href="ch02-land-combat.html">Ch02 泡泡算法</a></td></tr>
      <tr><td>每个师到底该配多少防空炮？省份防空塔能防 CAS 吗？</td><td>师均 <code>AA ≥ 4.3</code> 立刻吃满 -75% CAS 减伤封顶；防空塔只防战轰/后勤打击（每级 -12%）</td><td><a href="ch02-land-combat.html">Ch02 防空定量</a> · <a href="lab.html#calc-aa">防空实算器</a></td></tr>
      <tr><td>前线突然爆红断粮，起步衰减 0.50 / 递增衰减 0.70 怎么算</td><td>首都总库 → 补给站水塔（10+5×铁路）→ 单格水龙头（每步递增 +0.70），双卡车+满基建可救 30 倍</td><td><a href="ch03-supply.html">Ch03 补给详解</a> · <a href="lab.html#calc-supply">补给实算器</a></td></tr>
      <tr><td>集团军指挥部（HQ）和特殊项目突破点值不值得早搞</td><td>无 HQ 规划上限与速度打 8 折；10 支援装备给 26 师套光环；科研槽 +0.12%/天 + 设施科学家基础研究</td><td><a href="ch03-supply.html">Ch03 指挥部与突破点</a></td></tr>
      <tr><td>空优任务效率掉不满 / 1940 战斗机对 AI 交换比是多少</td><td>航程覆盖、机场超载(2×惩罚)、缺油(×0.25)扣界面效率；学说词条直接放大实战空攻/空防/机动</td><td><a href="ch04-air-peace.html">Ch04 空战效率</a> · <a href="ch01-meta.html">1940 交换比</a></td></tr>
      <tr><td>新版学说换母学说会怎样？子学说精通度怎么刷最快？</td><td>切换母学说重置全领域精通；单轨月上限 40 点；装甲 10× / 支援 8× 吃满快；派武官白嫖 10%</td><td><a href="doctrines.html">新版学说浏览器</a></td></tr>
      <tr><td>和平谈判第 6 轮之后为什么不再给新点数？</td><td>总分池 = 战败方价值×1.35，仅前 5 轮各发 20%；第 6 轮起只有余额与递减冲突退款（100/92/84/76%）</td><td><a href="ch04-air-peace.html">Ch04 和会点数</a></td></tr>
    </tbody>
  </table></div>
</div>

<section class="diagram-card">
  <figcaption class="diagram-head">
    <span>全局系统导图 · 战争机器六大模块传导</span>
    <strong>《钢铁雄心 4 (v1.20.2.0)》核心机制流转总图</strong>
  </figcaption>
  <div class="diagram-scroll"><svg viewBox="0 0 960 250" width="100%" style="max-width:960px;height:auto;display:block;margin:0 auto" role="img" aria-label="钢铁雄心4核心机制流转图">
    <defs>
      <marker id="hoi-arr" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
        <path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="#7c6848"/>
      </marker>
    </defs>
    <g><rect x="20" y="22" width="210" height="74" rx="9" fill="#e6efe5" stroke="#3e5b3c" stroke-width="1.6"/><text x="125" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#1a222b">① 三军编制与装备设计</text><text x="125" y="73" text-anchor="middle" font-size="11" fill="#505e6d">步坦炮编制 / 坦克·飞机·舰船蓝图</text></g>
    <g><rect x="260" y="22" width="210" height="74" rx="9" fill="#f7ece0" stroke="#9a6b24" stroke-width="1.6"/><text x="365" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#1a222b">② 补给网络、HQ 与项目</text><text x="365" y="73" text-anchor="middle" font-size="11" fill="#505e6d">首都库→水塔→单格 / 规划100% / 突击工兵</text></g>
    <g><rect x="500" y="22" width="210" height="74" rx="9" fill="#e6eff7" stroke="#265985" stroke-width="1.6"/><text x="605" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#1a222b">③ 制空体系、空战与防空</text><text x="605" y="73" text-anchor="middle" font-size="11" fill="#505e6d">探测+3v1 / 空防空攻 / AA -75% CAS</text></g>
    <g><rect x="740" y="22" width="200" height="74" rx="9" fill="#f9e8ec" stroke="#9b2c3d" stroke-width="1.6"/><text x="840" y="54" text-anchor="middle" font-size="13" font-weight="700" fill="#1a222b">④ 陆战攻防与战斗泡泡</text><text x="840" y="73" text-anchor="middle" font-size="11" fill="#505e6d">10%/40%破防 / 0.053组织度 / 绿泡趋势</text></g>
    <g><rect x="140" y="152" width="310" height="74" rx="9" fill="#f1e9f6" stroke="#6a3d7a" stroke-width="1.6"/><text x="295" y="184" text-anchor="middle" font-size="13" font-weight="700" fill="#1a222b">⑤ v1.20 新版四层学说体系</text><text x="295" y="203" text-anchor="middle" font-size="11" fill="#505e6d">母学说里程碑 + 14轨道 + 90子学说 + 精通度(月上限40)</text></g>
    <g><rect x="510" y="152" width="310" height="74" rx="9" fill="#e5f2f2" stroke="#1d6b6e" stroke-width="1.6"/><text x="665" y="184" text-anchor="middle" font-size="13" font-weight="700" fill="#1a222b">⑥ 和平谈判与全成就规划</text><text x="665" y="203" text-anchor="middle" font-size="11" fill="#505e6d">1.35×分池 / 5轮20% / 冲突退款 / 40档全成就</text></g>
    <line x1="230" y1="59" x2="258" y2="59" stroke="#7c6848" stroke-width="1.8" marker-end="url(#hoi-arr)"/>
    <line x1="470" y1="59" x2="498" y2="59" stroke="#7c6848" stroke-width="1.8" marker-end="url(#hoi-arr)"/>
    <line x1="710" y1="59" x2="738" y2="59" stroke="#7c6848" stroke-width="1.8" marker-end="url(#hoi-arr)"/>
    <line x1="840" y1="96" x2="730" y2="150" stroke="#7c6848" stroke-width="1.8" marker-end="url(#hoi-arr)"/>
    <line x1="790" y1="96" x2="410" y2="150" stroke="#7c6848" stroke-width="1.8" marker-end="url(#hoi-arr)"/>
    <line x1="260" y1="152" x2="155" y2="98" stroke="#7c6848" stroke-width="1.8" marker-end="url(#hoi-arr)"/>
  </svg></div>
</section>

<h2 style="font-family:var(--font-serif);margin:0 0 14px">五大深度精讲章节</h2>
<div class="chapter-grid">
  <article class="ch-card">
    <div class="ch-card-head"><span class="ch-num">CH 01</span><span class="pillar-badge" style="background:var(--p-land)">三军配置与蓝图</span></div>
    <h3><a href="ch01-meta.html">现版本三军配置、装甲/空海蓝图与 1940 空战交换比</a></h3>
    <p>破除过时图文误区，结合 <code>@钢4ocea</code> 实战方案与本地模块数值，给出陆军编制、中坦/重坦设计、战斗机/CAS 蓝图、舰队编组、按国力抄作业决策表，以及 1940 改进机身对阵各国 AI 战斗机的精确白板与 IC 交换比。</p>
    <div class="ch-flow"><strong>覆盖：</strong>陆军编制 · 装甲设计 · 空军交换比 · 海军配置 · 抄作业总表</div>
  </article>
  <article class="ch-card">
    <div class="ch-card-head"><span class="ch-num">CH 02</span><span class="pillar-badge" style="background:var(--p-warn)">陆战底层数学</span></div>
    <h3><a href="ch02-land-combat.html">陆战攻击伤害、多师破防、防空炮定量与泡泡算法</a></h3>
    <p>拆解 100 攻（不破防）每小时 0.1325 / 0.1855 组织度伤害、影响攻击力的加算与乘算桶表、多师集火消耗单师共享防御池、师级防空炮（4.3 阈值 75% CAS 减伤与红空曲线）与省份防空塔定量，以及泡泡数字/颜色三大算例。</p>
    <div class="ch-flow"><strong>覆盖：</strong>伤害公式 · 乘算桶 · 多师破防 · 防空炮定量 · 战斗泡泡</div>
  </article>
  <article class="ch-card">
    <div class="ch-card-head"><span class="ch-num">CH 03</span><span class="pillar-badge" style="background:var(--p-supply)">后勤与指挥体系</span></div>
    <h3><a href="ch03-supply.html">地块补给算例、补给站、指挥部（HQ）与突破点机制</a></h3>
    <p>用「总水厂 → 水塔 → 单格水龙头」彻底讲透首都补给库、起步衰减 0.50 与递增衰减 0.70 及三大手把手算例；附集团军/海军 HQ 全军光环表、特殊项目突破点 5 大积累来源与突击工兵连 3 步解锁流程。</p>
    <div class="ch-flow"><strong>覆盖：</strong>首都补给库 · 起步/递增衰减 · Army/Naval HQ · 突破点 · 突击工兵</div>
  </article>
  <article class="ch-card">
    <div class="ch-card-head"><span class="ch-num">CH 04</span><span class="pillar-badge" style="background:var(--p-air)">制空与战后分赃</span></div>
    <h3><a href="ch04-air-peace.html">空战三阶段、空优任务效率与和平谈判点数机制</a></h3>
    <p>精准拆解 8h 空战节奏、探测率（雷达/机数/天气/夜间）、3v1 接敌上限与速度+65%/机动-45% 击落公式；区分界面任务效率与学说属性放大词条；详解和会 1.35× 总分池、前 5 轮 20% 发放与第 6 轮起冲突退款。</p>
    <div class="ch-flow"><strong>覆盖：</strong>空战机制 · 空优效率 · 战争分数 · 前 5 轮发分 · 冲突退款</div>
  </article>
  <article class="ch-card">
    <div class="ch-card-head"><span class="ch-num">CH 05</span><span class="pillar-badge" style="background:var(--p-ach)">全成就实战攻略</span></div>
    <h3><a href="runs-01-10.html">前十档（#1 – #10）深度攻略、预设路线核验与防废档</a></h3>
    <p>覆盖 #1 伊朗至 #10 国民政府的历史/非历史选型表、德苏对波兰宣战概率源码核验、#1 伊朗 30 秒铁人刷局验货法，以及智利、日本、捷克、英国 7 合 1、比利时、印度莫卧儿、澳洲、菲律宾、抗日 3 合 1 核心卡点。</p>
    <div class="ch-flow"><strong>覆盖：</strong>#1–#10 逐档攻略 · 德苏路线核验 · 防废档红线 · 40 档总表联动</div>
  </article>
</div>
"""
    render_page("index.html", "全景总览", "全景总览", "home", body, wide=True)


def build_markdown_chapter(md_file, out_html, title, short_title, active_key, eyebrow, subtitle, chips, pager):
    md_text = (CONTENT / md_file).read_text(encoding="utf-8")
    sec_html, toc, search_items = render_markdown_sections(md_text)
    chips_html = "".join(f'<span class="meta-chip">{html.escape(c)}</span>' for c in chips)
    hero = f"""<section class="hero-banner">
  <div class="eyebrow">{html.escape(eyebrow)}</div>
  <h1>{html.escape(title)}</h1>
  <p class="subtitle">{subtitle}</p>
  <div class="hero-meta-row">{chips_html}</div>
</section>
{sec_html}"""
    render_page(out_html, title, short_title, active_key, hero, toc_items=toc, pager=pager)
    return [(out_html, sid, stitle, ex) for sid, stitle, ex in search_items]


def build_doctrines_page():
    doc_data = json.loads((DATA / "doctrines.json").read_text(encoding="utf-8"))
    (ASSETS / "doctrines-data.js").write_text(
        "window.__HOI4_DOCTRINES__ = " + json.dumps(doc_data, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    body = """<section class="hero-banner">
  <div class="eyebrow">DOCTRINES EXPLORER · v1.20.2.0 (OPERATION POSTERN)</div>
  <h1>新版学说体系与全部 90 个子学说条件浏览器</h1>
  <p class="subtitle">完整直采本地 <code>common/doctrines/</code> 源码与简体中文词条。系统拆解 <strong>母学说（主要学说）→ 轨道（学说线）→ 子学说 → 精通度（Mastery）→ 里程碑（Milestone）</strong> 的联动关系，并支持按领域、轨道、触发条件与精通覆写交互筛选全部 <strong>14 条轨道 / 90 个子学说</strong>。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">陆军：4 母学说 · 4 轨道 · 32 子学说</span>
    <span class="meta-chip">空军：3 母学说 · 4 轨道 · 25 子学说</span>
    <span class="meta-chip">海军：3 母学说 · 4 轨道 · 25 子学说</span>
    <span class="meta-chip">特种：2 母学说 · 2 轨道 · 8 子学说</span>
  </div>
</section>

<section class="mech-section" id="doc-mechanics">
  <h2>一、新版学说运作机制与母子学说关系</h2>
  <div class="two-col">
    <div class="card">
      <h3>1. 母学说与子学说如何联动？</h3>
      <ul style="margin:6px 0 0;padding-left:18px;font-size:13.5px">
        <li><strong>母学说（Grand Doctrine）</strong>：花经验激活（陆/海/空 <code>100 XP</code>，特种 <code>60 XP</code>），同领域互斥。提供初始加成，并开放下属全部轨道。<strong>同一领域的不同母学说开放相同轨道，可自由混搭任意子学说。</strong></li>
        <li><strong>子学说（Subdoctrine）</strong>：插入对应轨道，激活后不再花经验逐级点，而是靠指定兵种作战/训练积累<strong>精通度</strong>自动解锁后续 4–5 级奖励（默认每级 <code>100</code>，满级 <code>500</code>；人民民兵 <code>4×50=200</code>；特种 <code>5×60=300</code>）。</li>
        <li><strong>里程碑（Milestone）</strong>：当某条轨道的子学说刷满全部精通时，自动解锁<strong>当前母学说</strong>在该轨道对应的终极里程碑奖励（例如陆军各母学说的 <code>+1 编制列</code>）。</li>
      </ul>
    </div>
    <div class="card">
      <h3>2. 精通度流速、精通银行与切换惩罚</h3>
      <ul style="margin:6px 0 0;padding-left:18px;font-size:13.5px">
        <li><strong>实战人力标尺</strong>：<code>100,000 / 轨道倍率</code> 后边际递减；单轨道每月硬上限 <strong>40 点</strong>（刷满 500 至少需 12.5 个月）。</li>
        <li><strong>训练 / 海军任务折减</strong>：演习效率仅实战 <strong>10%</strong>；海军非海战任务：破交 <code>30%</code>、巡逻/护航/布扫雷 <code>20%</code>、主力舰队 <code>5%</code>。</li>
        <li><strong>三大外挂加速</strong>：派<strong>军事武官</strong>白嫖驻在国单位精通的 <strong>10%</strong>；<strong>阵营共享</strong>基础 <code>+10/月</code> + 每战区司令 <code>+2/月</code>；战区司令按 <code>(攻+防)×1%</code> 额外转化。</li>
        <li><strong>精通银行 &amp; 切换惩罚</strong>：空轨/满轨时按 <strong>25%</strong> 存入银行（上限 <code>200</code>），换子学说时直接注入；<strong>但切换母学说会重置该领域全部精通度！</strong></li>
      </ul>
    </div>
  </div>

  <h3 id="land-grand-table">陆军 4 大母学说初始加成与 4 条轨道里程碑对照</h3>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>母学说（100 陆军经验）</th><th>初始激活增益</th><th>步兵线里程碑</th><th>炮兵与支援线里程碑</th><th>装甲线里程碑</th><th>作战线里程碑</th></tr></thead>
    <tbody>
      <tr><td><strong>机动作战</strong></td><td>计划速度 +20%，陆军移速 +10%，战术<code>出其不意</code></td><td>移动组织度损失 -15%，增援率 +2%，战术<code>迟滞</code></td><td>计划速度 +10%，低组织度损耗 -10%，战术<code>压倒性火力</code></td><td><strong>+1 编制列</strong>，全军突破 +15%，战术<code>闪电战</code></td><td>计划速度 +20%，团级支援营组织度 +10 / 突破 +10%，战术<code>反手一击</code></td></tr>
      <tr><td><strong>优势火力</strong></td><td>线炮软攻 +10%，支援炮软攻 +5%，战术<code>压倒性火力</code></td><td>补给消耗 -10%，战术<code>弹性防御</code></td><td><strong>+1 编制列</strong>，支援连组织度 +10，计划衰减 -10%，战术<code>弹幕</code></td><td>全军恢复率 +0.1，团级支援营软/硬攻 +5%，战术<code>迟滞</code></td><td>全军恢复率 +0.2，计划衰减 -10%，战术<code>战术撤退</code></td></tr>
      <tr><td><strong>决战计划</strong></td><td>计划上限 +10%，每日指挥点 +0.25，战术<code>计划进攻</code></td><td><strong>+1 编制列</strong>，堑壕上限 +5%，战术<code>弹性防御</code></td><td>协调性 +10%，团级支援营防御 +10% / 堑壕 +0.2，战术<code>压倒性火力</code></td><td>增援率 +2%，战术<code>突破</code></td><td>协调性 +10%，指挥点上限 +30</td></tr>
      <tr><td><strong>人海突击</strong></td><td>无补给缓冲 +48h，缺补给惩罚 -15%，战术<code>无情突击</code></td><td>步兵营战宽 <strong>-0.2</strong>，团级支援营补给 -0.02 / 恢复率 +0.1，战术<code>人海战术</code></td><td><strong>+1 编制列</strong>，增援率 +2%，战术<code>弹性防御</code></td><td>增援率 +2%，战术<code>压倒性火力</code></td><td>伤亡周战支 +0.1%，最低训练度 -10%，补给消耗 -15%，战术<code>反手一击</code></td></tr>
    </tbody>
  </table></div>

  <h3 id="other-grand-table">空军 / 海军 / 特种部队母学说速览</h3>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>领域</th><th>母学说</th><th>前置与花费</th><th>初始增益与核心里程碑倾向</th></tr></thead>
    <tbody>
      <tr><td>空军</td><td><strong>战略破坏</strong></td><td>无前置 · 100 空军 XP</td><td>初始护航 +25%、战略轰炸 +20%；里程碑强化战斗机机动/拦截、战轰防御与轰炸、重战机动</td></tr>
      <tr><td>空军</td><td><strong>战场支援</strong></td><td>无前置 · 100 空军 XP</td><td>初始空优探测 +15%、CAS 效率 +20%；里程碑强化王牌生成、地面空优加成 +15%、CAS 在场率/机动 +20%</td></tr>
      <tr><td>空军</td><td><strong>连续作战</strong></td><td>无前置 · 100 空军 XP</td><td>初始拦截探测 +20%、空优任务效率 +10%；里程碑强化战斗机机动 +10%/经验 +15%、战轰隐蔽 -40%、战术轰炸 +20%</td></tr>
      <tr><td>海军</td><td><strong>存在舰队</strong></td><td>无前置 · 100 海军 XP</td><td>初始战列舰组织度 +15、主力舰防御 +10%；里程碑强化主力舰攻击/出击省组织度、防空、护航、布雷</td></tr>
      <tr><td>海军</td><td><strong>贸易封锁</strong></td><td>无前置 · 100 海军 XP</td><td>初始潜艇组织度 +10/探测 +10%、破交 +15%；里程碑强化潜艇鱼雷与隐蔽、海军探测、航母出击 +30%</td></tr>
      <tr><td>海军</td><td><strong>基地打击</strong></td><td>无前置 · 100 海军 XP</td><td>初始航母组织度 +20、港口袭击 +40%；里程碑强化航母出击 +30%/舰载机机动 +10%/过载惩罚 -10%</td></tr>
      <tr><td>特种</td><td><strong>扩大特种部队</strong></td><td>任一特种科技 · 60 陆军 XP</td><td>初始特种上限 +4%、训练时间 -20%；两条轨道里程碑合计再给 +8% 特种上限、+5% 软攻、+5 组织度</td></tr>
      <tr><td>特种</td><td><strong>精英特种部队</strong></td><td>任一特种科技 · 60 陆军 XP</td><td>初始特种组织度 +10、断补缓冲 +24h；两条轨道里程碑合计给冷热适应 +20%、软攻 +10%、突破/防御 +5%、上限 +4%</td></tr>
    </tbody>
  </table></div>
</section>

<section class="mech-section" id="doctrine-explorer">
  <h2>二、全部 14 轨道增益条件 &amp; 90 子学说交互浏览器</h2>
  <div id="doc-folder-tabs" class="tab-bar"></div>
  <h3 style="margin-top:8px">当前领域轨道精通度增益条件</h3>
  <div class="table-wrap"><table class="data-table">
    <thead><tr><th>轨道名称</th><th>默认贡献兵种 / 装备</th><th>人力倍率</th><th>满效递减参考人力</th><th>轨道激活条件</th></tr></thead>
    <tbody id="doc-tracks-tbody"></tbody>
  </table></div>

  <h3 style="margin-top:18px">子学说卡片检索（触发条件 · 精通源 · 阶段奖励）</h3>
  <div class="filter-bar">
    <select id="doc-track-select" class="select-ctrl"></select>
    <input id="doc-search-input" class="input-ctrl" type="search" placeholder="搜索子学说名称、特殊项目、科技、兵种或奖励名称...">
    <label style="display:inline-flex;align-items:center;gap:6px;font-size:13px;cursor:pointer">
      <input id="doc-only-special" type="checkbox"> 仅看有特殊前置 / 精通覆写 / 互斥
    </label>
  </div>
  <div id="doc-count-label" style="font-size:12.5px;color:var(--ink-muted);margin-bottom:6px"></div>
  <div id="doc-sub-grid" class="doc-grid"></div>
</section>
"""
    render_page(
        "doctrines.html",
        "新版学说与 90 子学说浏览器",
        "新版学说浏览器",
        "doctrines",
        body,
        wide=True,
        extra_scripts=["doctrines-data.js"],
    )
    return doc_data


def build_lab_page():
    body = """<section class="hero-banner">
  <div class="eyebrow">INTERACTIVE WAR-ROOM LAB · v1.20.2.0 DEFINES</div>
  <h1>HOI4 四合一实战公式计算器</h1>
  <p class="subtitle">全部公式与常量直采本地 <strong>v1.20.2.0 <code>00_defines.lua</code></strong>：实时演算 <strong>多师打 1 师破防伤害、师级防空炮定量收益、单格补给逐步衰减、空战 3v1 探测与交换比</strong>。</p>
</section>

<div id="hoi4-lab-root" class="calc-grid">
  <section class="calc-card" id="calc-land">
    <h3>① 陆战伤害 &amp; 多师破防共享池实算器</h3>
    <div class="calc-row"><label><span>进攻师数量（同时瞄准 1 个守军）</span><span id="c1-divs-v"></span></label><input id="c1-divs" type="range" min="1" max="6" value="3"></div>
    <div class="calc-row"><label><span>单师有效攻击力（含地形/修正/软硬配比）</span><span id="c1-atk-v"></span></label><input id="c1-atk" type="range" min="20" max="800" step="10" value="150"></div>
    <div class="calc-row"><label><span>防守单师防御池（每小时重置）</span><span id="c1-def-v"></span></label><input id="c1-def" type="range" min="0" max="1200" step="10" value="300"></div>
    <div class="calc-row"><label><span>防守师当前组织度</span><span id="c1-org-v"></span></label><input id="c1-org" type="range" min="10" max="100" step="2" value="60"></div>
    <div class="calc-row"><label style="justify-content:flex-start;gap:8px;cursor:pointer"><input id="c1-armor" type="checkbox"> 进攻方拥有金盾优势（组织度骰 1d4 → 1d6，均伤 +40%）</label></div>
    <div id="c1-res" class="calc-result"></div>
  </section>

  <section class="calc-card" id="calc-aa">
    <h3>② 陆军师级防空炮（AA）定量收益计算器</h3>
    <div class="calc-row"><label><span>全师对空攻击（1936 支防 = 15.2｜1940 = 20｜SPAA = 60+）</span><span id="c2-aa-v"></span></label><input id="c2-aa" type="range" min="0" max="150" step="0.5" value="15.2"></div>
    <div class="calc-row"><label><span>敌方空域制空权优势程度（满红空 100% = -35% 防御）</span><span id="c2-redair-v"></span></label><input id="c2-redair" type="range" min="0" max="100" step="5" value="100"></div>
    <div id="c2-res" class="calc-result"></div>
  </section>

  <section class="calc-card" id="calc-supply">
    <h3>③ 地块单格补给流（起步 0.50 / 递增 0.70）计算器</h3>
    <div class="calc-row"><label><span>连回首都瓶颈铁路等级</span><span id="c3-rail-v"></span></label><input id="c3-rail" type="range" min="1" max="5" value="3"></div>
    <div class="calc-row">
      <label><span>补给站摩托化等级</span></label>
      <select id="c3-moto" class="select-ctrl" style="width:100%">
        <option value="0">0 级：马车（+0 起点流）</option>
        <option value="1">1 级：单卡车（≈ +1.1 起点流）</option>
        <option value="2" selected>2 级：双卡车全摩托化（≈ +2.2 起点流）</option>
      </select>
    </div>
    <div class="calc-row"><label><span>距离补给站格数（0 = 站内本身）</span><span id="c3-dist-v"></span></label><input id="c3-dist" type="range" min="0" max="6" value="3"></div>
    <div class="calc-row"><label><span>沿途州基础设施等级（每级减免 6% 衰减）</span><span id="c3-infra-v"></span></label><input id="c3-infra" type="range" min="0" max="5" value="3"></div>
    <div class="calc-row">
      <label><span>沿途主要地形</span></label>
      <select id="c3-terrain" class="select-ctrl" style="width:100%">
        <option value="-0.2">城市（-20% 衰减）</option>
        <option value="0" selected>平原（0%）</option>
        <option value="0.08">森林（+8%）</option>
        <option value="0.10">丘陵（+10%）</option>
        <option value="0.12">山地（+12%）</option>
        <option value="0.14">沙漠（+14%）</option>
        <option value="0.16">丛林 / 沼泽（+16%）</option>
      </select>
    </div>
    <div class="calc-row"><label style="justify-content:flex-start;gap:8px;cursor:pointer"><input id="c3-river" type="checkbox"> 路径跨河（衰减再 +20%）</label></div>
    <div id="c3-res" class="calc-result"></div>
  </section>

  <section class="calc-card" id="calc-air">
    <h3>④ 空战 3v1 探测接敌与交换比估算器</h3>
    <div class="two-col" style="margin-bottom:0;gap:12px">
      <div>
        <div class="calc-row"><label><span>我方有效出动架数</span><span id="c4-our-n-v"></span></label><input id="c4-our-n" type="range" min="100" max="3000" step="50" value="1000"></div>
        <div class="calc-row"><label><span>我方对空攻击</span><span id="c4-our-atk-v"></span></label><input id="c4-our-atk" type="range" min="10" max="90" value="54"></div>
        <div class="calc-row"><label><span>我方对空防御</span><span id="c4-our-def-v"></span></label><input id="c4-our-def" type="range" min="5" max="45" value="25"></div>
        <div class="calc-row"><label><span>我方探测率（含雷达）</span><span id="c4-our-det-v"></span></label><input id="c4-our-det" type="range" min="10" max="100" step="5" value="80"></div>
      </div>
      <div>
        <div class="calc-row"><label><span>敌方有效出动架数</span><span id="c4-en-n-v"></span></label><input id="c4-en-n" type="range" min="100" max="3000" step="50" value="1000"></div>
        <div class="calc-row"><label><span>敌方对空攻击</span><span id="c4-en-atk-v"></span></label><input id="c4-en-atk" type="range" min="10" max="90" value="30"></div>
        <div class="calc-row"><label><span>敌方对空防御</span><span id="c4-en-def-v"></span></label><input id="c4-en-def" type="range" min="5" max="45" value="13"></div>
        <div class="calc-row"><label><span>敌方探测率</span><span id="c4-en-det-v"></span></label><input id="c4-en-det" type="range" min="10" max="100" step="5" value="50"></div>
      </div>
    </div>
    <div id="c4-res" class="calc-result"></div>
  </section>
</div>
"""
    render_page("lab.html", "四合一实战公式计算器", "公式计算器", "lab", body, wide=True)


def build_achievements_page():
    cp = json.loads((DATA / "campaign_plan.json").read_text(encoding="utf-8-sig"))
    ra = json.loads((DATA / "remaining_achievements.json").read_text(encoding="utf-8-sig"))
    locked_map = {}
    for item in ra.get("locked", []):
        k = item.get("hoi_key") or item.get("api_name")
        locked_map[k] = {
            "api": k,
            "name": item.get("en_name") or item.get("zh_name") or k,
            "desc": item.get("en_desc") or item.get("zh_desc") or "",
        }
        if item.get("api_name"):
            locked_map[item["api_name"]] = locked_map[k]

    runs = []
    seq = 1
    total_playable = len(cp["playable_order"])
    s1_cut = max(1, total_playable // 3)
    s2_cut = max(s1_cut + 1, (2 * total_playable) // 3)
    for group_key, stage_fn in [
        ("playable_order", lambda s: "s1" if s <= s1_cut else ("s2" if s <= s2_cut else "s3")),
        ("ttbe_order", lambda s: "ttbe"),
    ]:
        for r in cp[group_key]:
            ach_details = [locked_map.get(a, {"api": a, "name": a, "desc": ""}) for a in r["achs"]]
            runs.append({
                "seq": seq,
                "id": r["id"],
                "country": r["country"],
                "tag": r["tag"],
                "route": r["route"],
                "diff": int(r["diff"]),
                "dlc": r.get("dlc", ""),
                "stage": stage_fn(seq),
                "achs": r["achs"],
                "ach_details": ach_details,
            })
            seq += 1

    total_all = ra.get("total", 298)
    base_unlocked = ra.get("unlocked_count", 229)
    rem_count = ra.get("locked_count", 69)
    pct_done = f"{(base_unlocked / total_all * 100):.1f}%"
    n_runs = len(runs)
    n_ttbe = len(cp.get("ttbe_order", []))

    ach_payload = {
        "total": total_all,
        "base_unlocked": base_unlocked,
        "remaining": rem_count,
        "runs": runs,
    }
    (ASSETS / "achievements-data.js").write_text(
        "window.__HOI4_ACHIEVEMENTS__ = " + json.dumps(ach_payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    roadmap_md = (CONTENT / "05_achievements_roadmap.md").read_text(encoding="utf-8")
    notes_html, _, _ = render_markdown_sections(roadmap_md)
    ttbe_opt = f'<option value="ttbe">待补 DLC：To The Bitter End（{n_ttbe} 档）</option>' if n_ttbe else ""

    body = f"""<section class="hero-banner">
  <div class="eyebrow">ACHIEVEMENT ROADMAP · STEAM {base_unlocked} / {total_all} ({pct_done}) · 2026-12-31 重随机</div>
  <h1>全成就 {n_runs} 档随机化交互路线图（v1.20.2.0）</h1>
  <p class="subtitle">基于最新本地 Steam 成就进度（<strong>{base_unlocked} / {total_all} 已解锁，{pct_done}</strong>）重新随机规划剩余 <strong>{rem_count} 项</strong>成就：共 <strong>{n_runs} 档全部立即可玩</strong>（已检测到安装 <em>To The Bitter End</em>，罗马尼亚 3 档已直接并入随机池）。遵循“尽量少开档、不卡双意识形态、同国不连档、前易后难穿插挑战”原则，支持本地勾选保存进度。</p>
  <div class="hero-meta-row">
    <span class="meta-chip">最新进度：{base_unlocked} / {total_all}（较上版 +9）</span>
    <span class="meta-chip">剩余：{rem_count} 项 → {n_runs} 档全可玩</span>
    <span class="meta-chip">随机种子：20261231（0 冲突）</span>
    <span class="meta-chip">进度自动保存在浏览器 localStorage</span>
  </div>
</section>

<div id="ach-tracker">
  <div class="progress-box">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
      <div id="ach-progress-summary" style="font-size:13.5px"></div>
      <div style="display:flex;gap:8px">
        <a href="runs-01-10.html" class="btn-pill primary">查看已归档深度攻略 →</a>
        <button id="ach-reset-btn" type="button" class="btn-pill">重置本地勾选</button>
      </div>
    </div>
    <div class="bar-track">
      <div id="ach-bar-done" class="bar-seg" style="background:var(--olive)"></div>
      <div id="ach-bar-local" class="bar-seg" style="background:var(--accent)"></div>
    </div>
  </div>

  <section class="mech-section">
    <h2>全 {n_runs} 档随机排程表（2026-12-31 版）</h2>
    <div class="filter-bar">
      <input id="ach-search" class="input-ctrl" type="search" placeholder="搜索序号、国家、TAG、路线或成就英文名/条件...">
      <select id="ach-stage" class="select-ctrl">
        <option value="all">全部阶段（{n_runs} 档）</option>
        <option value="s1">第一阶段：热身与爽局（#1–#{s1_cut}）</option>
        <option value="s2">第二阶段：中度扩张与区域霸权（#{s1_cut+1}–#{s2_cut}）</option>
        <option value="s3">第三阶段：硬核攻坚与终极合档（#{s2_cut+1}–#{total_playable}）</option>
        {ttbe_opt}
      </select>
      <select id="ach-diff" class="select-ctrl">
        <option value="all">全部难度</option>
        <option value="1">★☆☆☆☆（1 星）</option>
        <option value="2">★★☆☆☆（2 星）</option>
        <option value="3">★★★☆☆（3 星）</option>
        <option value="4">★★★★☆（4 星）</option>
        <option value="5">★★★★★（5 星）</option>
      </select>
    </div>
    <div class="table-wrap"><table class="data-table">
      <thead><tr><th style="width:44px;text-align:center">完成</th><th style="width:52px">序号</th><th style="width:155px">国家 / 状态</th><th style="width:210px">建议路线</th><th style="width:92px">难度</th><th>本档目标成就与条件</th></tr></thead>
      <tbody id="ach-tbody"></tbody>
    </table></div>
  </section>
</div>

{notes_html}
"""
    render_page(
        "achievements.html",
        f"全成就 {n_runs} 档交互路线图",
        "全成就路线图",
        "achievements",
        body,
        wide=True,
        extra_scripts=["achievements-data.js"],
        pager=(None, ("runs-01-10.html", "重点档位深度攻略")),
    )
    return runs


def main():
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")

    search_index = [
        {"title": "全景总览 · 常见卡点一秒直达", "kind": "枢纽页", "href": "index.html", "sub": "核心系统总图与症状诊断索引", "kw": "总览 首页 overview"},
        {"title": "★ 新版学说与 90 子学说浏览器", "kind": "交互工具", "href": "doctrines.html", "sub": "v1.20.2.0 母学说/轨道里程碑/精通度与全部90子学说条件", "kw": "学说 母学说 子学说 精通 里程碑 mastery doctrine"},
        {"title": "★ 四合一实战公式计算器", "kind": "交互工具", "href": "lab.html", "sub": "陆战破防、师级防空、地块补给流、空战3v1交换比实时算", "kw": "计算器 实算 lab 破防 防空 补给 空战"},
        {"title": "★ 全成就 35 档交互路线图（229/298）", "kind": "交互工具", "href": "achievements.html", "sub": "Steam 229/298 剩余 69 项成就新随机排程（全 DLC 可玩）", "kw": "成就 路线图 35档 steam achievements"},
    ]

    build_index()

    c1 = build_markdown_chapter(
        "01_meta_config.md",
        "ch01-meta.html",
        "现版本三军配置、装甲/空海蓝图与 1940 空战交换比",
        "Ch01 · 三军配置",
        "ch01",
        "CHAPTER 01 · META & DESIGN BLUEPRINTS · v1.20.2.0",
        "基于本地 v1.20.2.0 模块数值与 B 站 <code>@钢4ocea</code> 现版本实战配置，纠偏过时图文误区，给出陆/装/空/海可直接抄作业的完整设计表，以及 1940 改进机身对阵各国 AI 战斗机的精确白板与 IC 交换比。",
        ["陆军编制与新学说", "装甲设计 BV19GCez5EiQ 核验", "1940 改进机 vs AI 交换比", "海军舰队与国力决策表"],
        (("index.html", "返回总览"), ("ch02-land-combat.html", "Ch02 · 陆战破防、防空与泡泡")),
    )
    c2 = build_markdown_chapter(
        "02_land_combat.md",
        "ch02-land-combat.html",
        "陆战伤害公式、多师破防、防空炮定量与泡泡算法",
        "Ch02 · 陆战与防空",
        "ch02",
        "CHAPTER 02 · LAND COMBAT MATH, AA & BATTLE BUBBLE",
        "直采 <code>00_defines.lua</code> 拆解每小时组织度/HP 伤害、攻击力乘加算桶表、多师集火消耗共享防御池、陆军防空炮（4.3 阈值 75% CAS 减伤与红空曲线）及省份防空塔定量，并给出战斗泡泡「绿 18 / 红 82 / 绿 86 跳红 31」三大算例。",
        ["0.053 组织度伤害系数", "多师共享防御池破防", "师级 AA 4.3 吃满 -75% CAS", "战斗泡泡数字与颜色算例"],
        (("ch01-meta.html", "Ch01 · 三军配置"), ("ch03-supply.html", "Ch03 · 补给、HQ 与突破点")),
    )
    c3 = build_markdown_chapter(
        "03_supply_hq_projects.md",
        "ch03-supply.html",
        "地块补给算例、补给站、指挥部（HQ）与突破点机制",
        "Ch03 · 补给与 HQ",
        "ch03",
        "CHAPTER 03 · SUPPLY HUBS, ARMY HQ & SPECIAL PROJECTS",
        "以「总水厂 → 水塔 → 单格水龙头」彻底厘清首都补给库、补给站吞吐与单格起步衰减 <code>0.50</code> / 递增衰减 <code>0.70</code> 的精确算例；附集团军/海军指挥部全军光环表、特殊项目突破点积累速度与突击工兵连解锁。",
        ["起步 0.50 / 递增 0.70 三算例", "Army HQ 规划 100% 与光环", "特殊项目突破点 5 大来源", "突击工兵连 3 步解锁"],
        (("ch02-land-combat.html", "Ch02 · 陆战与防空"), ("ch04-air-peace.html", "Ch04 · 空战与和平谈判")),
    )
    c4 = build_markdown_chapter(
        "04_air_peace.md",
        "ch04-air-peace.html",
        "空战三阶段、空优任务效率与和平谈判点数机制",
        "Ch04 · 空战与和会",
        "ch04",
        "CHAPTER 04 · AIR COMBAT, EFFICIENCY & PEACE CONFERENCES",
        "系统拆解 8 小时空战轮次、探测率（雷达/机数/天气/夜间）、3v1 接敌上限与空防/速度/机动击落公式；严格区分界面任务效率与学说词条放大；详解和会 <code>1.35×</code> 总分池、前 5 轮 20% 发放与第 6 轮起冲突折价退款。",
        ["8h 轮次与 3v1 接敌上限", "界面效率 vs 空优属性放大", "和会 1.35× 分池与 20%×5", "冲突退款 100/92/84/76%"],
        (("ch03-supply.html", "Ch03 · 补给与 HQ"), ("doctrines.html", "新版学说与 90 子学说浏览器")),
    )
    c5 = build_markdown_chapter(
        "06_runs_01_to_10.md",
        "runs-01-10.html",
        "前十档（#1 – #10）深度攻略、德苏路线核验与防废档指南",
        "前十档深度攻略",
        "runs",
        "CAMPAIGN GUIDES · RUNS #01 – #10 DEEP WALKTHROUGHS",
        "逐档拆解前十个成就档的历史/非历史开局选择、关键 AI 预设路线、最致命废档卡点与破局节奏，并附 #1 伊朗德苏对波兰宣战概率源码核验与 30 秒铁人刷局验货流程。",
        ["#1 伊朗 30 秒刷局验货", "#2 智利 / #3 日本 / #4 捷克", "#5 英国 7 合 1 大丰收", "#6–#10 比/印/澳/菲/中"],
        (("achievements.html", "全成就 40 档路线图"), ("index.html", "返回全景总览")),
    )

    doc_data = build_doctrines_page()
    build_lab_page()
    runs = build_achievements_page()

    # Populate global search index
    for href, sid, stitle, ex in (c1 + c2 + c3 + c4 + c5):
        search_index.append({
            "title": stitle,
            "kind": "深度章节",
            "href": f"{href}#{sid}",
            "sub": ex,
            "kw": f"{stitle} {href}",
        })
    for s in doc_data["subdoctrines"]:
        search_index.append({
            "title": f"{s['name']}（{s['track_name']}）",
            "kind": "子学说",
            "href": "doctrines.html#doctrine-explorer",
            "sub": f"{s['available_text']}｜精通：{s['mastery_summary']}",
            "kw": f"{s['id']} {s['name']} {s['track_name']} {s['folder']} {s['available_text']}",
        })
    guide_map = {
        "ENG_HIS": "runs-01-10.html#run-5",
        "BEL_DEM": "runs-01-10.html#run-6",
        "RAJ_MUG": "runs-01-10.html#run-7",
        "AST_ANZ": "runs-01-10.html#run-8",
        "PHI_SPA": "runs-01-10.html#run-9",
        "CHI_FAS": "runs-01-10.html#run-10",
    }
    for r in runs:
        ach_names = "、".join(a["name"] for a in r["ach_details"])
        href = guide_map.get(r["id"], "achievements.html")
        search_index.append({
            "title": f"#{r['seq']} {r['country']}（{r['tag']}）· {r['route']}",
            "kind": "成就档",
            "href": href,
            "sub": ach_names,
            "kw": f"{r['country']} {r['tag']} {r['route']} {ach_names}",
        })

    (ASSETS / "search-index.js").write_text(
        "window.__HOI4_SEARCH__ = " + json.dumps(search_index, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"Built 9 HTML pages + {len(search_index)} search entries into {DOCS}")


if __name__ == "__main__":
    main()
