---
name: technical-writeup
description: "Structure a technical findings / derivation / design / handoff document so a reader (human or another agent) can pick it up COLD. Provides a document skeleton plus five reusable patterns — TL;DR card, symbol glossary, background/method/result (背景/做法/结果) step cards, decision cards (D-numbers), and round-evolution tags — each with the exact HTML markup that the md-html-view renderer styles. Use when writing or revising findings.md, a derivation, a design note, an audit, a subtask deliverable, a handoff doc, or any reasoning a stranger must follow; or when the user says \"写findings\", \"技术报告\", \"推导文档\", \"结构化写\", \"背景做法结果\", \"符号表\", \"decision card\", \"卡片\", \"handoff doc\"."
argument-hint: [topic-or-path]
allowed-tools: Read, Write, Edit, Bash(python3:*), Glob
---

# technical-writeup: structure a doc a stranger can read cold

These conventions were distilled from a subtask agent's findings doc and the
meta-lessons it recorded after several review rounds. The throughline: **a
reader who has zero prior context must be able to follow your reasoning.** Every
pattern below removes one specific way a cold reader gets lost.

This skill is about **content structure**. Rendering is handled by the
`md-html-view` skill, whose CSS already styles every class used here. Write the
canonical `.md`, then render it:

```bash
python3 "$HOME/.claude/skills/md-html-view/render_md.py" path/to/doc.md
```

## When to reach for this (and when not)

**Use it** for documents where reasoning must survive a cold read:
- subtask / agent **handoff** docs (findings, briefs)
- **derivations** (a chain of math steps someone will check)
- **design notes / audits** where decisions must be traceable
- anything that will **evolve over rounds** (review → revise → re-review)

**Skip it** for: short status updates, commit messages, quick lists, a single
answer. The structure pays off only when the document is long enough that a
reader would otherwise get lost — don't ceremony-wrap a three-line note.

## Document skeleton

Order matters — a cold reader meets the payload first, the evidence later:

1. **TL;DR** — 3-5 lines: what was done, what's recommended, what still needs a decision.
2. **Symbol glossary** — every symbol used anywhere in the doc, defined once.
3. **Body** — derivations / methods / results, each as a background/method/result unit.
4. **Decisions** — the D-numbered choices returned to the caller.
5. **Meta** (optional) — what changed across rounds, lessons, open threads.

The five patterns below populate this skeleton.

---

## Pattern 1 — TL;DR card

**Scenario:** the reader should grasp the outcome before any detail. Always first.

```html
<div class="tldr">
<b>TL;DR</b>
<ol>
<li>做了什么（1 句）</li>
<li>推荐什么 / 结论（1 句）</li>
<li>还需要谁拍板什么（1 句）</li>
</ol>
</div>
```

Rule: if the reader reads only this card, they should still know the verdict.

---

## Pattern 2 — Symbol glossary

**Scenario:** the moment a doc uses `σ_v`, `dv_0`, `z_α` without saying what they
are, a cold reader stalls and starts grepping code. A glossary table kills that.

```markdown
## Symbol glossary

| Symbol | Meaning | In code | Type |
|---|---|---|---|
| $\sigma_v$ | LV velocity-estimate std | `sig_v` | scalar |
| $dv_0$ | mean of $\Delta v$ | `dv0` | scalar |
```

Rules:
- **Define every symbol before its first use.** No exceptions — this is the single
  most common cold-read failure.
- Inside Markdown tables, escape literal pipes in math as `\|` (e.g. `$\|\Phi^{-1}(\alpha)\|$`).
- A 20-line table is cheap; making the reader reverse-engineer notation is not.

---

## Pattern 3 — Background / method / result (背景 / 做法 / 结果)

**Scenario:** every derivation or experiment step. State *why this step exists*
before *what you did* before *what came out*. Skipping "background" is why
术语-dense paragraphs read as jargon — the reader doesn't know what problem the
math is solving.

Lightweight form (most cases) — plain bold labels:

```markdown
**背景**: 需要从 LV 位置序列推断速度（速度不可直接观测）。
**做法**: 把 KF 观测矩阵改成 $H = [1\ 0]$，只测位置。
**结果**: $\sigma_v$ posterior 从 $\sigma_p$ 经过程模型涌现，公式 …
```

Rich form (for headline derivations in an HTML-reviewed doc) — a step card:

```html
<div class="step">
<div class="step-head"><span class="step-num">3.2</span><span class="step-title">KF posterior</span></div>
<div class="step-body">
<dl class="ba">
<dt>背景</dt><dd>速度不可直接观测，要从位置推断</dd>
<dt>做法</dt><dd>$H = [1\ 0]$ 的卡尔曼更新（Joseph form）</dd>
<dt>结果</dt><dd>$\Sigma_{k|k}(2,2) = V - C^2/(P+\sigma_p^2)$，$\sigma_p \uparrow \Rightarrow \sigma_v \uparrow$</dd>
</dl>
</div>
</div>
```

Rule: always carry **units and order of magnitude** in the result line — "≈ 0.66
m/s" beats "small".

---

## Pattern 4 — Decision cards (D-numbers)

**Scenario:** a doc that hands work back to a caller (main session, reviewer,
teammate) must make the **decisions they own** impossible to miss. Burying a
decision in prose means it gets skipped. Give each a stable ID.

```html
<div class="dcard">
<div class="dhead"><span class="did">D1</span><span class="dtitle">v5 数据是否必须重跑</span></div>
<div class="dbody">
建议：重跑（旧 baseline 在 propagator 切换后失效）。
理由：σ_s step-30 从 6.67 m → 1.68 m。决定权在 main。
</div>
</div>
```

Rules:
- Number them `D1, D2, …` and **reuse the same ID** when the caller responds.
- Each card states the subtask's **recommendation + reasoning**, but explicitly
  leaves the call to the reader. Don't decide what isn't yours to decide.
- If a side-discussion uncovers a *new* decision, mint a new `D`-number rather
  than letting it dissolve into prose.

---

## Pattern 5 — Round-evolution tags

**Scenario:** the doc is revised after review. A reader (and future-you) needs to
see *what changed and why* — not a silently-edited claim. Silent edits destroy the
reasoning trail; tags preserve it.

```html
今天的结论是 X <span class="round-tag">round-3 修正</span>
```

…paired with a one-line note where the change happened:

```markdown
> round-3 修正: 我之前写 "cruise window dv_0 ≈ ego 速度" 是反的；
> 实际 cruise 段 EV 与 LV 速度匹配，dv_0 ≈ 0。错因：混淆了相对/绝对速度。
```

Rules:
- Never silently overwrite a wrong claim — tag it and say *why* it changed.
- Mark **load-bearing claims** prominently: if "this being wrong breaks the whole
  story", flag it (`⚠ 关键论断`) so the reader double-checks it.

---

## Supporting markup (already styled by md-html-view)

- Status badges: `<span class="pill pass">DONE</span>` (`info` / `warn` / `fail`)
- Boxed asides: `<div class="callout warn"> … </div>` (`pass` / `fail` / default)
- Highlight a punchline table row: `<tr class="hl"> … </tr>`

## Keeping the .md canonical

- Write and edit the `.md`. It is the source of truth and the agent-readable copy.
- Raw HTML (the cards above) passes straight through the Markdown renderer, so
  cards and prose coexist in one `.md`.
- Re-render with `md-html-view` after each edit; never hand-edit the `.html`.
- If a discussion thread grows long, split it into a separate `qna.md` and fold
  only its *conclusions* back into the main doc — keep the main narrative clean.
