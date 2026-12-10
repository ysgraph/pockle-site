#!/usr/bin/env python3
"""Pockle 公開サイトの生成スクリプト。

src/privacy.md と src/terms.md（Linear の確定版をそのまま写したもの）から
privacy.html と terms.html を作る。トップ（index.html）もここで作る。

使い方: python3 tools/build.py
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TESTFLIGHT_URL = "https://testflight.apple.com/join/XUrU1RTF"
FORM_URL = "https://forms.gle/5ViDQfub4FSLUNSE6"
FONTS_URL = (
    "https://fonts.googleapis.com/css2?"
    "family=Noto+Sans+JP:wght@400;500;700&family=Poppins:wght@400;500;600;700&display=swap"
)
ASSET_VERSION = "2"

# ---------------------------------------------------------------- inline

LINK_RE = re.compile(r"\[([^\]]+)\]\(<([^>]+)>\)")
STRONG_RE = re.compile(r"\*\*(.+?)\*\*")


def inline(text: str) -> str:
    """Markdown の行内記法（リンク・強調）を HTML にする。"""
    out = []
    pos = 0
    for m in LINK_RE.finditer(text):
        out.append(_strong(html.escape(text[pos:m.start()], quote=False)))
        label = _strong(html.escape(m.group(1), quote=False))
        href = html.escape(m.group(2), quote=True)
        out.append(f'<a href="{href}">{label}</a>')
        pos = m.end()
    out.append(_strong(html.escape(text[pos:], quote=False)))
    return "".join(out)


def _strong(escaped: str) -> str:
    return STRONG_RE.sub(r"<strong>\1</strong>", escaped)


def plain(text: str) -> str:
    """行内記法を外した素の文字列（目次・meta 用）。"""
    text = LINK_RE.sub(r"\1", text)
    return STRONG_RE.sub(r"\1", text)


# ---------------------------------------------------------------- blocks


def parse_blocks(lines: list[str]) -> list[dict]:
    """本文を段落・箇条書き・番号つきリスト・表・小見出しに分ける。"""
    blocks: list[dict] = []
    i = 0
    n = len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("### "):
            blocks.append({"type": "h3", "text": line[4:].strip()})
            i += 1
        elif line.startswith("* "):
            items = []
            while i < n and lines[i].startswith("* "):
                items.append(lines[i][2:].strip())
                i += 1
            blocks.append({"type": "ul", "items": items})
        elif re.match(r"^\d+\. ", line):
            items = []
            while i < n and (re.match(r"^\d+\. ", lines[i]) or lines[i].startswith("   * ")):
                if lines[i].startswith("   * "):
                    items[-1]["sub"].append(lines[i][5:].strip())
                else:
                    num, body = lines[i].split(". ", 1)
                    items.append({"num": int(num), "text": body.strip(), "sub": []})
                i += 1
            blocks.append({"type": "ol", "items": items})
        elif line.startswith("|"):
            rows = []
            while i < n and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells):
                    rows.append(cells)
                i += 1
            blocks.append({"type": "table", "head": rows[0], "rows": rows[1:]})
        else:
            blocks.append({"type": "p", "text": line.strip()})
            i += 1
    return blocks


def render_blocks(blocks: list[dict], table_cols: list[list[str]]) -> str:
    out = []
    table_index = 0
    for b in blocks:
        t = b["type"]
        if t == "h3":
            out.append(f'<h3 class="doc-h3">{inline(b["text"])}</h3>')
        elif t == "p":
            out.append(f'<p class="doc-p">{inline(b["text"])}</p>')
        elif t == "ul":
            out.append(render_ul(b["items"]))
        elif t == "ol":
            lis = []
            for it in b["items"]:
                body = f'<p class="doc-p">{inline(it["text"])}</p>'
                if it["sub"]:
                    body += render_ul(it["sub"], nested=True)
                lis.append(
                    f'<li class="doc-ol__item"><span class="doc-ol__num" aria-hidden="true">{it["num"]}.</span>'
                    f'<div class="doc-ol__body">{body}</div></li>'
                )
            out.append('<ol class="doc-ol">' + "".join(lis) + "</ol>")
        elif t == "table":
            cols = table_cols[table_index] if table_index < len(table_cols) else []
            table_index += 1
            out.append(render_table(b["head"], b["rows"], cols))
    return "\n".join(out)


def render_ul(items: list[str], nested: bool = False) -> str:
    cls = "doc-ul doc-ul--nested" if nested else "doc-ul"
    lis = "".join(f'<li class="doc-ul__item">{inline(x)}</li>' for x in items)
    return f'<ul class="{cls}">{lis}</ul>'


def render_table(head: list[str], rows: list[list[str]], cols: list[str]) -> str:
    colgroup = ""
    if cols:
        colgroup = "<colgroup>" + "".join(
            f'<col style="width:{w}">' if w else "<col>" for w in cols
        ) + "</colgroup>"
    ths = "".join(f'<th scope="col">{inline(h)}</th>' for h in head)
    trs = []
    for r in rows:
        tds = []
        for ci, c in enumerate(r):
            label = html.escape(plain(head[ci]), quote=True)
            tag = "th" if ci == 0 else "td"
            scope = ' scope="row"' if ci == 0 else ""
            tds.append(f'<{tag}{scope} data-label="{label}">{inline(c)}</{tag}>')
        trs.append("<tr>" + "".join(tds) + "</tr>")
    return (
        '<div class="doc-table"><table>'
        + colgroup
        + f"<thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table></div>"
    )


# ---------------------------------------------------------------- document


def parse_doc(md: str) -> dict:
    lines = md.splitlines()
    assert lines[0].startswith("# "), "1行目はタイトル"
    title = lines[0][2:].strip()
    rest = lines[1:]
    # リード（タイトル直後の段落）と制定日
    idx = 0
    paras = []
    while idx < len(rest) and not rest[idx].startswith("## "):
        if rest[idx].strip():
            paras.append(rest[idx].strip())
        idx += 1
    lead = [p for p in paras if not p.startswith("制定日：")]
    date = [p for p in paras if p.startswith("制定日：")]
    assert len(lead) == 1 and len(date) == 1, (lead, date)
    sections = []
    cur = None
    for line in rest[idx:]:
        if line.startswith("## "):
            cur = {"title": line[3:].strip(), "lines": []}
            sections.append(cur)
        else:
            cur["lines"].append(line)
    return {"title": title, "lead": lead[0], "date": date[0], "sections": sections}


ARTICLE_RE = re.compile(r"^(第\d+条)　(.+)$")


def render_legal(kind: str, md: str, table_cols: list[list[str]]) -> str:
    doc = parse_doc(md)
    toc_items = []
    sections_html = []
    for i, sec in enumerate(doc["sections"], start=1):
        sid = f"s{i}"
        m = ARTICLE_RE.match(sec["title"])
        if m:
            label, title = m.group(1), m.group(2)
            toc_items.append(
                f'<li><a class="toc__link" href="#{sid}"><span class="toc__num">{label}</span>'
                f'<span class="toc__text">{html.escape(title)}</span></a></li>'
            )
            h2 = (
                f'<h2 class="doc-h2"><span class="doc-h2__label">{label}</span>'
                f'<span class="visually-hidden">　</span>'
                f'<span class="doc-h2__title">{html.escape(title)}</span></h2>'
            )
        else:
            toc_items.append(
                f'<li><a class="toc__link" href="#{sid}"><span class="toc__text">'
                f'{html.escape(plain(sec["title"]))}</span></a></li>'
            )
            h2 = f'<h2 class="doc-h2"><span class="doc-h2__title">{inline(sec["title"])}</span></h2>'
        blocks = parse_blocks(sec["lines"])
        body = render_blocks(blocks, table_cols if kind == "privacy" else [])
        # 表は節ごとに1つずつ出てくるので、使った分を先頭から外す
        if kind == "privacy":
            used = sum(1 for b in blocks if b["type"] == "table")
            table_cols = table_cols[used:]
        sections_html.append(
            f'<section class="doc-section" id="{sid}">\n{h2}\n{body}\n</section>'
        )

    toc_cls = "toc toc--articles" if kind == "terms" else "toc"
    main = f"""
