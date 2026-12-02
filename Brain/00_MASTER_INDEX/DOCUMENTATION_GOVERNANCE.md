# CASTGUARD — Documentation Governance Policy

**Effective Date:** `2026-12-03`  
**Canonical Index:** [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md)

---

## 1. Mandatory Storage & Separation Rules

1. **Single Authoritative Brain:** All project phases, scientific contracts, decisions, verification matrices, changelogs, and architecture Markdown documents reside under `D:\Jalpaiguri Hackathon\Brain\`. Do NOT create competing root copies of `backend_brain.md`.
2. **Code & Data Isolation:** Source code (`backend/`), datasets (`data/`), environments (`.venv/`), secrets (`.env` — absent), and machine-readable JSON schemas/manifests stay strictly outside `Brain/` in their technical paths.
3. **Immutability of Decisions & Historical Audits:** Relocating documents never alters `C1–C3` approvals, `C4`/`C5` open status, `AUD-013` disposition, or historical audit baselines (`06_ARCHIVE/`).
4. **Handoff & Subphase Placement:** Place new phase reports inside their respective numbered phase directory and store formal handoff documents inside `handoff/`. Store superseded docs in `Brain/06_ARCHIVE/superseded_documents/` instead of deleting them.
5. **Link Discipline:** Use verified `file:///D:/Jalpaiguri%20Hackathon/...` URIs, preserve external links and code/data references, and update [backend_brain.md](file:///D:/Jalpaiguri%20Hackathon/Brain/00_MASTER_INDEX/backend_brain.md) whenever adding authoritative documents.
