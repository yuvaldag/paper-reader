# Paper Reader

Read research papers with Claude as your study partner. A single-file web app plus a folder that
[Claude Code](https://claude.com/claude-code) writes into:

- **Clickable symbols and terms.** Click any symbol (e.g. $\alpha$, $\mathcal{L}$) or technical term to see its
  definition and jump between every place it appears.
- **A study guide** for each paper: background, main contributions (plain words first, technical details
  folded away), a literature comparison (what is better, worse or not comparable), and the theory organized
  by result, with assumptions and guarantees listed. Every claim links to the exact words in the paper.
- **One-sentence TL;DRs** above each paragraph, figures shown as images, collapsible sections.
- **Ask anything, anywhere.** Highlight text in the paper, the guide, a symbol's card or a previous answer and
  ask about it. Answers are saved as threads, with follow-ups and side questions.
- **Claude watches a paper** and answers questions you save in the app within moments, without you
  switching to the chat. Waiting costs no tokens.
- Works with LaTeX source (arXiv) or PDF-only papers. Several papers can be open in separate tabs.

No API key and no server: the app reads and writes a folder on your computer, and Claude Code does the
AI work in that folder, using your Claude subscription.

## Requirements

- **Chrome or Edge** (the app uses the File System Access API to read and write the folder; Firefox and
  Safari don't support it).
- **Claude Code** (the Claude desktop app's Code tab, or the `claude` CLI).
- **Python 3**, for the watcher script (`.watch/watcher.py`).
- Optional: **poppler** (`pdftoppm`, `pdftotext`), so Claude can crop figures out of PDFs
  (`brew install poppler` on macOS).

## Setup

1. Get the files: `git clone https://github.com/yuvaldag/paper-reader.git` (or download the ZIP).
   This folder becomes your paper library.
2. Open `index.html` in Chrome or Edge (double-click it). Click **Choose library folder…** and pick this
   folder; allow access when the browser asks. Next time it's one click: **Open library**.
3. Open Claude Code on the same folder. Claude reads `CLAUDE.md` automatically and knows what to do.
4. Tell Claude `add arXiv 1706.03762` (any arXiv id), or drop a PDF into `inbox/` and say
   `add the PDF in inbox`. The paper appears in the app by itself, followed by its symbol index,
   TL;DRs, figures and study guide.

Without Claude Code you can still try the app: open `index.html`, expand **Quick look without a library**, and drop in a
`.tex` file, an arXiv source archive or a PDF. The app then gives you prompts to paste into any AI chat.

## Claude watches a paper for your questions

A Claude Code session can **watch** a paper: every question, follow-up or revision request you save
in the app for that paper is then answered automatically within moments, without you asking.

- A session that **adds a paper** (from the inbox, arXiv or a PDF) starts watching it by itself.
- To have a session watch another paper, tell it `watch <paper>`. One session can watch several papers.
- **No two sessions watch the same paper.** Each paper has a lock (`.watch/locks/<paper>.json`). A second
  session asked to watch it says it's already watched. If the watching session is closed, another
  one can take the paper over. Say `take over watching <paper>` to force it.
- The app shows **● Claude is watching this paper** (green) at the top of a paper, and "watched by
  Claude" on its card in the library.
- Waiting costs no tokens. A tiny script (`.watch/watcher.py`) does the waiting and wakes Claude only
  when you save something. Each answer costs about the same as asking for it yourself.
- The first time, Claude Code may ask permission to run `python3 .watch/watcher.py`. Allow it, ideally
  with "always allow".
- Say `stop watching <paper>` (or `stop watching`) to stop. Every answer stays in that session's
  conversation, so after a long reading session open a fresh one and say `watch <paper>` there.

## Several papers at once

Each paper has its own address: `index.html#paper=<paper>`. To study papers side by side, open each
one in its own Edge tab: click **↗** on a paper's card in the library, or Ctrl/⌘-click the card. The
tab's title shows the paper's name. Bookmark a paper's tab to come straight back to it. Each tab
remembers its own place, and every tab updates by itself when Claude writes something.

## What to say to Claude

| You say | What happens |
|---|---|
| `add arXiv 1706.03762` | Downloads the paper, builds its symbol index and study guide |
| `add the PDF in inbox` | Same, for a PDF you dropped into `inbox/` |
| `build the symbol index for <paper>` | Just the symbols and technical terms |
| `add terms for <paper>` | Adds technical terms to a paper indexed before terms existed |
| `add the figures for <paper>` | Makes the paper's figures show as images in the app |
| `write TL;DRs for <paper>` | A one-sentence TL;DR above each paragraph of the paper |
| `write the study guide for <paper>` | All guide sections |
| `write the "Main Contributions" section for <paper>` | One section |
| `answer my open questions` | Answers the questions you saved in the app |
| `apply my guide edits` | Makes the revisions you requested in the app |
| `list the main results of <paper>` | The paper's main theorems, listed in the Proofs tab |
| `analyze the proof of <theorem> in <paper>` | A proof analysis: the proof as a graph of logical steps (Proofs tab) |
| `apply my proof-analysis requests` | Makes the changes you requested to proof analyses |
| `watch <paper>` | From now on, answers that paper's questions and revisions automatically |
| `stop watching` | Stops watching (add a paper name to stop just that one) |

You can also just talk to Claude in that chat:

- **Ask about a paper** ("in the VAE paper, why is the KL term analytic?"). Claude answers you in
  the chat first, and only then saves the exchange to the paper's Discussion in the app (it does the
  same for requests: it replies first, then edits the files). Follow-up questions stay in the same thread.
- **Change the study guide's sections in plain words** ("add a section that sketches the
  derivations", "turn off the literature review", "make the background shorter"). Claude edits
  `settings.json`; the app picks it up and updates `CLAUDE.md` within seconds. Existing sections
  aren't rewritten unless you ask ("rewrite the background for <paper>").
- **Ask how anything here works** ("what does the 'Other Sections' setting do?").

Tip: keep one Claude Code session open on this folder while you read. If it gets long or
slow, start a new session; everything lives in the files, so nothing is lost.

## In the app

- **Paper**: click any symbol for its definition and every other place it appears
  (keys: `n` / `p` next / previous, `Esc` back to the list). Technical terms (methods, models,
  datasets, metrics, acronyms) have a dotted underline: click one to see what it is. The
  underline can be turned off in the Symbols panel. Each section of the paper folds open/closed
  (▸ next to its heading; "Expand all / Collapse all" at the top). Above each paragraph is a
  one-sentence **TL;DR** in a small tinted box; the paper's own text is unchanged. Turn them on/off
  with the "TL;DRs" checkbox at the top of the paper.
- **Proofs**: opens on the paper's **main results**, each with a short description and its formal
  statement; click one and **🧩 Analyze the proof**. The same button sits next to each theorem or lemma
  in the paper (shown when you point at it). It asks Claude to split its proof into logical steps. The Proofs tab
  draws them as a graph: assumptions, definitions, known results and lemmas at the top, arrows to
  the claims they are used for, the theorem at the bottom. Each box has the step in plain words;
  click it for an explanation, the formal statement, what it is built from and how it follows; an
  algorithm is shown line by line. **⊕** opens the
  proof of a step as its own graph. A prose overview above each graph tells how the steps combine.
  "Ask Claude to change this step / analysis" saves a change request (answered automatically when
  the paper is watched).
- **Study guide**: collapsible sections. A section with several parts opens with a short paragraph
  explaining what its parts cover; the closed heading shows how many parts it has. Each claim has a small link (e.g. `§3.2`) that jumps to
  the exact words in the paper; "← Back to study guide" returns you.
- **Discussion**: type a question → **Save question** → tell Claude “answer my open questions”.
  Each discussion is a thread: your question, Claude's answer, then each follow-up and answer as its
  own message. Each question folds open/closed with its answer (click the question; "Expand all /
  Collapse all" at the top of the thread). To continue a thread, type in the box under it → **Send follow-up** → tell Claude
  “answer my open questions”. Each answer's header shows how long it took ("Claude · answered in 1 min 40 s");
  hover over it to see when the question was asked and when it was answered.
- **Ask about a spot in the guide**: select any text in the guide → **💬 Ask / ✏️ revise** (or use
  the small **? Ask / ✏️** on a heading) → **Ask a question**. Claude answers with that passage in
  mind, and a **💬** chip at that spot links to the discussion; the discussion links back to the spot.
- **Ask about the paper itself**: highlight any text in the Paper tab → **💬 Ask about this**. A
  💬 chip appears at that paragraph; it opens the discussion, which links back to the spot.
- **Ask about part of a discussion**: highlight text in a question or answer → **💬 Ask about this**.
  For text in an answer, choose where the reply goes: **right below this paragraph** or **below this
  whole answer**. The side question and its answer then appear nested at that spot, as their own small
  thread, so you can follow up there too.
- **Ask about a symbol or term**: click it, then **💬 Ask about this** on its card (or highlight text
  in the card). The card lists your questions about it.
- **Revise part of the guide**: same button → **Revise this part**, and write how to change it
  ("explain more simply with a numeric example", "shorten to 3 bullets"). A **✏️ revision pending**
  chip marks the spot; tell Claude “apply my guide edits”. You can also just ask in the chat.
- **Settings** (in the Study guide tab or on the library page): choose sections, edit their
  prompts, add your own. This updates `settings.json` and `CLAUDE.md`, so Claude follows them.
- The app refreshes by itself as Claude writes files; you never copy anything back.

## What's in the folder

```
index.html        the app
CLAUDE.md         instructions for Claude (generated from your settings; don't edit by hand)
settings.json     your sections and prompts (change them in the app, or ask Claude)
README.md         this file
.gitignore        keeps papers/, inbox/ and watcher locks out of git
inbox/            drop PDFs here to be added
.watch/           the watcher script and the locks saying which session watches which paper
papers/<paper>/   one folder per paper:
  paper.json        title, authors, year, arXiv id
  source/           the LaTeX source (or paper.tex, for PDF-only papers)
  original.pdf      the PDF
  symbols.json      the symbol and technical-term index
  tldr.json         the paragraph TL;DRs
  figures/          figure images (cropped from the PDF or converted from the source)
  guide/*.md        study-guide sections
  discussion/*.md   your questions and Claude's answers
  edits/*.md        your requests to revise parts of the guide
  results.json      the main results, listed in the Proofs tab
  proofs/*.json     proof analyses (a proof as a graph of steps)
```

Everything is plain files: put the folder in Google Drive, Dropbox or iCloud and it is backed up, and you
can read the `.md` files anywhere. The app needs an internet connection to load its math fonts.
`papers/` and `inbox/` are in `.gitignore`, so your papers and notes stay out of git.
