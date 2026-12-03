# CASTGUARD deck — verified sources and build notes

## Deliverables
- `/home/ubuntu/CASTGUARD_deliverables/CASTGUARD_Paradigm_Shift_2026.pptx` (native, editable; Montserrat + Inter embedded)
- `/home/ubuntu/CASTGUARD_deliverables/CASTGUARD_Paradigm_Shift_2026.pdf` (native Slides export; 6 pages, 1280x720 pt, 18 URI annotations)
- Editable Slides deck: `manus-resource://manus-slides/deck/castguard-forecast-reliability-i-mwtnveg3-7e16db64`
- Slides project dir: `/home/ubuntu/manus-slides/castguard-forecast-reliability-i-mwtnveg3-7e16db64`

## Official template assets (extracted from the supplied VEYRA deck, same branding as template PDF)
- IEEE Student Branch JGEC logo: `assets/official/ieee-sb-jgec.png`
- JGEC crest: `assets/official/jgec-crest.png`
- Paradigm Shift emblem: `assets/official/paradigm-shift-badge.png`
- Paradigm Shift banner: `assets/official/paradigm-shift-banner.png`
- Palette used: plum #6E0B36, magenta #B3165A, rose #FBF1F5, ink #241A20.

## Weather imagery (public domain, US Government work)
- NCEP GEFS 500 hPa geopotential height spaghetti, 096-h forecast (21 members) — NOAA Physical Sciences Laboratory, plots labelled "Grads/COLA". Used on slide 1.
- Same product, 360-h forecast — used on slide 3 to show member divergence at long lead time.
- Files: `assets/official/gefs-500z-096h.png`, `assets/official/gefs-500z-360h.png`. Captions credit NOAA PSL.
- No flood, dam, river, or generic AI imagery used anywhere.

## Research references (verified links)
1. Cahill et al. (2024), Errors of Opportunity, Wea. Forecasting 39(12) — https://doi.org/10.1175/WAF-D-23-0125.1
2. Scher & Messori (2018), QJRMS 144(717) — https://doi.org/10.1002/qj.3410
3. Vannitsem et al. (2021), BAMS 102(3) — https://doi.org/10.1175/BAMS-D-19-0308.1
4. Asch et al. (2026), conformal prediction for AI weather forecasts — https://arxiv.org/abs/2606.19642 (labelled PREPRINT)

## Project links (legacy VEYRA paths retained, labelled as not yet renamed)
- https://adishxm.github.io/Veyra-Know-When-Forecasts-May-Fail-VERSION-3/
- https://github.com/adishxm/Veyra-Know-When-Forecasts-May-Fail-VERSION-3
- https://youtu.be/nA_bHFrwFGg
- https://bit.ly/4xZX89n

## Competitive facts (read from official sources, Nov 2026)
- VortiCast (vorticast.com): iOS radar/weather app; "five models, one graph"; 0-100 confidence for temperature and precipitation from ensemble spread, horizon, run-to-run stability; NWS/NOAA-first.
- SnowSure (snowsure.ai): ski-resort snow service; blends 7 NWP models (ECMWF, GFS, GEM, JMA, ICON, Meteo-France, Met Norway); grades forecasts against measured snowfall.
- Windy: multi-model forecast visualisation.
- GenCast: Google DeepMind diffusion ensemble model, 15-day, 0.25 deg (Price et al., Nature 2025).
- AIFS ENS: ECMWF operational ML ensemble since 1 July 2025; 51 members; ~31 km; 15-day.

## Open items to confirm with the team
Problem Statement ID, Problem Statement Title, Theme, PS Category, Team ID, Team Name, Institution, Presenter — all shown as [TO CONFIRM] on slide 1 and "TEAM NAME / portal entry" in the slide badge.

## Final factual audit (24 Nov 2026)

Corrections applied (text only; layout untouched):
- Slide 1: "Research prototype evaluated on public NWP data" -> "Research prototype built around public NWP data" (no documented evaluation result exists in the project audit).
- Slide 6, VortiCast: "0-100 confidence" -> "app confidence 0-100" (official site describes app-level scores, not grid probabilities).
- Slide 6, SnowSure: "Seven NWP models" -> "Seven-model homepage blend" (site also reports a 13-model verification corpus; count is homepage-specific).
- Slide 6, GenCast: relation -> "Potential upstream model; no CASTGUARD result claimed" (primary sources never mention CASTGUARD integration).
- Slide 6, AIFS ENS: relation -> "Potential ensemble source; spread is not P(BUST)".

Verified unchanged:
- Cahill et al. 2024, WAF 39(12) 1817-1831, doi 10.1175/WAF-D-23-0125.1 (AMS record confirmed).
- Scher & Messori 2018, QJRMS 144(717) 2830-2841, doi 10.1002/qj.3410 (Wiley/Crossref confirmed).
- Vannitsem et al. 2021, BAMS 102(3) E681-E699, doi 10.1175/BAMS-D-19-0308.1 (AMS record confirmed).
- Asch et al. 2026, arXiv:2606.19642, PREPRINT label retained (arXiv API: no journal ref).
- GenCast: 15-day, 0.25 deg, 12-hour steps (Nature s41586-024-08252-9).
- AIFS ENS: 51 members (50 perturbed + 1 control), ~30-31 km, steps to 360 h (ECMWF operational note, 2025).
- Legacy VEYRA links: all four return HTTP 200 (GitHub Pages, GitHub repo, YouTube, bit.ly -> Google Drive reading list).

Final exports: 6 pages, 1280x720 pt, 10 unique clickable URIs, Montserrat + Inter embedded, 7 [TO CONFIRM] fields preserved, no "portal entry" text.

## Current prototype & deck reconciliation (2 Dec 2026)
- See `docs/PROJECT_STATUS.md` and `docs/REAL_DATA_FEASIBILITY_CHECK.md`: the runnable application is a **synthetic rule-based replay** (`SYNTHETIC_REPLAY_ONLY`) with `p_bust: null`; the real-data alignment check is one provisional point-scale retrospective smoke test (`26.5 N, 88.75 E`) only, not a Teesta basin average, not a trained model, and not forecast-skill evaluation.
- Deck alignment notes (binary `.pptx`/`.pdf` preserved unchanged): Slide 1 retains 7 `[TO CONFIRM]` portal fields; Slide 3 illustrates the **target** architecture (`LightGBM`, `FastAPI`, `React`, `TypeScript`, `Leaflet`, `Chart.js`) rather than the current stdlib synthetic prototype on `main` (while Aditya's React/TS UI remains on branch `feature/aditya-frontend-ui`). No flood-warning, measured skill, or operational claims are made.
