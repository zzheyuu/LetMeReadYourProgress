#!/usr/bin/env python3
"""render_md.py — turn Markdown into a self-contained, human-friendly HTML view.

Part of the `md-html-view` skill. Produces a `.html` next to each `.md` so a
complex Markdown deliverable has two interfaces:
  - the .md  : canonical, diff-friendly, agent-readable
  - the .html: dark-mode toggle, KaTeX math, copy-LaTeX buttons, sticky TOC,
               zebra tables — for fast human review in a browser.

Each generated HTML is SELF-CONTAINED (CSS inlined). The only runtime
dependencies are the marked.js + KaTeX CDNs; offline, the page falls back to
showing the raw Markdown source.

Usage:
    python3 render_md.py FILE.md [FILE2.md ...]   # render specific files
    python3 render_md.py DIR/                      # render every *.md in DIR
    python3 render_md.py                           # render every *.md in CWD

Re-run after editing any .md to re-sync its .html. No external Python deps.
"""

import sys
import re
import datetime
from pathlib import Path

# ───────────────────────────── inlined stylesheet ─────────────────────────────
CSS = r"""
:root {
  --fg:#1f2328; --muted:#57606a; --bg:#fff; --line:#d0d7de;
  --accent:#0969da; --accent-soft:#ddf4ff;
  --pass:#1a7f37; --pass-soft:#dafbe1;
  --fail:#cf222e; --fail-soft:#ffebe9;
  --warn:#9a6700; --warn-soft:#fff8c5;
  --code-bg:#f6f8fa; --code-fg:#24292f;
  --row-zebra:#fafbfc; --sidebar-bg:#fafbfc;
}
:root[data-theme="dark"] {
  --fg:#e6edf3; --muted:#8b949e; --bg:#0d1117; --line:#30363d;
  --accent:#58a6ff; --accent-soft:rgba(56,139,253,0.15);
  --pass:#3fb950; --pass-soft:rgba(46,160,67,0.18);
  --fail:#f85149; --fail-soft:rgba(248,81,73,0.18);
  --warn:#d29922; --warn-soft:rgba(187,128,9,0.20);
  --code-bg:#161b22; --code-fg:#c9d1d9;
  --row-zebra:#161b22; --sidebar-bg:#161b22;
}
html { color-scheme: light dark; transition: background-color .15s ease, color .15s ease; }
body {
  font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue",
              "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;
  color:var(--fg); background:var(--bg); margin:0; line-height:1.65; font-size:15px;
}
.layout { display:grid; grid-template-columns:240px minmax(0,1fr); gap:32px;
          max-width:1240px; margin:0 auto; padding:32px 24px 80px; }
@media (max-width:820px) {
  .layout { grid-template-columns:1fr; }
  .toc-sidebar { position:static; max-height:none; }
}
.toc-sidebar { position:sticky; top:16px; max-height:calc(100vh - 32px); overflow:auto;
  background:var(--sidebar-bg); border:1px solid var(--line); border-radius:10px;
  padding:14px 16px 16px; font-size:13px; }
.toc-sidebar h3 { margin:0 0 8px; font-size:11px; font-weight:600; color:var(--muted);
  text-transform:uppercase; letter-spacing:.05em; }
.toc-sidebar ol, .toc-sidebar ul { margin:0; padding-left:18px; }
.toc-sidebar li { margin:3px 0; line-height:1.45; }
.toc-sidebar a { color:var(--accent); text-decoration:none; }
.toc-sidebar a:hover { text-decoration:underline; }
.toc-sidebar a.active { font-weight:600; }
main { min-width:0; }
h1 { font-size:28px; line-height:1.25; margin:0 0 12px; letter-spacing:-.01em; }
h2 { font-size:21px; margin:42px 0 12px; padding-bottom:6px; border-bottom:1px solid var(--line);
     letter-spacing:-.01em; }
h3 { font-size:16px; margin:22px 0 8px; }
h4 { font-size:13px; margin:14px 0 4px; color:var(--muted); text-transform:uppercase; letter-spacing:.04em; }
p, ul, ol { margin:8px 0; }
ul, ol { padding-left:22px; }
li { margin:4px 0; }
a { color:var(--accent); }
code, kbd { font-family:"SF Mono","JetBrains Mono",Menlo,Consolas,monospace; font-size:13px;
  background:var(--code-bg); color:var(--code-fg); padding:1px 5px; border-radius:4px; }
pre { background:var(--code-bg); border:1px solid var(--line); border-radius:8px; padding:14px 16px;
  overflow:auto; font-family:"SF Mono",Menlo,Consolas,monospace; font-size:12.5px; line-height:1.55; margin:10px 0; }
pre code { background:none; padding:0; font-size:inherit; }
blockquote { margin:12px 0; padding:8px 16px; border-left:4px solid var(--line); color:var(--muted);
  background:var(--row-zebra); border-radius:0 8px 8px 0; }
blockquote > :first-child { margin-top:0; } blockquote > :last-child { margin-bottom:0; }
table { width:100%; border-collapse:collapse; margin:12px 0; font-size:13.5px;
  border:1px solid var(--line); border-radius:8px; overflow:hidden; }
th, td { padding:8px 12px; border-bottom:1px solid var(--line); text-align:left; vertical-align:top; }
th { background:var(--code-bg); font-weight:600; font-size:12.5px; color:var(--muted);
  text-transform:uppercase; letter-spacing:.03em; }
tbody tr:last-child td { border-bottom:none; }
tbody tr:nth-child(2n) { background:var(--row-zebra); }
td.num, th.num { text-align:right; font-variant-numeric:tabular-nums; }
.hl, tbody tr.hl, tbody tr.hl:nth-child(2n) { background:var(--warn-soft); }
tbody tr.hl td { background:var(--warn-soft); }
.pill { display:inline-block; padding:2px 9px; border-radius:999px; font-size:11px; font-weight:600; letter-spacing:.04em; }
.pill.pass { background:var(--pass-soft); color:var(--pass); }
.pill.fail { background:var(--fail-soft); color:var(--fail); }
.pill.warn { background:var(--warn-soft); color:var(--warn); }
.pill.info { background:var(--accent-soft); color:var(--accent); }
.callout { border-left:4px solid var(--accent); background:var(--accent-soft); padding:12px 16px;
  margin:12px 0; border-radius:0 8px 8px 0; }
.callout.warn { border-color:var(--warn); background:var(--warn-soft); }
.callout.pass { border-color:var(--pass); background:var(--pass-soft); }
.callout.fail { border-color:var(--fail); background:var(--fail-soft); }
.callout > :first-child { margin-top:0; } .callout > :last-child { margin-bottom:0; }
.banner { background:var(--code-bg); border:1px solid var(--line); color:var(--muted);
  padding:10px 14px; border-radius:8px; font-size:12.5px; margin-bottom:20px; }
.banner b { color:var(--fg); } .banner a { color:var(--accent); }
footer { margin-top:48px; padding-top:16px; border-top:1px solid var(--line); color:var(--muted); font-size:12px; }
/* TL;DR hero card */
.tldr { background:var(--accent-soft); border:1px solid var(--line); border-radius:12px; padding:18px 24px; margin:20px 0; }
.tldr > :first-child { margin-top:0; } .tldr > :last-child { margin-bottom:0; }
/* Step cards for 背景/做法/结果 (background/method/result) derivations */
.step { border:1px solid var(--line); border-radius:12px; margin:20px 0; overflow:hidden; background:var(--bg); }
.step-head { background:var(--code-bg); padding:12px 18px; border-bottom:1px solid var(--line); display:flex; align-items:center; gap:12px; }
.step-num { display:inline-flex; align-items:center; justify-content:center; min-width:36px; height:24px; padding:0 8px;
  border-radius:12px; background:var(--accent); color:#fff; font-family:"SF Mono",Menlo,Consolas,monospace; font-weight:700; font-size:12px; }
.step-title { font-weight:600; font-size:15px; flex:1; }
.step-body { padding:16px 20px; }
.step-body > :first-child { margin-top:0; } .step-body > :last-child { margin-bottom:0; }
/* Background/method/result definition list (compact alternative to step cards) */
dl.ba { display:grid; grid-template-columns:64px 1fr; gap:10px 18px; margin:10px 0; font-size:14px; align-items:start; }
dl.ba dt { color:var(--muted); font-weight:600; font-size:11px; letter-spacing:.04em; padding-top:2px; text-transform:uppercase; }
dl.ba dd { margin:0; }
/* Decision cards (D-number returned to caller / open decisions) */
.dcard { border:1px solid var(--line); border-radius:12px; margin:16px 0; overflow:hidden; background:var(--bg); }
.dhead { background:var(--code-bg); padding:10px 16px; border-bottom:1px solid var(--line); display:flex; align-items:center; gap:10px; }
.dhead .did { font-family:"SF Mono",Menlo,Consolas,monospace; font-weight:700; color:var(--accent); font-size:14px;
  letter-spacing:.04em; background:var(--bg); padding:2px 8px; border-radius:6px; border:1px solid var(--line); }
.dhead .dtitle { font-weight:600; font-size:14px; flex:1; }
.dbody { padding:14px 18px; }
.dbody > :first-child { margin-top:0; } .dbody > :last-child { margin-bottom:0; }
/* Round-evolution tag (mark what changed across iterations) */
.round-tag { display:inline-block; font-size:10px; font-weight:600; background:var(--code-bg); color:var(--muted);
  border:1px solid var(--line); padding:1px 6px; border-radius:10px; letter-spacing:.04em; vertical-align:middle; margin-left:6px; }
/* copy-LaTeX buttons */
.katex-display { position:relative; }
.katex-display:hover .katex-copy-btn { opacity:1; }
.katex-copy-btn { position:absolute; top:4px; right:4px;
  font-family:"SF Mono",Menlo,Consolas,monospace; font-size:10.5px; padding:2px 8px;
  background:var(--code-bg); color:var(--muted); border:1px solid var(--line); border-radius:5px;
  cursor:pointer; opacity:0; transition:opacity .15s ease, color .15s ease, background .15s ease; }
.katex-copy-btn:hover { color:var(--accent); }
.katex-copy-btn.copied { color:var(--pass); background:var(--pass-soft); opacity:1; }
.katex-copy-btn.failed { color:var(--fail); background:var(--fail-soft); opacity:1; }
@media (hover:none) { .katex-copy-btn { opacity:.6; } }
@media print { .katex-copy-btn, .theme-toggle { display:none; } }
.katex { cursor:pointer; }
.katex.copied { background:var(--pass-soft); border-radius:3px; transition:background .4s ease; }
.katex.failed { background:var(--fail-soft); border-radius:3px; transition:background .4s ease; }
.katex-display .katex { cursor:default; }
.katex-display .katex.copied, .katex-display .katex.failed { background:transparent; }
/* theme toggle */
.theme-toggle { position:fixed; top:14px; right:14px; z-index:1000; width:34px; height:34px;
  border-radius:50%; border:1px solid var(--line); background:var(--bg); color:var(--fg);
  cursor:pointer; font-size:15px; line-height:1; display:flex; align-items:center; justify-content:center;
  box-shadow:0 1px 3px rgba(0,0,0,.08); transition:background .15s ease, border-color .15s ease; }
.theme-toggle:hover { background:var(--code-bg); }
.theme-toggle:focus { outline:2px solid var(--accent); outline-offset:2px; }
"""