<main class="legal">
  <div class="legal-hero container">
    <h1 class="legal-hero__title">{html.escape(doc["title"])}</h1>
    <p class="legal-hero__lead">{inline(doc["lead"])}</p>
    <p class="legal-hero__date">{html.escape(doc["date"])}</p>
  </div>
  <div class="legal-body container">
    <nav class="{toc_cls}" aria-label="目次">
      <p class="toc__head">目次</p>
      <ol class="toc__list">
        {"".join(toc_items)}
      </ol>
    </nav>
    <div class="doc">
{chr(10).join(sections_html)}
    </div>
  </div>
</main>"""
    kakera = KAKERA_LEGAL[kind]
    return page(
        title=f'{doc["title"]}｜Pockle',
        description=plain(doc["lead"]),
        body_class=f"page page--legal page--{kind}",
        kakera=kakera,
        main=main,
        script=True,
        current=kind,
    )


# ---------------------------------------------------------------- chrome

KAKERA_LEGAL = {
    "privacy": """<div class="kakera-layer" aria-hidden="true">
    <div class="kakera kakera--legal-lime"><img src="/assets/kakera-lime.svg" alt="" width="654" height="657"></div>
  </div>""",
    "terms": """<div class="kakera-layer" aria-hidden="true">
    <div class="kakera kakera--legal-magenta"><img src="/assets/kakera-magenta.svg" alt="" width="694" height="736"></div>
  </div>""",
}


def header(current: str | None) -> str:
    def link(href: str, label: str, key: str) -> str:
        aria = ' aria-current="page"' if current == key else ""
        return f'<a class="site-header__link" href="{href}"{aria}>{label}</a>'

    return f"""<header class="site-header">
    <a class="site-header__logo" href="/" aria-label="Pockle トップ"><img src="/assets/logo.svg" alt="Pockle" width="136" height="33"></a>
    <nav class="site-header__nav" aria-label="メニュー">
      {link("/privacy", "プライバシーポリシー", "privacy")}
      {link("/terms", "利用規約", "terms")}
      <a class="pill pill--s" href="{TESTFLIGHT_URL}">β版をダウンロード</a>
    </nav>
  </header>"""


def footer() -> str:
    return f"""<footer class="site-footer">
    <div class="site-footer__inner">
      <div class="site-footer__top">
        <a class="site-footer__logo" href="/" aria-label="Pockle トップ"><img src="/assets/logo-inverse.svg" alt="Pockle" width="136" height="33"></a>
        <nav class="site-footer__nav" aria-label="フッター">
          <a class="site-footer__link" href="/privacy">プライバシーポリシー</a>
          <a class="site-footer__link" href="/terms">利用規約</a>
          <a class="site-footer__link" href="{FORM_URL}">ご意見・ご要望</a>
        </nav>
      </div>
      <p class="site-footer__copy">© 2026 Pockle</p>
    </div>
    <span class="site-footer__end" aria-hidden="true"></span>
  </footer>"""


def page(*, title, description, body_class, kakera, main, script, current) -> str:
    js = f'\n  <script src="/assets/site.js?v={ASSET_VERSION}" defer></script>'
    if script:
        js += f'\n  <script src="/assets/toc.js?v={ASSET_VERSION}" defer></script>'
    return f"""<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}">
  <meta name="theme-color" content="#e2eaf5">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="{FONTS_URL}">
  <link rel="stylesheet" href="/assets/site.css?v={ASSET_VERSION}">{js}
