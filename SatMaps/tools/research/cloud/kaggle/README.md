# R3 chop study on Kaggle: step by step

This runs the R3 chop study on a free Kaggle CPU notebook instead of the laptop. You never need a Kaggle API token. Everything is done on the Kaggle website.

## What is uploaded, and what is not

**Uploaded (public data and research code only):**
- NSE daily price bars (chartforge), index bars, NSE master lists (EQUITY_L, SME_EQUITY_L, ETF list)
- Public NSE/market feeds: bulk and block deals, shareholding patterns, FII/DII cash, F&O participant open interest, price bands, results dates, India VIX, index history, macro series (US10Y, Brent, USDINR), regime history
- The research code in `SatMaps/tools/research/alpha/` and the code it imports
- `run_cloud.py` (the Kaggle entry script)

**Not uploaded:**
- The 17 feature-panel files `panel-2010.parquet` to `panel-2026.parquet` (about 1.1 GB, derived data, too large to upload). They are rebuilt on Kaggle from the price bars, which takes time but needs no upload.
- `SatMaps/design/data/pe_forward_candidates.json`: excluded by the rule. The study starts from an empty list on Kaggle (the run writes it only in the cloud copy).

Included despite the name rule, because the owner confirmed they are public:
- `SatMaps/design/data/feeds/shareholding.jsonl` (NSE quarterly shareholding-pattern data; the name contains "holding").
- `SatMaps/design/data/diagnostics/chop_edge_studies_2026-11-04.json` (a study output, 0.65 MB, read by the golden script for its informational "draft" block).
- All decisions, ledgers, positions, holdings, track records, broker, account, token and snipe-ledger data files. None are in the bundle because none are inputs of this study.
- Code files `web/tools/snipe_ledger.py` and `web/tools/positions.py` ARE included. They are code the study imports, not personal records. Their file names matched the rule, so this is a deliberate exception.

The bundle manifest with every file size is at `BUNDLE_MANIFEST.md` next to the zip.

## Part 1: create the private dataset (website only)

1. Go to kaggle.com, sign in, click **Datasets**, then **New Dataset**.
2. Drag in `satmaps_r3_inputs.zip` from `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\cloud_bundle\`.
3. Title it `satmaps-r3-inputs`. Set visibility to **Private**. Click **Create**.
4. Note the folder name Kaggle shows for it. The notebook path uses it.

## Part 2: run the notebook

1. Click **Code**, then **New Notebook**.
2. In the right panel, click **Add Input**, find your private dataset, and add it.
3. In the right panel, under **Settings**, set **Accelerator** to **None** (CPU). Session length is up to 12 hours.
4. Internet: leave it **OFF** for the first run. Turn it ON only if the golden check says the package versions differ and you need `--install`. The pins are numpy 2.5.4, pandas 3.0.1, pyarrow 25.0.1, scipy 1.17.1, scikit-learn 1.9.0, pytest 9.0.2.
5. Paste these two lines into one cell, replacing `<dataset>` with the folder name from Part 1:

```
!python /kaggle/input/<dataset>/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --golden
!python /kaggle/input/<dataset>/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --full
```

6. Click **Run All**. Wait for the `--golden` part to finish first. `--golden` runs the same script that produced the laptop golden file (`tools/research/alpha/r3fix_2022_verify.py`, no arguments). It first builds the feature panel for 2010 to 2022 (run time not measured yet). Later years are not needed for the golden check. The gating table comes from that script's output. A second, informational line (`studies_chop.run(quick_years=[2022])`) follows; it does not decide PASS or FAIL.
7. **Golden check.** Read the line `GOLDEN OVERALL`. It must say PASS. The laptop values are:

| variant | laptop mean R | laptop n |
|---|---:|---:|
| A1d | -0.3513 | 10,508 |
| A5a | -0.1922 | 98 |
| A5c | -0.2506 | 115 |

   PASS means each mean R is within 0.005 and each n is equal. If it says FAIL, click **Stop** on the cell before `--full` starts. Send the printed table to the orchestrator. Do not trust the full run.
8. The `--full` part runs every year and saves a checkpoint per year. If the session stops, rerun the same cell in the same notebook session to resume. Checkpoints live in `/kaggle/working` and are lost when a new session starts, so a fresh session restarts from year 1.

If the notebook cannot find the path (Kaggle shows only `satmaps_r3_inputs.zip`), add this as the first cell instead, then run the two lines with `/kaggle/working/koreanguy/...` in place of the `/kaggle/input/<dataset>/koreanguy/...` prefix:

```
!unzip -q /kaggle/input/<dataset>/satmaps_r3_inputs.zip -d /kaggle/working
```

## Part 3: download the results

1. When the run finishes, open the notebook's **Output** tab on the right.
2. Click `outputs.zip` and download it.
3. On the laptop, unzip it to `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\diagnostics\cloud_runs\<date>\`, using today's date (for example `2026-11-09`). Keep the golden file `cloud_golden_2022_quick.json` there too. The orchestrator diffs the cloud output against the laptop from that folder.

## Colab variant (Google Colab, 12 GB RAM)

Colab has about 12 GB of RAM, so the full run may not fit. Upload the zip to Google Drive, mount Drive in a Colab cell with `from google.colab import drive; drive.mount('/content/drive')`, unzip it to `/content/koreanguy`, and run `python /content/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --r3c 2022` for one year at a time. The `--full` mode runs all years in one process and has not been tested under 12 GB. Panel building is also unverified at that size.

## What was not verified

- That Kaggle auto-extracts the uploaded zip. If it does not, use the unzip cell above.
- That the golden check passes on Kaggle. It has not been run there. The pe_forward exclusion does not affect the golden script's reads (it does not load that file).
- That a panel rebuilt for 2010 to 2022 matches the laptop's panel-2022, which was built from 2010 to 2026. Unverified.
- The informational `run(quick_years=[2022])` line uses a different code path and is not a pass criterion.
