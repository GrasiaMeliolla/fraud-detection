# Speaker Guide — "Automate, Build, and Scale Your Productivity using Claude AI"

**Event:** Melek For Member (MFM) — DSI
**Format:** ~25 min material (points 1–4) + ~50 min live demo (point 5) + QnA
**This guide covers:** Points 2, 3, 4, 5 (talking points, latest facts, live elements, likely questions, and source docs)

> Note on dates/models: Claude's model lineup moves fast. As of mid-2026 the everyday models on paid plans are **Claude Opus 4.8** (flagship), **Claude Sonnet 4.6** (workhorse, ~1M-token context), and **Claude Haiku 4.5** (fast). Don't memorize version numbers on stage — say "the current flagship / workhorse / fast model" and move on. Verify on the day at the links provided.

---

## Point 2 — Claude Ecosystem

### What to land in the audience's head
Claude is not one chatbot — it's **one model exposed through several surfaces**, each suited to a different kind of work. Pick the surface by the *shape of the task*, not by habit.

| Surface | What it's for | One-line pitch |
|---|---|---|
| **Claude Chat** (claude.ai / app) | Thinking, Q&A, drafting, brainstorming | "Claude answers." |
| **Claude Cowork** (desktop app) | Multi-step knowledge work on your real files | "Claude acts — for non-coders." |
| **Claude Code** (terminal / IDE / web) | Agentic coding & building software | "Claude acts — for builders." |

Key framing line: **Chat is conversational; Cowork and Code are agentic** — you describe an *outcome*, they plan the steps and execute, looping you in before anything consequential. Cowork and Code share the same underlying agent architecture (the "Claude Agent SDK") — Cowork is essentially "Claude Code power for knowledge work, without the terminal."

### Effective prompting — map the ToR framework to official technique
The ToR lists a **Context · Role · Action · Format · Target Outcome** mnemonic. That's a great memory aid; tell the audience it lines up with Anthropic's documented techniques (which are ordered "most broadly effective → specialized"):

1. **Be clear and direct** — eliminate ambiguity. Test: "would a new hire with zero context understand this?" *(maps to Action + Target Outcome)*
2. **Give context** — what the output is for, who the audience is, what "good" looks like. *(Context)*
3. **Give Claude a role** (system prompt) — "You are a senior financial analyst…" tunes tone + expertise. *(Role)*
4. **Use examples (multishot)** — 3–5 input/output examples dramatically improve consistency, especially for structured output. *(Format)*
5. **Let Claude think** (chain of thought) — for multi-step reasoning, ask it to work through steps.
6. **Use XML tags** — wrap inputs/examples in tags like `<example>…</example>` to structure complex prompts.
7. **Specify format** — exact length, structure, style; even prefill the start of the answer. *(Format)*

**Live mini-demo idea (2 min):** Show a vague prompt ("write a marketing email") vs. a CRAFT prompt (role + context + 3 features + tone + CTA + length) side by side. The quality jump sells the whole section.

**Docs:**
- Prompt engineering overview: https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/overview
- Cowork product page: https://www.anthropic.com/product/claude-cowork
- Cowork help: https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork

---

## Point 3 — Claude as a Coworker

### The four building blocks
- **Projects** — persistent "context containers." Each Project bundles a **knowledge base** (uploaded files Claude references automatically) + **custom instructions** that apply to every chat in it. Best for: a recurring workstream (brand voice, a product spec, an SOP library) you don't want to re-explain each session. Available on Pro/Team/Enterprise.
- **Research** — agentic, multi-source research. Claude plans a research process, then **spawns parallel sub-agents** to search the web, Google Workspace, and connected integrations, and returns a cited multi-source report. Best for breadth-first questions ("compare 8 vendors", "map the regulatory landscape"). On Pro/Max/Team/Enterprise. (It uses meaningfully more tokens than chat — set expectations.)
- **Artifacts** — standalone outputs (documents, code, charts, and **working mini-apps**) that render in a panel next to the chat, so you can iterate on them turn by turn. Artifacts can now persist data and even call Claude itself, so you can build small AI-powered tools without leaving the chat.
- **Workflows / automation** — recurring or scheduled work. In **Cowork** you can set scheduled/recurring tasks (e.g. `/schedule`) that run while the desktop app is open; **Dispatch** lets you kick off a task from mobile and let the desktop finish it. For developers, the API's Managed Agents service runs long-lived agents in the cloud.

