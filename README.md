# Khepri

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21042581.svg)](https://doi.org/10.5281/zenodo.21042581)
[![arXiv](https://img.shields.io/badge/arXiv-2608.29717-b31b1b.svg)](https://arxiv.org/abs/2608.29717)
[![ci](https://github.com/avalyset/khepri/actions/workflows/ci.yml/badge.svg)](https://github.com/avalyset/khepri/actions/workflows/ci.yml)

Khepri is a reproducible, per–bidding-zone carbon-intensity (CI) dataset and method for the nine Nordic electricity bidding zones — **NO1–NO5** (Norway) and **SE1–SE4** (Sweden) — for use in carbon-aware computing. Carbon intensity is derived deterministically from:

- **ENTSO-E** Actual Generation per Production Type (A75), per bidding zone, and
- **IPCC AR5 Annex III** lifecycle emission factors.

The method is production-based and spans a data core, multi-year drift characterisation, and 96-hour per-zone forecasts. Per-zone Nordic carbon intensity is not new: Clauß et al. (2019, [doi:10.3390/en12071345](https://doi.org/10.3390/en12071345)) cover the Norwegian zones, Engstam et al. (2023, [doi:10.1016/j.enconman.2023.117458](https://doi.org/10.1016/j.enconman.2023.117458)) and Papageorgiou et al. (2020, [doi:10.1016/j.apenergy.2020.114981](https://doi.org/10.1016/j.apenergy.2020.114981)) the Swedish ones. What this artifact adds is an archived, versioned and independently recomputable series on a freely available factor base, covering 2021–2025; the cross-zone spread is narrower in Sweden (5.6–8.0 gCO2eq/kWh) than in Norway (16.7–30.7).

## Citation

Botten Nicolaysen, E. An open, reproducible per-bidding-zone carbon intensity dataset for Nordic power systems. Environmental Data Science 6 (2027), e1. https://doi.org/10.1017/eds.2026.10079

## What it replaces

[codecarbon](https://github.com/mlco2/codecarbon) assigns a single static value of **18.0 gCO2eq/kWh to every Norwegian and Swedish bidding zone** (`nordic_emissions.json`, verified against v3.2.8). On the AR5 basis this file publishes, that value is wrong in both directions: too low for seven zones — about **2.2× too low for NO4** — and too high for SE3 (14.53) and SE4 (17.42). On codecarbon's *own* factor table the picture is one-directional: every one of the nine zones lands above 18.0, between 24.7 and 51.7, so there the placeholder is too low everywhere. The two statements are each true of their own basis and neither is true of the other; see [ADR-0009](docs/decisions/0009-baering-i-nevner-for-codecarbon.md). Khepri provides distinct, source-traceable per-zone values on both.

## 2025 per-zone values (gCO2eq/kWh)

| Zone | CI | Note |
|------|-----:|------|
| NO1 | 23.31 | |
| NO2 | 23.85 | |
| NO3 | 21.46 | |
| NO4 | 39.65 | only zone with a material fossil-gas share (3.63% in 2025) |
| NO5 | 24.46 | |
| SE1 | 20.63 | |
| SE2 | 20.11 | |
| SE3 | 14.53 | nuclear-dominant (~63%); lowest of the nine zones |
| SE4 | 17.42 | drifting (see SE drift) |

## Method

Each method choice is fixed in an architecture decision record (ADR) before computation, so the figures are verifiable rather than post-rationalised. The method is described in full in [arXiv:2608.29717](https://arxiv.org/abs/2608.29717). The full chain — data core, drift, forecast, adoption, and the SE extension, and the unfactored-fossil line (ADR-0001 through ADR-0009, ADR-0013 and ADR-0014) — is in [docs/decisions/](docs/decisions/). AI tooling and its division of labour are declared in [AI_USE.md](AI_USE.md). Result documents: [NO drift](docs/drift-results-2021-2025.md), [SE drift](docs/se-drift-results-2022-2025.md), [NO forecast](docs/forecast-results.md), [SE forecast](docs/se-forecast-results.md).

Carbon intensity is production-based: it weights the generation produced within a zone. Consumption-based flow-tracing (imports and exports) and marginal emissions are not implemented; they are a separate, later layer.

## Findings

**Norway (2021–2025).** NO1, NO2, and NO3 hold their CI within 5% in every year-over-year transition, so a prior-year figure is a sound annual proxy. Read by the registered rule (ADR-0003), all three still cross the 5 pp mix arm, through shifts between hydro categories that carry the same factor and leave CI unchanged; in all five Norwegian zones the largest such shift falls in the same hour, 27 October 2021 10:00–11:00 UTC, which is consistent with a reclassification in the reporting chain and has not been confirmed. NO4 is the only zone with a material fossil-gas share, and that share moves between years — near zero in 2021, 6.23% in 2024, 3.63% in 2025 — so NO4's CI is period-dependent rather than a constant. NO5 shows a real gas phase-out. In NO4 and NO5 the mix arm is crossed by hydro categories as well; it is the CI arm that identifies gas. In forecasting (corrected in version 1.5; see the correction block in `docs/forecast-results.md`), gradient boosting has lower mean MAPE than SARIMA in NO1–NO3, by 0.16–0.54 percentage points, and higher in NO4 (10.16 against 7.24) and NO5 (+0.53). No numerical threshold for "meaningfully" was pre-registered, so the outcome is reported as direction and size per zone. Neither model predicts NO4's gas-share steps, as expected — a step change in gas dispatch is not present in the CI history. NO forecast accuracy is of the same order as published regional results: the CarbonCast Swedish aggregate is 8.87% day-1 (EnsembleCI Table 2), which is a country aggregate and not directly comparable to the per-zone figures here.

**Sweden (2022–2025).** SE1, SE2, and SE3 hold their CI; SE4 crosses the pre-registered 15% threshold read first year against last (+15.21% from 2022 to 2025, solar-driven), while no single year-over-year step exceeds it (largest +7.22%). On the mix arm SE2 is the only zone under 5 pp in both readings. In forecasting (corrected in version 1.5; see `docs/se-forecast-results.md`), gradient boosting has lower mean MAPE than SARIMA in all four zones, by 0.02 (SE3) to 2.64 (SE4) percentage points. SARIMA reaches 4.54% MAPE in SE3 (nuclear-dominated, low variance) and 20.19% in SE4 (drift-driven). SARIMA's concordance index in SE1 and SE2 is 0.58–0.60 and the corrected GBM raises it to 0.62: level accuracy is acceptable but direction tracking is limited, which reduces scheduling value in those two zones.

Carbon intensity here is production-based and does not capture consumption-based, flow-traced, or marginal emissions.

## Adoption

The per-zone values have been contributed upstream to codecarbon in two pull requests — NO ([#1260](https://github.com/mlco2/codecarbon/pull/1260)) and SE ([#1262](https://github.com/mlco2/codecarbon/pull/1262)). Those values are **not** the AR5 figures tabulated above: following a review comment on #1262 that offered two routes—re-derive on codecarbon's own factor table, or document a project-wide change of factor basis—we took the first, and they are re-derived on codecarbon's own factor table, with unfactored generation carried in the denominator at zero so the shipped number is a complete factor over all generation (ADR-0009). The shipped file cites version 1.3 of the archive; its nine values are identical in version 1.4. The maintainer folded the Swedish values into #1260 and merged it on 9 September 2026; #1262 was closed as superseded, and the values ship in codecarbon 3.3.1. The values are citable from this archived artifact independently of the pull requests.

## Reproduce

```bash
git clone https://github.com/avalyset/khepri.git
cd khepri
pip install -r requirements.txt
python -m pytest            # CI + forecast unit tests (tests add src/ to the path)
```

The unit tests run without external data. To regenerate the published per-zone results, raw ENTSO-E *Actual Generation per Production Type* CSVs (one per zone-year) are required. They are not committed (see `.gitignore`); fetch them with [`fetch/fetch_a75.py`](fetch/fetch_a75.py) using an ENTSO-E Transparency Platform API token in `ENTSOE_API_KEY` (the exact API queries are documented in [`fetch/QUERIES.md`](fetch/QUERIES.md)), then point `KHEPRI_RAW` at the directory:

```bash
export KHEPRI_RAW=/path/to/entsoe-csvs
PYTHONPATH=src python -c "import khepri.ci as ci; ci.run_all()"   # per-zone interval CI (2025)
```

The CI, drift, and forecast steps are in `src/khepri/` (`ci.py`, `drift.py`, `forecast.py`); the emission factors are in `factors.py`, and the codecarbon-basis mapping used for the upstream delivery is in `codecarbon_map.py`. The method for each step is fixed in the ADRs under `docs/decisions/`.

## License

- **Code:** Apache-2.0 — see [LICENSE](LICENSE).
- **Data and documentation:** CC-BY-4.0 — see [LICENSE-DATA](LICENSE-DATA).

## Status

Data core, drift, and forecast are complete and verified for all nine bidding zones (NO1–NO5, SE1–SE4). The per-zone values were taken upstream into codecarbon: the maintainer folded the Swedish values into #1260 and merged it on 9 September 2026, #1262 was closed as superseded, and the values ship in codecarbon 3.3.1. The consumption-based layer is not implemented. The current release is version 1.5.0 (archived at 10.5281/zenodo.23101127); the concept DOI resolves to the latest archived version.