# ───────────────────────────── HTML template ─────────────────────────────
# {{ }} are literal braces for str.format; single { } are fields.
TEMPLATE = """<!doctype html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet"
      href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css"
      crossorigin="anonymous">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js" crossorigin="anonymous"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/contrib/auto-render.min.js" crossorigin="anonymous"></script>
<script src="https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js"></script>
<style>{css}</style>
<script>
// Apply saved or system-preferred theme BEFORE first paint to avoid flash.
(function() {{
  try {{
    var saved = localStorage.getItem('mdview-theme');
    var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    document.documentElement.setAttribute('data-theme', saved || (prefersDark ? 'dark' : 'light'));
  }} catch (e) {{}}
}})();
</script>
</head>
<body>
<button type="button" id="theme-toggle" class="theme-toggle" aria-label="Toggle dark mode" title="Toggle dark mode">◐</button>
<div class="layout">
<aside class="toc-sidebar" id="toc-sidebar">
  <h3>Contents</h3>
  <ol id="toc-list"></ol>
  {siblings_block}
</aside>
<main>
<div class="banner">
  <b>{filename}.html</b> · 渲染自 <code>{filename}.md</code> · 生成于 {gen_date}<br>
  改 MD 后重跑渲染脚本同步.
</div>
<div id="content"></div>
</main>
</div>

<script id="md-source" type="text/markdown">{md_safe}</script>
<script>
(function() {{
  var raw = document.getElementById('md-source').textContent;
  // reverse the embed-time escape of the close-tag (split avoids the literal here)
  var md = raw.split('<' + '\\\\/script>').join('<' + '/script>');

  marked.use({{ gfm: true, breaks: false, pedantic: false }});
  var renderer = new marked.Renderer();
  var used = {{}};
  function slug(s) {{
    var b = s.toLowerCase()
      .replace(/[^\\w\\u4e00-\\u9fa5\\s-]/g, '')
      .replace(/\\s+/g, '-').replace(/-+/g, '-').replace(/^-|-$/g, '');
    if (used[b] === undefined) {{ used[b] = 0; return b; }}
    used[b] += 1; return b + '-' + used[b];
  }}
  renderer.heading = function(text, level, rawText) {{
    var id = slug(rawText);
    return '<h' + level + ' id="' + id + '">' + text + '</h' + level + '>';
  }};
  marked.use({{ renderer: renderer }});
  var content = document.getElementById('content');
  content.innerHTML = marked.parse(md);

  // Build TOC from h2 / h3
  var tocList = document.getElementById('toc-list');
  var hs = content.querySelectorAll('h2, h3');
  var curLi = null, curSub = null;
  hs.forEach(function(h) {{
    var a = document.createElement('a'); a.href = '#' + h.id; a.textContent = h.textContent;
    var li = document.createElement('li'); li.appendChild(a);
    if (h.tagName === 'H2') {{ tocList.appendChild(li); curLi = li; curSub = null; }}
    else if (curLi) {{
      if (!curSub) {{ curSub = document.createElement('ol'); curSub.style.fontSize = '12px';
        curSub.style.color = 'var(--muted)'; curSub.style.marginTop = '2px'; curLi.appendChild(curSub); }}
      curSub.appendChild(li);
    }}
  }});

  // Copy-LaTeX helpers
  function flash(host, klass) {{
    host.classList.add(klass);
    var isBtn = host.classList.contains('katex-copy-btn'), prev = host.textContent;
    if (isBtn) host.textContent = (klass === 'copied' ? 'Copied!' : 'Failed');
    setTimeout(function() {{ host.classList.remove(klass); if (isBtn) host.textContent = prev; }}, 1100);
  }}
  function legacyCopy(text, host) {{
    var ta = document.createElement('textarea'); ta.value = text;
    ta.style.position = 'fixed'; ta.style.left = '-9999px';
    document.body.appendChild(ta); ta.select();
    try {{ document.execCommand('copy'); flash(host, 'copied'); }} catch (e) {{ flash(host, 'failed'); }}
    document.body.removeChild(ta);
  }}
  function copy(text, host) {{
    if (navigator.clipboard && navigator.clipboard.writeText) {{
      navigator.clipboard.writeText(text).then(function() {{ flash(host, 'copied'); }})
        .catch(function() {{ legacyCopy(text, host); }});
    }} else {{ legacyCopy(text, host); }}
  }}
  function attachCopy() {{
    content.querySelectorAll('.katex-display').forEach(function(disp) {{
      if (disp.querySelector(':scope > .katex-copy-btn')) return;
      var annot = disp.querySelector('annotation[encoding="application/x-tex"]');
      if (!annot) return;
      var src = annot.textContent;
      var btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'katex-copy-btn'; btn.textContent = 'Copy';
      btn.title = 'Copy LaTeX source';
      btn.addEventListener('click', function(e) {{ e.preventDefault(); e.stopPropagation(); copy(src, btn); }});
      disp.appendChild(btn);
    }});
    content.querySelectorAll('.katex').forEach(function(node) {{
      if (node.closest('.katex-display')) return;
      if (node.dataset.copyBound === '1') return;
      node.dataset.copyBound = '1'; node.title = 'Click to copy LaTeX';
      node.addEventListener('click', function() {{
        var annot = node.querySelector('annotation[encoding="application/x-tex"]');
        if (annot) copy(annot.textContent, node);
      }});
    }});
  }}
  window.addEventListener('load', function() {{
    if (typeof renderMathInElement !== 'undefined') {{
      renderMathInElement(content, {{ delimiters: [
        {{ left: '$$', right: '$$', display: true }},
        {{ left: '$',  right: '$',  display: false }}
      ], throwOnError: false }});
    }}
    attachCopy();
  }});

  // Scrollspy
  var tocLinks = tocList.querySelectorAll('a');
  function spy() {{
    var y = window.scrollY + 80, active = null;
    hs.forEach(function(h) {{ if (h.offsetTop <= y) active = h.id; }});
    tocLinks.forEach(function(a) {{
      if (a.getAttribute('href') === '#' + active) a.classList.add('active');
      else a.classList.remove('active');
    }});
  }}
  window.addEventListener('scroll', spy, {{ passive: true }}); spy();

  // Theme toggle
  var toggle = document.getElementById('theme-toggle');
  function syncIcon() {{
    var t = document.documentElement.getAttribute('data-theme');
    toggle.textContent = t === 'dark' ? '☀' : '◐';
    toggle.setAttribute('aria-label', t === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
    toggle.title = toggle.getAttribute('aria-label');
  }}
  syncIcon();
  toggle.addEventListener('click', function() {{
    var cur = document.documentElement.getAttribute('data-theme') || 'light';
    var next = cur === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try {{ localStorage.setItem('mdview-theme', next); }} catch (e) {{}}
    syncIcon();
  }});
  if (window.matchMedia) {{
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    mq.addEventListener && mq.addEventListener('change', function(e) {{
      try {{ if (localStorage.getItem('mdview-theme')) return; }} catch (err) {{}}
      document.documentElement.setAttribute('data-theme', e.matches ? 'dark' : 'light');
      syncIcon();
    }});
  }}
}})();
</script>
</body>
</html>
"""


