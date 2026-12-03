# Paper Access and Provenance

Audit date: 2026-12-02
Base package: `CASTGUARD_BRAIN_UPGRADED.zip` supplied by the user.

This record documents the exact source used for each cited paper and avoids implying that a citation or open web link is the same as project validation.

| ID | Paper | Authoritative record | PDF included | Access / rights note |
|---|---|---|---|---|
| P-001 | Cahill et al. (2024), “Errors of Opportunity: Using Neural Networks to Predict Errors in the Global Ensemble Forecast System (GEFS) on S2S Time Scales,” *Weather and Forecasting* 39(12), 1817–1831. DOI `10.1175/WAF-D-23-0125.1` | AMS: https://journals.ametsoc.org/view/journals/wefo/39/12/WAF-D-23-0125.1.xml ; NOAA record: https://repository.library.noaa.gov/view/noaa/70237 ; direct PDF: https://repository.library.noaa.gov/view/noaa/70237/noaa_70237_DS1.pdf | No | Official NOAA/AMS records were verified. The direct PDF returned HTTP 403 from this sandbox during download, so no file was redistributed. **MANUAL_DOWNLOAD_REQUIRED** from the NOAA record or publisher.
| P-002 | Scher & Messori (2018), “Predicting weather forecast uncertainty with machine learning,” *Quarterly Journal of the Royal Meteorological Society* 144(717), 2830–2841. DOI `10.1002/qj.3410` | Wiley: https://rmets.onlinelibrary.wiley.com/doi/abs/10.1002/qj.3410 ; Stockholm University DiVA: https://www.diva-portal.org/smash/record.jsf?pid=diva2:1286236 | Yes: `papers/02_Scher_Messori_2018_Forecast_Uncertainty.pdf` | Downloaded from the institutional DiVA full-text route `https://www.diva-portal.org/smash/get/diva2:1286236/FULLTEXT01.pdf` on 2026-12-02. The DiVA record identifies it as a refereed journal article and preserves the DOI.
| P-003 | Vannitsem et al. (2021), “Statistical Postprocessing for Weather Forecasts: Review, Challenges, and Avenues in a Big Data World,” *Bulletin of the American Meteorological Society* 102(3), E681–E699. DOI `10.1175/BAMS-D-19-0308.1` | AMS: https://journals.ametsoc.org/view/journals/bams/102/3/BAMS-D-19-0308.1.xml ; arXiv: https://arxiv.org/abs/2004.06582 | Yes: `papers/03_Vannitsem_2021_Statistical_Postprocessing_AUTHOR_PREPRINT.pdf` | Included copy downloaded from the authors' arXiv record on 2026-12-02. It is labelled AUTHOR PREPRINT; the peer-reviewed publication metadata and DOI are retained separately.
| P-004 | Asch et al. (2026), “Rigorous uncertainty quantification of probabilistic AI weather forecasts with conformal prediction,” arXiv:2606.19642v1 | arXiv: https://arxiv.org/abs/2606.19642 ; PDF: https://arxiv.org/pdf/2606.19642 | Yes: `papers/04_Asch_2026_Conformal_AI_Weather_PREPRINT.pdf` | Downloaded from arXiv on 2026-12-02. **PREPRINT, NOT PEER-REVIEWED.** Do not present it as a peer-reviewed result.

## Important boundary

These papers support the scientific rationale for forecast-error prediction, uncertainty estimation, statistical postprocessing, and conformal calibration. They do not establish CASTGUARD's own measured performance, deployment readiness, or certification. The manifest therefore remains `MODEL NOT VERIFIED` and `SPECIFIED_BUT_NOT_EMPIRICALLY_VERIFIED`.

## Included-file checksums

- `02_Scher_Messori_2018_Forecast_Uncertainty.pdf` — SHA-256 `6828947edd445cd7ffb1c5e1b9e674e80cda1cbc5f86d2b530ad6b4ee2c0985c`
- `03_Vannitsem_2021_Statistical_Postprocessing_AUTHOR_PREPRINT.pdf` — SHA-256 `938962f871d79a223e08bede40c8d330b44ec254c952748b2af7fbc6d72df1b3`
- `04_Asch_2026_Conformal_AI_Weather_PREPRINT.pdf` — SHA-256 `6d2e87ed44eae939be83a8e0ec97ad55dd2a09436bbeaa034be734c7eb216956`
