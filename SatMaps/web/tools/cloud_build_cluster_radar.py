#!/usr/bin/env python3
"""Cloud rebuild of cluster_radar.json + alerts.json (15 Nov 2026, PAYLOAD_FRESHNESS_2026-11-15.md) from the daily price files.

cluster_radar.main() has no --out, so this calls its run_daily(upto, out_radar=, out_alerts=) with the cloud_build patches
(derived ETF list, private wide store, derived share counts). Seeds: run_daily reads the emergent-cluster tracking history from
its own previous output and merges new alert events into the previous alerts file, so both are first copied from --seed-dir
(default web/public/data: the checked-in 8 Nov files) into --out-dir, then rebuilt there. Nothing is written into web/public/data.

Usage: BHAV=<folder> python web/tools/cloud_build_cluster_radar.py --upto YYYY-MM-DD --out-dir <scratch> [--seed-dir <dir>]"""
import argparse, os, shutil, sys

H = os.path.dirname(os.path.abspath(__file__))
if H not in sys.path: sys.path.insert(0, H)
import cloud_build as CB  # noqa: E402


def build(upto, out_dir, seed_dir=None):
    if not os.environ.get('BHAV'): raise SystemExit('set BHAV to the folder that holds the bhavcopy files')
    CB._refuse_public_writes(['--out-dir', out_dir])
    os.makedirs(out_dir, exist_ok=True)
    seed_dir = seed_dir or CB.DATA
    out_r, out_a = os.path.join(out_dir, 'cluster_radar.json'), os.path.join(out_dir, 'alerts.json')
    for src, dst in ((os.path.join(seed_dir, 'cluster_radar.json'), out_r), (os.path.join(seed_dir, 'alerts.json'), out_a)):
        if os.path.realpath(src) != os.path.realpath(dst) and os.path.exists(src): shutil.copyfile(src, dst)
    CB.patch_store_and_shares(); CB.patch_etfs()
    import cluster_radar as CR
    radar, out, ev = CR.run_daily(upto, write=True, out_radar=out_r, out_alerts=out_a)
    print(f"cluster radar {out['meta']['session']}: " + ", ".join(f"{k} {v['ranked']} ranked" for k, v in out['lenses'].items())
          + f", micro {len(out['microClusters'])}, events {len(ev)} -> {out_dir}")
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--upto', required=True); ap.add_argument('--out-dir', required=True); ap.add_argument('--seed-dir')
    a = ap.parse_args(); build(a.upto, a.out_dir, a.seed_dir)