</head>
<body class="{body_class}">
  {kakera}
  {header(current)}
{main}
  {footer()}
  <div class="edge-fill" aria-hidden="true"></div>
</body>
</html>
"""


def render_top() -> str:
    main = f"""
<main class="top-hero">
  <h1 class="top-hero__logo"><img src="/assets/logo.svg" alt="Pockle" width="136" height="33"></h1>
  <p class="top-hero__lead">iPhoneの写真から、<br class="sp-only">大切な人との思い出をコレクションしたり<br>作品を作ったりできるアプリです。</p>
  <div class="top-hero__cta">
    <a class="pill pill--l" href="{TESTFLIGHT_URL}">β版をダウンロード</a>
    <p class="top-hero__note">無料・iPhone・iOS 27以降・日本語</p>
  </div>
  <ul class="top-links">
    <li><a class="top-link" href="/privacy"><span class="top-link__text">プライバシーポリシー</span><img class="top-link__arrow" src="/assets/arrow-circle.svg" alt="" width="44" height="44"></a></li>
    <li><a class="top-link" href="/terms"><span class="top-link__text">利用規約</span><img class="top-link__arrow" src="/assets/arrow-circle.svg" alt="" width="44" height="44"></a></li>
  </ul>
</main>"""
    kakera = """<div class="kakera-layer" aria-hidden="true">
    <div class="kakera kakera--orange"><div class="kakera__drift"><img src="/assets/kakera-orange.svg" alt="" width="722" height="577"></div></div>
    <div class="kakera kakera--lime"><div class="kakera__drift"><img src="/assets/kakera-lime.svg" alt="" width="654" height="657"></div></div>
    <div class="kakera kakera--magenta"><div class="kakera__drift"><img src="/assets/kakera-magenta.svg" alt="" width="694" height="736"></div></div>
  </div>"""
    return page(
        title="Pockle（ポックル）",
        description="iPhoneの写真から、大切な人との思い出をコレクションしたり作品を作ったりできるアプリです。",
        body_class="page page--top",
        kakera=kakera,
        main=main,
        script=False,
        current=None,
    )


def main() -> None:
    privacy_md = (ROOT / "src/privacy.md").read_text(encoding="utf-8")
    terms_md = (ROOT / "src/terms.md").read_text(encoding="utf-8")
    # 表の列幅（PC）。最後の列は残りの幅。
    privacy_cols = [["272px", "128px", ""], ["200px", "300px", ""]]
    (ROOT / "privacy.html").write_text(render_legal("privacy", privacy_md, privacy_cols), encoding="utf-8")
    (ROOT / "terms.html").write_text(render_legal("terms", terms_md, []), encoding="utf-8")
    (ROOT / "index.html").write_text(render_top(), encoding="utf-8")
    print("built: index.html privacy.html terms.html")


if __name__ == "__main__":
    main()
