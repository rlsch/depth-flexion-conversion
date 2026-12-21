#!/bin/bash
# Headless demo for "Converting Depth Images and Point Clouds for
# Feature-based Pose Estimation" (IROS 2023).
#
#  A. upstream test suite (ctest: unit tests + CLI tests of depth2x,
#     depth_filter, feature_extractor, keypoint_plotter, feature_performance)
#  B. bundled Multi-FoV frames (examples/Zhang): .depth -> range PNG (checked
#     against the authors' range_backup PNGs), Flexion 3x3 / 5x5 and the four
#     Bearing Angle variants; brightness / contrast / keypoint statistics
#     (abstract: Flexion images are "brighter, higher-contrast" than BA)
#  C. optional, if the Multi-FoV urban pinhole data is mounted at $FOV_DIR
#     (directories depth/, img/, info/groundtruth.txt): full 2500-frame
#     conversion and a simple monocular VO (re-implemented, see simple_vo.py)
#     with AKAZE, ORB and SIFT on Flexion 3x3, BA horizontal, BA vertical and
#     colour images; ATE/RPE compared with Table I / II of the paper.
#
# Environment: DEMO_OUT (output dir, default: a new temp dir), FOV_DIR
# (default /data/fov), FOV_LAST (last frame, default 2500), JOBS (default 3).
set -u
set -o pipefail

APPS=/project/build/src/apps
SRC=/project
DEMO_DIR=$(dirname "$(readlink -f "$0")")
OUT=${DEMO_OUT:-$(mktemp -d)}
FOV_DIR=${FOV_DIR:-/data/fov}
FOV_LAST=${FOV_LAST:-2500}
JOBS=${JOBS:-3}
export JOBS
mkdir -p "$OUT"
echo "[demo] output directory: $OUT"
fail=0

# ---------------------------------------------------------------- A. tests
echo "[demo] A. upstream ctest suite"
cd /project/build || exit 1
if ctest -j"$JOBS" -R "test_|fail_" . > "$OUT/ctest.log" 2>&1; then
    a_ok=1
else
    a_ok=0
    fail=1
fi
grep -E "tests passed|tests failed" "$OUT/ctest.log" | sed 's/^/[demo]   /'
grep -E "\*\*\*Failed|Not Run|Timeout" "$OUT/ctest.log" | sed 's/^/[demo]   /'

