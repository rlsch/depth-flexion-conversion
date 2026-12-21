#!/usr/bin/env python3
"""Tabulate simple_vo.py results next to Tables I/II of the paper.

Usage: compare_vo.py <dir with <label>_<feature>.json files>
Criterion (fixed before the first run): Flexion3x3 ATE lower than BA
horizontal ATE for each of AKAZE, ORB and SIFT (paper Table I: 3.99 vs
22.53, 5.20 vs 13.36, 7.65 vs 38.87 m). Last line: "PASS ..." or "FAIL ...".
"""
import json
import os
import sys

# Paper, Table I (ATE [m]) and Table II (RPE [m]), Multi-FoV synthetic scene.
PAPER_ATE = {"flexion3": {"akaze": 3.99, "orb": 5.20, "sift": 7.65},
             "ba_h": {"akaze": 22.53, "orb": 13.36, "sift": 38.87},
             "ba_v": {"akaze": 11.01, "orb": 7.44, "sift": 42.53},
             "color": {"akaze": 6.19, "orb": 4.89, "sift": 3.58}}
PAPER_RPE = {"flexion3": {"akaze": 47.22, "orb": 55.85, "sift": 54.74},
             "ba_h": {"akaze": 69.87, "orb": 49.62, "sift": 92.06},
             "ba_v": {"akaze": 57.97, "orb": 50.05, "sift": 71.96},
             "color": {"akaze": 56.11, "orb": 53.03, "sift": 51.36}}
FEATURES = ["akaze", "orb", "sift"]


def main():
    vo_dir = sys.argv[1]
    res = {}
    for label in PAPER_ATE:
        for feat in FEATURES:
            path = os.path.join(vo_dir, f"{label}_{feat}.json")
            if os.path.exists(path):
                with open(path, encoding="ascii") as handle:
                    res[(label, feat)] = json.load(handle)
    print("variant   feature  frames  ATE_ours  ATE_paper  RPE_ours  RPE_paper  failed_steps  median_matches")
    for label in PAPER_ATE:
        for feat in FEATURES:
            r = res.get((label, feat))
            if r is None:
                print(f"{label:9s} {feat:7s}  missing")
                continue
            print(f"{label:9s} {feat:7s}  {r['frames']:6d}  {r['ate_m']:8.2f}  {PAPER_ATE[label][feat]:9.2f}"
                  f"  {r['rpe_m']:8.2f}  {PAPER_RPE[label][feat]:9.2f}  {r['failed_steps']:12d}"
                  f"  {r['median_matches']:14.1f}")
    wins = []
    for feat in FEATURES:
        fx, ba = res.get(("flexion3", feat)), res.get(("ba_h", feat))
        wins.append(bool(fx and ba and fx["ate_m"] < ba["ate_m"]))
    verdict = "PASS" if all(wins) else "FAIL"
    detail = ", ".join(f"{f}:{'yes' if w else 'no'}" for f, w in zip(FEATURES, wins))
    print(f"{verdict} Flexion3x3 ATE < BA horizontal ATE ({detail})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
