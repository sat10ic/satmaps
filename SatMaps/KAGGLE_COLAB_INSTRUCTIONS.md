# Running the SatMaps backtests on Kaggle or Colab — owner instructions

Written 2026-11-08. Everything here is done on websites with your own login. No API token, no command line on your side. Nothing in the bundle is personal: it is public NSE market data plus the research code.

## 0. What this does and why

- The R3 chop study (16 years, 7 million daily bars, 36 entry/exit variants, FDR) needs about 3 GB of RAM for five hours. This laptop cannot give it that while the desktop app and feeds run, so the study now runs on Kaggle's free machines (30 GB RAM, up to 12 h per session).
- The code is the same code as on the laptop. The cloud run is trusted only after it reproduces the laptop's 2022 numbers (the "golden check"). Until that line says PASS, no cloud result is used.
- What you upload: one zip (193.6 MB). What you get back: one zip of results (JSON tables, reports, checkpoints) that I diff against the laptop and file into the study.

## 1. Files

| what | where on the laptop |
|---|---|
| Upload zip | `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\cloud_bundle\satmaps_r3_inputs.zip` |
| List of every file inside it, with sizes | `...\cloud_bundle\BUNDLE_MANIFEST.md` |
| Notebook (optional; the two lines below are enough) | `SatMaps\tools\research\cloud\kaggle\kaggle_notebook.ipynb` |
| Where results go after download | `SatMaps\design\data\diagnostics\cloud_runs\<date>\` |

Inside the zip (public only): NSE daily bars 2010–2026, index bars, NSE master lists, bulk/block deals, shareholding patterns, FII/DII cash snapshot, F&O participant open interest, price bands, results dates, VIX, macro series, regime history, and the research code. Not inside: the 1.1 GB feature panel (rebuilt there from the bars), your positions, decisions, ledgers, track record, broker or token files (none are inputs; a deny-list in the packing script refuses them by name).

## 2. Kaggle, step by step (first time ~15 minutes of clicking, then waiting)

**A. Create the private dataset**
1. kaggle.com → sign in → left menu **Datasets** → **+ New Dataset**.
2. Drag `satmaps_r3_inputs.zip` into the upload box.
3. Title: `satmaps-r3-inputs`. Visibility: **Private**. Click **Create**. Wait for "Dataset created".
4. Note the dataset's folder name (shown on its page; usually `satmaps-r3-inputs`).

**B. Create the notebook**
1. Left menu **Code** → **+ New Notebook**.
2. Right panel → **Add Input** → **Your Datasets** → add `satmaps-r3-inputs`.
3. Right panel → **Session options**: Accelerator **None** (CPU), Internet **Off** for the first run, Persistence **Files only** (keeps checkpoints if the session restarts).
4. In the first cell paste exactly, replacing `<dataset>` with the folder name from A4:

```
!python /kaggle/input/<dataset>/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --golden
```

5. Click **Run** (the ▶ on the cell). This builds the feature panel for 2010–2022 (expect 20–60 minutes, unmeasured), then runs the 2022 verification script.

**C. Read the golden check (the only thing you must read)**
Scroll the cell output to the line `GOLDEN OVERALL:`. The table above it must show:

| variant | mean R | n |
|---|---:|---:|
| A1d | −0.3513 | 10,508 |
| A5a | −0.1922 | 98 |
| A5c | −0.2506 | 115 |

- `PASS` → go to D.
- `FAIL` → stop. Copy the printed table into chat to me. Do not run the full study. (Likely causes: package version differs → rerun with Internet **On** and `--golden --install`; or the rebuilt panel differs from the laptop's → my problem, not yours.)

**D. Run the full study**
1. Add a second cell:

```
!python /kaggle/input/<dataset>/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --full
```

2. Run it. Expect 2–5 hours. Each finished year is checkpointed; if the session dies, run the same cell again in the same notebook and it resumes.
3. Optional, for the teacher-exit study (R3c) one year at a time: `--r3c 2022` (any year 2011–2026).

**E. Download**
1. Notebook → **Output** tab (right panel) → `outputs.zip` → download.
2. Unzip into `C:\Users\satta\Downloads\koreanguy\SatMaps\design\data\diagnostics\cloud_runs\<today's date>\`.
3. Tell me in chat. I diff `chop_edge_studies_2026-11-04.json` and the report against the laptop, record the result on the build graph, and only then anything downstream uses it.

If Kaggle shows only the zip and not a `koreanguy/` folder under `/kaggle/input/<dataset>/`, run this first and then use `/kaggle/working/koreanguy/...` in place of `/kaggle/input/<dataset>/koreanguy/...`:

```
!unzip -q /kaggle/input/<dataset>/satmaps_r3_inputs.zip -d /kaggle/working
```

## 3. Colab variant (only if Kaggle is unavailable)

Colab free gives ~12 GB RAM, which is not enough for `--full` in one process. Use it per year:
1. Upload the zip to Google Drive (private by default).
2. New Colab notebook, cell 1: `from google.colab import drive; drive.mount('/content/drive')` then `!unzip -q "/content/drive/MyDrive/satmaps_r3_inputs.zip" -d /content`.
3. `!python /content/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --golden` → must PASS.
4. `!python /content/koreanguy/SatMaps/tools/research/cloud/kaggle/run_cloud.py --r3c 2022` one year at a time; download `/content/outputs.zip` after each.

## 4. Rules that protect you

- Never paste a Kaggle API token, Dhan token, or any password into a notebook or into chat. Nothing here needs one.
- Keep the dataset **Private**. The data is public, but the research code is yours.
- Internet **Off** unless the golden check asks for `--install`.
- The cloud never writes back to the laptop. You download, I diff. If a cloud number disagrees with the laptop and the golden check passed, the laptop is the one in question, not the cloud, and I say so in the diff note.

## 5. Working away from the laptop for two weeks

This Kaggle path covers the heavy backtests. For everything else (code, studies on the results, UI) the path is a **private GitHub repo + Claude Code web** (claude.ai/code or the phone app's Code tab):
- The existing remote `github.com/sat10ic/koreanguy` is **public** today and carries a 4.9 GB history that `Likely:` contains files over GitHub's 100 MB limit. Recommended: a **new private repo seeded with a snapshot** of the current tree (big data already ignored). I prepare the push; you say "commit and push" and I do it once.
- What pauses while the laptop is off: the nightly NSE refresh and the Dhan live feed (NSE blocks datacenter IPs, `Likely:`; the Dhan token is personal). Studies and UI work continue in the cloud; EOD data resumes when the laptop is back.

## 6. Status of this path (8 Nov 2026)

- Bundle built and dry-checked (zip integrity, no personal names, no panel parquet, golden numbers embedded match the laptop JSON, all code compiles). Certain.
- Not yet run on Kaggle. `Unverified:` panel rebuild matches the laptop panel byte-for-byte; that is exactly what the golden check tests.
- Board node: `CLOUD_BACKTEST_REPO` in `design/build_graph_v2.json`.