### Real professional use cases (pick 2–3 closest to your audience)
- **Marketing** — content calendar from a brief; turn a positioning doc + transcripts into a campaign plan; draft on-brand copy using a brand-voice Project.
- **HR** — screen a folder of CVs against defined criteria → shortlist doc with candidate summaries (Cowork). *Caveat: keep a human in the loop and avoid sensitive PII in shared environments.*
- **Finance** — variance analysis, reconciliation, draft financial statements; extract figures from invoice PDFs and flag discrepancies into an exception report.
- **Operations** — turn messy notes into structured SOP documentation; organize/dedupe a folder of files.
- **Product** — feature planning, PRD drafts, synthesizing user feedback across sources.

### "Set automation with Claude" — concrete pattern to show
> "Every Monday 8am: pull these metrics, write a one-page brief, and save it to my Reports folder."
Explain the loop: **goal → plan → sub-agents/tool calls → self-check → deliverable**, with permission gates before anything consequential (e.g. deletion or sending). Emphasize Cowork keeps **consequential decisions with the human**.

**Live element:** If you have Cowork, demo a tiny real task (organize a messy folder, or turn 3 notes into a formatted brief). If not, screen-record it in advance as a fallback.

**Docs:**
- Multi-agent research (engineering write-up): https://www.anthropic.com/engineering/multi-agent-research-system
- Cowork help: https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork
- Claude.ai support (Projects, features): https://support.claude.com

---

## Point 4 — Claude MCP and integrations with third parties

### What is MCP? (the 30-second version)
**Model Context Protocol** is an **open standard** Anthropic introduced in **November 2024** for connecting AI apps to external tools and data. The analogy that always lands: **"USB-C for AI."** Instead of building a custom integration for every model × every service, you build once against MCP and any compliant host can plug in. It's now broadly adopted beyond Anthropic (OpenAI, Google, Microsoft) with thousands of community servers.

Useful one-liner: **MCP doesn't replace function calling — it standardizes it**, so tool definitions, discovery, and auth work the same way everywhere.

### MCP architecture (draw this on a slide)
A **client–server** model with three roles:
- **Host** — the AI application the user interacts with (Claude Desktop, Claude Code, an IDE, a custom agent). It manages the model's context and decides when to call tools.
- **Client** — lives inside the host; maintains **one dedicated connection per server** (1:1, isolated session). A host can run many clients at once.
- **Server** — a lightweight program exposing capabilities for one domain (a database, a SaaS API, a file system).

**Communication:** JSON-RPC 2.0, with a capability negotiation on connect.
**Transports:** **stdio** (local — host spawns the server as a child process; very low latency) and **Streamable HTTP** (remote — serves many clients, used for cloud servers).
**Server exposes three primitives:** **Tools** (actions with side effects, e.g. send email), **Resources** (read-only data, e.g. files/records), **Prompts** (reusable templates). (Clients also expose roots, sampling, elicitation — mention only if the room is technical.)
**Security for remote servers:** OAuth 2.1 with PKCE; servers act as OAuth resource servers. Worth a one-line caution: because tool descriptions are text the model reads, treat servers as a trust boundary (prompt-injection / "tool poisoning" is a real risk) — only connect servers you trust.

### Integration use cases to mention
- **Google Sheets / Google Drive / Workspace** — read and write spreadsheets, pull docs into context.
- **Slack** — read channels, post summaries.
- **GitHub, Postgres, Stripe, Notion, Figma, HubSpot, Canva, Xero…** — 200+ first-party + thousands of community servers.
- Combined pattern: an agent wired to Calendar + CRM + email can read meetings, pull customer data, and draft a follow-up — read *and* write across systems (vs. RAG which is read-only).