def infer_title(md_text: str, fallback: str) -> str:
    for line in md_text.splitlines():
        m = re.match(r"^#\s+(.*\S)\s*$", line)
        if m:
            # strip inline markdown emphasis / code for the <title>
            t = re.sub(r"[`*_]", "", m.group(1))
            return t.strip()
    return fallback


def siblings_block(md_path: Path) -> str:
    others = sorted(
        p for p in md_path.parent.glob("*.md")
        if p.name != md_path.name and not p.name.startswith(".")
    )
    if not others:
        return ""
    items = "\n    ".join(
        f'<li style="margin:3px 0; list-style:none;">'
        f'<a href="{p.stem}.html">{p.stem}</a></li>'
        for p in others
    )
    return ('<h3 style="margin-top:18px;">Other docs</h3>\n'
            f'  <ul style="padding-left:0;">\n    {items}\n  </ul>')


def render(md_path: Path) -> Path:
    md = md_path.read_text(encoding="utf-8")
    # Escape close-tag so the embedded <script type=text/markdown> can't end early.
    md_safe = md.replace("</script>", "<\\/script>")
    html = TEMPLATE.format(
        title=infer_title(md, md_path.stem),
        css=CSS,
        filename=md_path.stem,
        gen_date=datetime.date.today().isoformat(),
        siblings_block=siblings_block(md_path),
        md_safe=md_safe,
    )
    out = md_path.with_suffix(".html")
    out.write_text(html, encoding="utf-8")
    return out


def collect_targets(args) -> list:
    if not args:
        return sorted(Path.cwd().glob("*.md"))
    targets = []
    for a in args:
        p = Path(a)
        if p.is_dir():
            targets.extend(sorted(p.glob("*.md")))
        elif p.suffix.lower() == ".md" and p.exists():
            targets.append(p)
        else:
            print(f"skip (not a .md or not found): {a}")
    return targets


def main():
    targets = collect_targets(sys.argv[1:])
    if not targets:
        print("no .md files to render")
        return
    for t in targets:
        out = render(t)
        print(f"generated: {out}")


if __name__ == "__main__":
    main()
