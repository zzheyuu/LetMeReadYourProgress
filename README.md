# Claude Code skills: md-html-view + technical-writeup

Two composable Claude Code skills for turning complex Markdown deliverables into
a **dual interface**: a canonical `.md` plus a human-friendly `.html`.

| Skill | Role | What it does |
|---|---|---|
| **md-html-view** | rendering | Renders any `.md` → a self-contained `.html` with a dark-mode toggle, KaTeX math, copy-LaTeX buttons, a sticky scrollspy TOC, and zebra tables. CSS is inlined, so each HTML is portable. |
| **technical-writeup** | authoring | A structure for findings / derivations / design / handoff docs a reader must follow cold: TL;DR card → symbol glossary → background/method/result step cards → decision cards (D-numbers) → round-evolution tags. The cards it uses are styled by `md-html-view`, so the two compose. |

## Requirements

- `python3` (standard library only — no `pip install` needed) for the renderer.
- A browser with internet access (the HTML loads marked.js + KaTeX from CDN;
  offline, the page falls back to showing the raw Markdown source).

## Install

Drop both folders into your user-level skills directory:

```bash
cp -R md-html-view technical-writeup ~/.claude/skills/
```

That's it — Claude Code discovers user-level skills in `~/.claude/skills/`
automatically. They become available in **every** project on the machine.

> If you manage skills with a tool like `cc-switch` that keeps the canonical
> store elsewhere and symlinks into `~/.claude/skills/`, put the real folders in
> that store and symlink instead — but plain folders in `~/.claude/skills/`
> work out of the box.

## Use

The skills auto-trigger when you produce/update a complex Markdown doc, or you
can invoke them explicitly. To render by hand:

```bash
# one file
python3 ~/.claude/skills/md-html-view/render_md.py path/to/file.md

# every *.md in a directory
python3 ~/.claude/skills/md-html-view/render_md.py somedir/

# every *.md in the current directory
python3 ~/.claude/skills/md-html-view/render_md.py
```

Each call writes `<name>.html` next to `<name>.md`.

## Workflow contract

1. The `.md` is canonical — you edit it. The `.html` is regenerated, never hand-edited.
2. Re-run the renderer after every `.md` edit (the HTML does not auto-sync).
3. Put math in `$...$` / `$$...$$` (not fenced code) so it renders via KaTeX and
   copies back as clean LaTeX. In Markdown tables, escape literal pipes in math as `\|`.

## Optional: make it the default for complex docs

Add a short policy to your global `~/.claude/CLAUDE.md` so Claude reaches for the
dual interface automatically:

```markdown
When producing or substantially updating a complex Markdown document (design
notes, findings, audits, plans, long write-ups — especially with math), also
generate a companion .html with the md-html-view skill, and for cold-read docs
apply the technical-writeup structure. Skip for trivial/short Markdown.
```