**Live element:** Connect one connector live (e.g. Google Sheets) and have Claude read or update a sheet built on a public dataset. Keep it tiny and rehearsed.

**Docs:**
- MCP intro (Anthropic): https://www.anthropic.com/news/model-context-protocol
- MCP architecture (official): https://modelcontextprotocol.io/docs/learn/architecture

---

## Point 5 — Build with Claude Code (the 50-min live demo)

### Open with the "why" (2 min)
Claude Code is an **agentic coding tool** that lives in your terminal, IDE, or browser. Unlike autocomplete, it reads your whole project, plans across files, runs commands/tests, and handles git — you delegate a task and review the result. Frame it as "a tireless junior engineer that holds your whole codebase in context."

### Setup the audience should have done beforehand (put on the publication poster)
Requires a **paid plan** (Pro $20/mo, Max, or Team) or API credits — the free chat plan does **not** include Claude Code.
Install (recommend the **native installer**; npm is now deprecated):
- macOS / Linux: run the install script from `claude.ai/install.sh`, then `claude` in any project folder.
- Windows: native installer via PowerShell (Git for Windows recommended); or `winget`.
- No-install option: **claude.ai/code** in the browser, or the VS Code / JetBrains extensions.
First run opens a browser login. Verify with `claude --version`; troubleshoot with `claude doctor` / `/doctor`.

Useful in-session commands to show: `/help`, `/clear`, `/context`, `/model` (switch model), Plan Mode, and a project **`CLAUDE.md`** file (persistent project instructions Claude reads every session — your single best "make it behave" tip).

### The build (the core of the session)
**Pick something small, visual, and finishable in ~30 min.** Suggested arc:
1. State the goal in plain language (e.g. "build a single-page dashboard that reads this public CSV and charts X by region").
2. Let Claude scaffold the app; review the plan before approving.
3. Iterate live on one feature based on audience suggestions (this is the interactive bit the moderator can drive).
4. Run it locally.

**Use a public/open dataset** (the ToR requires it). Good options for an Indonesian audience: **data.go.id**, **BPS / bps.go.id**, or any Kaggle / public-API dataset. Avoid anything proprietary.

### Deploy for free (the satisfying finale, ~5–8 min)
Show one of these free tiers (have an account ready and the project on GitHub):
- **Vercel** — best for Next.js / front-end + serverless; `vercel` CLI or git-connect, deploys in ~1 min.
- **Netlify** — great for static sites + functions; drag-and-drop or git-connect.
- **Cloudflare Pages** — static + edge functions on Cloudflare's network.
Land the message: **idea → working app → live URL, in one session.**

### Mekari / internal-content caveat (your Q3)
Treat any "Mekari use case" as **publicly shareable only**. Don't show internal repos, real customer data, credentials, or unreleased product details. Safer framing: present a **generic pattern** ("how a SaaS company prototypes an internal tool with Claude Code") and build the live demo on a public dataset. If you want to reference a real Mekari example, **clear it with Mekari comms/legal first** and strip anything sensitive.

**Docs:**
- Claude Code overview: https://code.claude.com/docs/en/overview
- Getting started / install: https://code.claude.com/docs/en/overview (see install section)
- GitHub repo: https://github.com/anthropics/claude-code

---

## Cross-cutting reminders
- **Have offline fallbacks.** Live demos + conference Wi-Fi = risk. Pre-record the Cowork task, the MCP connect, and a "known-good" version of the Claude Code build you can fall back to if a live run stalls.
- **Rehearse the demo end-to-end at least twice**, timed. Live coding always runs long — know your cut points.
- **Pre-stage everything:** logged-in accounts, GitHub repo, dataset downloaded, deploy account ready, `CLAUDE.md` written.
- **Keep slides for points 1–4 tight** (~6 min each). The demo is the star; the concepts are the setup.
- **Verify product facts the morning of** at https://docs.claude.com and https://support.claude.com — models and features change weekly.
