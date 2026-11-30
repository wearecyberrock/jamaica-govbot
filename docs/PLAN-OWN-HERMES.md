# Plan: JAHTARIA gets its own Hermes Agent with full tools (owner's decision, 30 November 2026)

## Why
Today JAHTARIA's "Hermes Engine" (`backend/app/services/hermes_engine.py`) is a thin wrapper.
- **Chat:** one model call with context, and no tools.
- **Task Mode:** a fixed set of staff tools behind the Human Approval Gate.
- **The result:** the assistant cannot query the database, run code, use files or a browser, remember, or build
  new tools or skills for itself.

The owner wants JAHTARIA to run its **own** Hermes Agent (the real one: terminal, files, code execution, browser,
memory, skills, `skill_manage`, cron, delegation, MCP), separate from Assimilis.

## Design
1. **Bundle Hermes Agent inside JAHTARIA.**
   - Vendor the Assimilis V2 copy (`wearecyberrock/Elevedenbot`, `hermes-agent/`) as `agent/` in this repo. Keep
     its LICENSE.
   - It gets its own HERMES_HOME under the app's data folder (`%APPDATA%/Jahtaria Visa Intelligence Alpha/hermes`),
     so it never shares state with Assimilis.
   - The desktop build packs it with the backend (PyInstaller), or ships it as a second bundled Python, if
     PyInstaller cannot pack it.
2. **Run it in-process from the backend.** Chat and Task Mode both call `AIAgent(...)`, with
   `enabled_toolsets` from config, the model picked in the app (Codex, Claude, Antigravity...) and a session per
   conversation. Keep `call_llm_detailed` only as a fallback.
3. **JAHTARIA's own tools as a Hermes plugin** (`agent-plugins/jahtaria/`):
   - `clients_query`: read-only SQL or ORM, with filters, rank and search across every field (standing, risk,
     outcome, visa, stage, income...);
   - `client_get`;
   - `client_update`, `risk_flag_add` and `prediction_save`: these WRITE, so they go through the Human Approval
     Gate (pending action, then confirm or undo);
   - `archive_search` (from `archive_knowledge.py`), `official_sources`, `quiz_generate`, `document_draft`,
     `gmail_draft`, `obsidian_sync`.
4. **Self-building.** Hermes `skill_manage` can create and fix skills in JAHTARIA's own HERMES_HOME.
   - New code or plugins it writes go to Live Extensions (`extensions_service.py`) as a pending action.
   - The owner approves before anything new runs.
5. **Learning.** Memory, the background review and the curator, as in Assimilis (see Elevedenbot
   `docs/ASSIMILATION-ENGINE.md`).
   - Run Hermes's in-process cron ticker from the backend; V2 had the same missing-gateway bug.
6. **Roles and safety.**
   - Customers get no database tools: only their own case and the public sources.
   - Staff and the CEO get the full toolset.
   - The compliance prompt stays: answer truthfully; never coach concealment or invent ties.
   - "Worst client" requests become "rank by standing score", with honest improvement steps.

## Done when
- Typing "list all clients", "rank by standing and show the lowest", or "make a tool that ..." in the app does it,
  with any writes waiting at the approval gate.
- Backend tests pass, plus new tests for the plugin tools and the role limits.
- A desktop build is released and tried on Windows.

## Context
- Version at handoff: v2.6.5-alpha.
- Data: `data/master_archive_v2` (see `ABOUT.md`).
- Archive search: `backend/app/services/archive_knowledge.py`.
- The staff roster and self-knowledge are in `hermes_engine.py` (`_client_roster`, `JAHTARIA_SELF_KNOWLEDGE`).