# ---------------------------------------------------------------- B. Zhang
echo "[demo] B. bundled Multi-FoV frames (examples/Zhang)"
Z="$OUT/zhang"
mkdir -p "$Z"
cp "$SRC/examples/Zhang/intrinsic.txt" "$Z/"
python3 "$DEMO_DIR/fov_depth_to_range.py" "$Z/range" "$SRC"/examples/Zhang/depth/*.depth
b_conv=1
for f in "$SRC"/examples/Zhang/range_backup/*.png; do
    diffpix=$(python3 -c 'import sys,cv2,numpy as np; a=cv2.imread(sys.argv[1],-1); b=cv2.imread(sys.argv[2],-1); print(int(np.count_nonzero(a!=b)))' "$f" "$Z/range/$(basename "$f")")
    echo "[demo]   $(basename "$f"): pixels differing from authors' range_backup: $diffpix"
    [ "$diffpix" = "0" ] || b_conv=0
done
conv() { # conv <subcommand> <outdir> [extra args...]
    local cmd=$1 dir=$2
    shift 2
    mkdir -p "$Z/$dir"
    "$APPS/depth2x" -c "$Z/intrinsic.txt" -t pinhole-range -m pinhole -f 0 \
        -i "$Z/range/img{:04d}_0.png" -s 1 -e 3 "$cmd" "$@" > "$Z/$dir.log" 2>&1
}
conv flexion flexion3 --output "$Z/flexion3/{:04d}.png" || fail=1
conv flexion_nxn flexion5 --neighbors 2 --output "$Z/flexion5/{:04d}.png" || fail=1
conv bearing ba_h --horizontal "$Z/ba_h/{:04d}.png" || fail=1
conv bearing ba_v --vertical "$Z/ba_v/{:04d}.png" || fail=1
conv bearing ba_d --diagonal "$Z/ba_d/{:04d}.png" || fail=1
conv bearing ba_ad --anti-diagonal "$Z/ba_ad/{:04d}.png" || fail=1
python3 "$DEMO_DIR/image_stats.py" \
    "flexion3x3=$Z/flexion3/*.png" "flexion5x5=$Z/flexion5/*.png" \
    "ba_horizontal=$Z/ba_h/*.png" "ba_vertical=$Z/ba_v/*.png" \
    "ba_diagonal=$Z/ba_d/*.png" "ba_antidiagonal=$Z/ba_ad/*.png" \
    | tee "$Z/stats.jsonl" | sed 's/^/[demo]   /'
b_stats=$(python3 - "$Z/stats.jsonl" <<'EOF'
import json, sys
rows = {}
with open(sys.argv[1], encoding="ascii") as fh:
    for line in fh:
        d = json.loads(line.split(" ", 1)[1])
        rows[d["label"]] = d
fx = rows["flexion3x3"]
ba = [v for k, v in rows.items() if k.startswith("ba_")]
ok = all(fx["mean"] > b["mean"] and fx["std"] > b["std"] for b in ba)
print(1 if ok else 0)
EOF
)
echo "[demo]   criterion B: range PNGs identical to range_backup=$b_conv;" \
     "Flexion3x3 mean and std above all four BA variants=$b_stats"
[ "$b_conv" = 1 ] && [ "$b_stats" = 1 ] || fail=1

# ---------------------------------------------------------------- C. VO
c_state="skipped (no data at $FOV_DIR)"
if [ -f "$FOV_DIR/info/groundtruth.txt" ] && [ -d "$FOV_DIR/depth" ]; then
    echo "[demo] C. Multi-FoV urban pinhole, frames 1..$FOV_LAST: conversion + simple VO"
    F="$OUT/fov"
    mkdir -p "$F"
    cp "$SRC/examples/Zhang/intrinsic.txt" "$F/"
    files=()
    for i in $(seq 1 "$FOV_LAST"); do files+=("$FOV_DIR/depth/$(printf 'img%04d_0.depth' "$i")"); done
    python3 "$DEMO_DIR/fov_depth_to_range.py" "$F/range" "${files[@]}" || fail=1
    fconv() {
        local cmd=$1 dir=$2
        shift 2
        mkdir -p "$F/$dir"
        "$APPS/depth2x" -c "$F/intrinsic.txt" -t pinhole-range -m pinhole -f 0 \
            -i "$F/range/img{:04d}_0.png" -s 1 -e "$FOV_LAST" "$cmd" "$@" > "$F/$dir.log" 2>&1
    }
    fconv flexion flexion3 --output "$F/flexion3/{:04d}.png" || fail=1
    fconv bearing ba_h --horizontal "$F/ba_h/{:04d}.png" || fail=1
    fconv bearing ba_v --vertical "$F/ba_v/{:04d}.png" || fail=1
    echo "[demo]   converted: flexion3=$(find "$F/flexion3" -name '*.png' | wc -l)" \
         "ba_h=$(find "$F/ba_h" -name '*.png' | wc -l) ba_v=$(find "$F/ba_v" -name '*.png' | wc -l)"
    mkdir -p "$F/vo"
    jobs_file="$F/vo/jobs.txt"
    : > "$jobs_file"
    for feat in akaze orb sift; do
        echo "flexion3 $F/flexion3/{:04d}.png $feat" >> "$jobs_file"
        echo "ba_h $F/ba_h/{:04d}.png $feat" >> "$jobs_file"
        echo "ba_v $F/ba_v/{:04d}.png $feat" >> "$jobs_file"
        echo "color $FOV_DIR/img/img{:04d}_0.png $feat" >> "$jobs_file"
    done
    # shellcheck disable=SC2016
    xargs -P "$JOBS" -L 1 sh -c 'python3 "$0" --images "$3" --gt "$1" --feature "$4" --last "$5" --label "$2" --json "$6/$2_$4.json" > "$6/$2_$4.log" 2>&1' \
        "$DEMO_DIR/simple_vo.py" "$FOV_DIR/info/groundtruth.txt" < <(sed "s|\$| $FOV_LAST $F/vo|" "$jobs_file") \
        || fail=1
    c_state=$(python3 "$DEMO_DIR/compare_vo.py" "$F/vo" | tee "$F/vo/summary.txt" | tail -n 1)
    sed 's/^/[demo]   /' "$F/vo/summary.txt"
    case "$c_state" in *PASS*) ;; *) fail=1 ;; esac
fi

echo "[demo] A ctest=$a_ok; B conversion+stats=$b_conv/$b_stats; C VO: $c_state"
if [ "$fail" = 0 ]; then
    echo "[demo] RESULT: PASS"
else
    echo "[demo] RESULT: FAIL"
fi
exit "$fail"
