# JAHTARIA Master Archive V2 (database update, 30 November 2026)

Pushed by the owner from `JAHTARIA_Master_Archive_V2` (branch `jahtaria-archive`, commit `93373a3`) and merged here
unchanged. The owner's instruction: all data can be used, names included.

| Part | Contents |
|---|---|
| `not restricted/cases_named.jsonl` | 33 cases with `client_name` (the v0.1 package had them pseudonymised) |
| `evaluation/interview_events.jsonl` | 42 interview question events (v0.1 had 37) |
| `not restricted/manifest.csv`, `manifest.jsonl` | 86 source files with SHA-256, size, extraction status |
| `not restricted/originals/` | the 86 original files (about 35 MB) |
| `not restricted/extracted/`, `source_text.jsonl` | text extracted from the originals |
| `prior_v01/` | the v0.1 handoff package, for comparison |
| `engineering_handoff.docx` | the V2 engineering handoff |

The app seeds new databases from V2 when this folder exists, and falls back to `data/seed_package/` (v0.1):
`backend/app/seed.py` (cases and interview events), `backend/app/config.py` (`MASTER_ARCHIVE_DIR`; the desktop copies
it into its data folder on first run). An existing database is not reseeded: start a fresh one to load V2.
