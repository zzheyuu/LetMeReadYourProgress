---
name: md-html-view
description: "Render Markdown into a self-contained, human-friendly HTML view alongside the .md, giving complex deliverables a dual interface (canonical .md + readable .html). The HTML ships with a dark-mode toggle, KaTeX math, copy-LaTeX buttons, a sticky scrollspy TOC, and zebra tables. Use when producing or updating a complex/long Markdown document — reports, design notes, findings, plans, audits, research write-ups — or when the user says \"做成 html\", \"md+html\", \"双接口\", \"render markdown\", \"加深色模式\", \"dual interface\", or asks to view a Markdown file in the browser."
argument-hint: [path/to/file.md ... | directory/]
allowed-tools: Bash(python3:*), Read, Write, Edit, Glob
---

# md-html-view: Markdown → dual .md + .html interface

Produce a browser-friendly `.html` next to every `.md` so a complex Markdown
deliverable has **two interfaces**:

- **`.md`** — canonical source of truth: diff-friendly, agent-readable, the thing you edit.
- **`.html`** — derived presentation layer for fast human review: dark-mode toggle,
  KaTeX math, copy-LaTeX buttons, sticky scrollspy TOC, zebra tables.

The `.md` is always authoritative. The `.html` is regenerated from it — never hand-edit the HTML.

## When to use

Use this skill whenever you produce or substantially update a **complex** Markdown
document and a human will want to read it:

- design notes, project/canonical state docs, research findings, audits, plans
- anything with math (it renders via KaTeX instead of relying on Unicode glyphs)
- anything long enough to benefit from a table of contents

Do **not** bother for trivial/short Markdown (a few lines, a quick list, a commit
message). The dual interface is for documents worth reading in a browser.

## How it works

`render_md.py` (in this skill's directory) wraps each Markdown file in a
**self-contained** HTML shell:

- CSS is **inlined** — each `.html` is portable; no sibling stylesheet needed.
- Math: KaTeX (`$...$` inline, `$$...$$` display), loaded from CDN.
- Copy-LaTeX: every display block gets a hover **Copy** button pulling the LaTeX
  source from KaTeX's annotation node; inline math is click-to-copy.
- Dark mode: top-right ☀/◐ toggle, persisted to `localStorage` (`mdview-theme`),
  honouring `prefers-color-scheme` on first load, set **before first paint** (no flash).
- TOC: sticky sidebar built from H2/H3 with scrollspy; an "Other docs" list links
  sibling `.md` files in the same directory to their `.html`.
- Title: inferred from the first `# H1` in the Markdown (falls back to filename).
- Offline: only external deps are the marked.js + KaTeX CDNs; offline, the page
  shows the raw Markdown source instead of crashing.

The script has **no external Python dependencies** (stdlib only).

## Usage

Resolve the skill directory once, then call the renderer:

```bash
SKILL_DIR="$HOME/.claude/skills/md-html-view"   # symlink; or ~/.cc-switch/skills/md-html-view

# render specific files
python3 "$SKILL_DIR/render_md.py" notes/00_project.md notes/03_pitfalls.md

# render every *.md in a directory
python3 "$SKILL_DIR/render_md.py" notes/

# render every *.md in the current directory
python3 "$SKILL_DIR/render_md.py"
```

Each call writes `<name>.html` next to `<name>.md` and prints the paths.

## Workflow contract (important)

1. Write/edit the **`.md`** as the canonical document. Put math in `$...$` / `$$...$$`
   (not in fenced code blocks) so it renders as math and copies back as clean LaTeX.
2. Run `render_md.py` on the changed file(s) to (re)generate the `.html`.
3. **Re-run after every `.md` edit** — the HTML does not auto-sync.
4. Never hand-edit the generated `.html`. If the styling/behaviour needs to change,
   edit `render_md.py` (the `CSS` constant or the `TEMPLATE`) and re-render.

## Writing math so it renders + copies well

- Inline: `$\sigma_v = \sqrt{V}$`
- Display: `$$\Sigma_{k|k} = (I - KH)\,\Sigma_{k|k-1}\,(I-KH)^\top + K R K^\top$$`
- Inside Markdown **tables**, escape literal pipes in math as `\|` (e.g. `$\|\Phi^{-1}(\alpha)\|$`)
  so the table column parser isn't broken.
- Matrices/cases use standard LaTeX (`\begin{bmatrix}`, `\begin{cases}`); KaTeX supports them.

## Optional rich markup

The inlined CSS also styles a few helper classes if you write raw HTML in the Markdown:

- `<span class="pill pass">DONE</span>` (also `info` / `warn` / `fail`)
- `<div class="callout warn"> … </div>` (also `pass` / `fail` / default info)
- table rows with `class="hl"` to highlight a punchline row

These are optional; plain Markdown renders fine without them.
