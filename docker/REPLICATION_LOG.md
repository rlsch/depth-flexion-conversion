---
venue: IROS
year: 2023
repo: rlsch__depth-conversions
url: https://github.com/rlsch/depth-conversions
commit: e7c8c3b
paper: Converting Depth Images and Point Clouds for Feature-Based Pose Estimation
languages: C++17, Python, Bash
ros: none
upstream_docker: Dockerfile works (Ubuntu 22.04, OpenCV 4.3.0 + contrib nonfree from source; 49/49 ctest in the build)
replication_files: docker/Dockerfile.demo, docker/demo/run_demo.sh, docker/demo/fov_depth_to_range.py, docker/demo/simple_vo.py, docker/demo/compare_vo.py, docker/demo/image_stats.py
base_image: "osrr/rlsch__depth-conversions:project (the upstream Dockerfile's project stage, FROM ubuntu:22.04)"
gpu_required: "no"
data: bundled examples/Zhang (3 Multi-FoV frames) + downloaded Multi-FoV urban canyon pinhole dataset (depth maps 2.2 GB, colour images 1.5 GB, info 94 kB; https://rpg.ifi.uzh.ch/fov.html)
demo: ctest; bundled Multi-FoV frames to Flexion and four Bearing Angle images with brightness/contrast statistics; optional 2500-frame Multi-FoV conversion and a re-implemented simple monocular VO (AKAZE/ORB/SIFT) on Flexion3x3, BA horizontal, BA vertical and colour, ATE/RPE next to Tables I/II
run_command: "docker build --target project -t osrr/rlsch__depth-conversions:project . && docker build -f docker/Dockerfile.demo -t osrr/rlsch__depth-conversions:demo . && docker run --rm -v <fov>:/data/fov:ro osrr/rlsch__depth-conversions:demo"
result: partial
result_detail: "ctest 49/49; bundled .depth->range bit-identical to the authors' PNGs; Multi-FoV 2500 frames, own simple VO: Flexion3x3 ATE 3.77/7.96/7.45 m (AKAZE/ORB/SIFT; paper Table I 3.99/5.20/7.65) beats BA horizontal 13.98/9.23/19.86 (paper 22.53/13.36/38.87), colour SIFT 3.58 m = paper 3.58; brightness criterion FAIL (Flexion mean 160.3 < BA vertical 169.6 and BA diagonal 166.2; std higher than all BA); RPE not comparable; demo prints RESULT: FAIL"
fixes: none needed in upstream (Dockerfile builds and tests pass); added a vectorised copy of the authors' .depth-to-PNG script (their per-pixel loop is too slow for 2500 frames); re-implemented the paper's simple VO and TUM ATE/RPE (not in the repo)
image_size: 4.52 GB (demo as tested; see the note on chown below), 3.36 GB (project stage), 236 MB (upstream final)
build_minutes: 16
work_minutes: 130
date: "2026-12-21"
---

## Summary

The repository holds the C++ conversion library and CLI tools of the paper
(depth/range → Flexion images, the paper's method, and Bearing Angle (BA)
images, the baseline). The upstream Dockerfile builds unchanged (OpenCV 4.3.0
+ contrib/nonfree from source) and its 49 ctest tests pass. The repository does
**not** contain the paper's visual-odometry (VO) code or its ORB-SLAM3 setup,
so I re-implemented the "simple odometry algorithm" from its description
(Sec. IV-B.1) and ran it on the full public Multi-FoV urban canyon pinhole
dataset (2500 frames), the paper's synthetic scene for Tables I–III.

With that VO, Flexion3×3 beats BA horizontal on ATE for AKAZE, ORB and SIFT
(pre-stated criterion C: PASS), and several ATEs land close to Table I
(Flexion3×3 AKAZE 3.77 vs 3.99 m, SIFT 7.45 vs 7.65 m; colour SIFT 3.58 vs
3.58 m). Not everything matches: Flexion3×3 ORB is worse than in the paper
(7.96 vs 5.20 m), BA vertical ORB is much worse (14.92 vs 7.44 m), and my RPE
is not the paper's RPE. The second pre-stated check (B, "brighter,
higher-contrast" than BA, abstract) fails on the bundled frames: Flexion3×3
has a higher grey-value standard deviation than all four BA variants, but a
lower mean than BA vertical and BA diagonal. The demo therefore prints
`[demo] RESULT: FAIL`. Result: **partial** (own VO re-implementation with
choices the paper does not state; one of two criteria fails; SURF,
ORB-SLAM3 (Table III) and TUM RGB-D (Tables V–VIII) not run).

## Repository

- `src/include/sens_loc/`, `src/lib/`: conversion library (pinhole and
  equirectangular camera models, depth↔range, BA, Flexion, curvature).
- `src/apps/`: `depth2x` (conversions; `flexion`, `flexion_nxn --neighbors k`,
  `bearing --horizontal/--vertical/--diagonal/--anti-diagonal`, `-f 0` for
  8-bit output), `depth_filter`, `feature_extractor`, `keypoint_plotter`,
  `feature_performance`.
- `src/unittest/` (doctest), `src/test/` (shell CLI tests): 49 ctest tests.
- `examples/`: Zhang (3 Multi-FoV `.depth` frames plus the authors' converted
  `range_backup/*.png`), blender, kinect, laserscan sample images and scripts.
- Upstream `Dockerfile` (3 stages: toolchain with OpenCV 4.3.0, project build
  and tests, final image with `depth2x` and `depth_filter` only).
- No VO/SLAM evaluation code, no result files.

## Steps

1. Read README, `docs/examples.md`, `examples/*`, build scripts; got the paper
   (arXiv 2310.14924) and extracted its text. Target: Table I (ATE of simple VO
   on the Multi-FoV synthetic scene), plus the abstract's brightness/contrast
   claim on the bundled frames. Table III (ORB-SLAM3) and Tables V–VIII (TUM
   RGB-D + ORB-SLAM3) need ORB-SLAM3 configured as the authors did; not in
   the repo, not attempted.
2. **Pass criterion, written before the first run** (kept unchanged,
   `criterion.txt`):
   - A. upstream ctest all pass in the image.
   - B. my `.depth`→range converter reproduces the authors' `range_backup`
     PNGs exactly, and Flexion3×3 8-bit images have a higher mean **and**
     higher std than each of the four BA variants.
   - C. (if the data download completes) re-implemented simple VO on all
     2500 frames: Flexion3×3 ATE < BA horizontal ATE for each of AKAZE, ORB,
     SIFT (Table I: 3.99/22.53, 5.20/13.36, 7.65/38.87 m; 42.53 was written here at first, a
     misread of the table, see the note at the end). Absolute numbers
     are reported but not part of the criterion.
3. Upstream Dockerfile built unchanged:
   `docker build -t osrr/rlsch__depth-conversions:upstream .`
   (15 min 18 s on 3 CPUs). Build log: `100% tests passed, 0 tests failed out of 49`. The final stage
   only ships `depth2x` and `depth_filter`, so the demo is layered on the
   `project` stage (`--target project`, cached), which keeps the build tree.
4. `docker/Dockerfile.demo`: adds `python3-pip`, `numpy==1.26.4`,
   `opencv-contrib-python-headless==4.5.5.64` (the OpenCV version the paper's
   VO used, Sec. IV-B.1), the demo scripts, and a non-root user `demo` that
   owns `/project/build` (ctest writes there). Built in 24 s.
5. `fov_depth_to_range.py`: vectorised version of
   `examples/Zhang/scripts/convert_raw_to_img.py` (same 80× scaling, `1e+12`
   → 0, same `np.rint(...).astype(np.uint16)` cast). Checked on the three
   bundled frames: 0 differing pixels against the authors'
   `range_backup/img000{1,2,3}_0.png`.
6. `simple_vo.py` (re-implementation, not authors' code): OpenCV detector with
   default parameters, `BFMatcher.knnMatch(k=2)` with Lowe ratio 0.8,
   `findEssentialMat(RANSAC, 0.999, 1.0)`, `recoverPose`, consecutive frames,
   step length taken from the ground truth (monocular VO has no scale; the
   paper does not say how it handled scale), last motion reused if a step
   fails. Metrics as the TUM tools [8] by default: ATE = RMSE after a rigid
   Horn alignment (no scale); RPE = mean translational error over 10000
   random frame pairs (all-pairs mode of `evaluate_rpe.py`, fixed seed).
   The converted images are written 8-bit by `depth2x -f 0` (paper: "mapped
   to 8 bit grayscale"); colour images converted to grey.
7. Smoke test on frames 1–200 (pipeline check only, not reported as a result).
8. Downloaded the Multi-FoV pinhole depth maps (2.2 GB), images (1.5 GB) and
   info (94 kB) from https://rpg.ifi.uzh.ch/fov.html (HTTP 301 to the current
   host, `curl -L`), unpacked to `<fov>/{depth,img,info}`.
9. Full run 1 (29 min 46 s on 3 CPUs), full run 2 (30 min 1 s), identical
   output. Logs `run_full1.log`, `run_full2.log`, `run_bundled1.log` were
   kept locally; the converted images and per-run JSON files were deleted
   afterwards (the tables above are the full output).

## Result

Bundled part (run 1, `run_full1.log`, identical in run 2 and in the
bundled-only run `run_bundled1.log`):

```
[demo]   100% tests passed, 0 tests failed out of 49
[convert] 3 depth files -> /out/zhang/range; pixels above 65535 (wrapped as upstream): 146
[demo]   img0001_0.png: pixels differing from authors' range_backup: 0
[demo]   img0002_0.png: pixels differing from authors' range_backup: 0
[demo]   img0003_0.png: pixels differing from authors' range_backup: 0
[demo]   [stats] {"label": "flexion3x3", "images": 3, "mean": 160.27, "std": 83.78, ... "akaze_kp": 1068.3}
[demo]   [stats] {"label": "flexion5x5", "images": 3, "mean": 155.39, "std": 85.28, ... "akaze_kp": 996.0}
[demo]   [stats] {"label": "ba_horizontal", "images": 3, "mean": 129.69, "std": 64.51, ... "akaze_kp": 646.0}
[demo]   [stats] {"label": "ba_vertical", "images": 3, "mean": 169.63, "std": 61.85, ... "akaze_kp": 370.7}
[demo]   [stats] {"label": "ba_diagonal", "images": 3, "mean": 166.22, "std": 70.49, ... "akaze_kp": 901.0}
[demo]   [stats] {"label": "ba_antidiagonal", "images": 3, "mean": 87.0, "std": 68.23, ... "akaze_kp": 853.0}
[demo]   criterion B: range PNGs identical to range_backup=1; Flexion3x3 mean and std above all four BA variants=0
```

Multi-FoV, all 2500 frames (482.6 m), run 1 (`run_full1.log` lines 19–34):

```
variant   feature  frames  ATE_ours  ATE_paper  RPE_ours  RPE_paper  failed_steps  median_matches
flexion3  akaze      2500      3.77       3.99      7.76      47.22             0           830.0
flexion3  orb        2500      7.96       5.20     11.40      55.85            20           288.0
flexion3  sift       2500      7.45       7.65     10.56      54.74             0           392.0
ba_h      akaze      2500     13.98      22.53     26.94      69.87             7           517.0
ba_h      orb        2500      9.23      13.36     14.21      49.62            10           278.0
ba_h      sift       2500     19.86      38.87     30.54      92.06             2           251.0
ba_v      akaze      2500     12.88      11.01     16.28      57.97             2           324.0
ba_v      orb        2500     14.92       7.44     19.70      50.05             8           296.0
ba_v      sift       2500     12.24      42.53     19.53      71.96             0           162.0
color     akaze      2500      3.30       6.19      6.07      56.11            11           492.0
color     orb        2500      5.59       4.89      8.69      53.03            14           354.0
color     sift       2500      3.58       3.58      6.29      51.36             0           816.0
PASS Flexion3x3 ATE < BA horizontal ATE (akaze:yes, orb:yes, sift:yes)
[demo] A ctest=1; B conversion+stats=1/0; C VO: PASS Flexion3x3 ATE < BA horizontal ATE (akaze:yes, orb:yes, sift:yes)
[demo] RESULT: FAIL
```

Run 2 (`run_full2.log`, 30 min 1 s): every `[demo]`/`[convert]` line is
identical to run 1 (checked with `diff`); the pipeline is deterministic
(default detectors, OpenCV's fixed RANSAC seed, fixed RPE pair seed).

Paper vs ours, ATE [m] (paper: Table I; ours: run 1):

| Variant | AKAZE paper / ours | ORB paper / ours | SIFT paper / ours |
| --- | --- | --- | --- |
| Flexion3×3 | 3.99 / 3.77 | 5.20 / 7.96 | 7.65 / 7.45 |
| BA horizontal | 22.53 / 13.98 | 13.36 / 9.23 | 38.87 / 19.86 |
| BA vertical | 11.01 / 12.88 | 7.44 / 14.92 | 42.53 / 12.24 |
| Colour | 6.19 / 3.30 | 4.89 / 5.59 | 3.58 / 3.58 |

Criteria: A PASS (49/49), B FAIL (conversion exact; Flexion3×3 std above all
BA variants, mean above BA horizontal and antidiagonal but below BA vertical
169.63 and BA diagonal 166.22), C PASS (Flexion3×3 < BA horizontal for all
three features). The paper's ordering for these variants is reproduced:
Flexion3×3 has a lower ATE than both BA horizontal and BA vertical for all
three features (paper: the same). Colour SIFT gives 3.58 m in both (best value of the paper's Table I); in our
run colour AKAZE (3.30 m) is lower still and also beats Flexion3×3 AKAZE
(3.77 m), while in the paper Flexion3×3 AKAZE (3.99) beats colour AKAZE (6.19).

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/rlsch__depth-conversions.git
cd rlsch__depth-conversions
docker build --target project -t osrr/rlsch__depth-conversions:project .
docker build -f docker/Dockerfile.demo -t osrr/rlsch__depth-conversions:demo .
# bundled data only (ctest + conversions + statistics), ~15 s
docker run --rm osrr/rlsch__depth-conversions:demo
# full VO experiment: download from https://rpg.ifi.uzh.ch/fov.html
#   rpg_urban_pinhole_depthmaps.tar.gz, rpg_urban_pinhole_data.tar.gz, rpg_urban_pinhole_info.tar.gz
mkdir -p <fov>
tar xzf rpg_urban_pinhole_depthmaps.tar.gz -C <fov> --strip-components=1   # -> <fov>/depth
tar xzf rpg_urban_pinhole_data.tar.gz -C <fov> --strip-components=1        # -> <fov>/img
tar xzf rpg_urban_pinhole_info.tar.gz -C <fov>                             # -> <fov>/info
docker run --rm -v <fov>:/data/fov:ro osrr/rlsch__depth-conversions:demo   # ~30 min on 3 CPUs
```

Optional: `-e DEMO_OUT=/out -v <out>:/out` keeps the converted images and
per-run JSON; `-e FOV_LAST=200` runs only the first 200 frames; `-e JOBS=n`
sets the number of parallel VO runs and ctest jobs (default 3).

## Limitations / notes

- **The VO is mine, not the authors'.** The repository has no odometry or
  evaluation code. Unstated choices: step scale from ground truth, Lowe ratio
  0.8, RANSAC threshold 1 px, every frame used, failure handling (reuse last
  motion), how colour was turned to grey. Numbers that match Table I to within
  a few percent (Flexion3×3 AKAZE/SIFT, colour SIFT) may be partly luck;
  others differ by a factor of 2 (BA vertical ORB, BA horizontal SIFT).
- **RPE is not comparable.** My RPE (mean over random all-frame pairs,
  TUM `evaluate_rpe.py` default mode) gives 6–31 m; the paper's Table II gives
  47–110 m, larger than its ATE, which my reading of "default implementation
  of [8]" does not reproduce. Which RPE setting (delta, pairs, units) was used
  in Table II? Not confirmed.
- **Not run:** SURF (the pip OpenCV build has no nonfree; the C++ build in the
  image has SURF), Flexion 5×5–13×13, Flexion angle/normalized and BA
  diagonal/antidiagonal in the VO, Table III (ORB-SLAM3 on the synthetic
  scene) and Tables V–VIII (ORB-SLAM3 on TUM RGB-D), which need the authors'
  ORB-SLAM3 configuration.
- **Brightness claim (B) fails** under my measure (mean/std of all 8-bit
  pixels of the 3 bundled frames, `depth2x -f 0`). Flexion3×3 has the highest
  contrast (std 83.8 vs 61.9–70.5) and the most AKAZE keypoints (1068 vs
  371–901), but BA vertical (169.6) and BA diagonal (166.2) are brighter on
  average than Flexion3×3 (160.3). The paper's Fig. 10 compares Flexion with
  BA horizontal only, against which Flexion is brighter (160.3 vs 129.7).
- **uint16 overflow in the authors' depth-to-PNG script:** range values
  above 819 m (×80 > 65535) wrap around (`astype(np.uint16)`), giving false
  near ranges: 146 pixels in the 3 bundled frames (also present in the
  authors' `range_backup` PNGs, which match bit for bit) and 217375 pixels
  (0.03 %) over 2500 frames. I kept the upstream behaviour; clipping would be
  the obvious fix (`examples/Zhang/scripts/convert_raw_to_img.py`, last line
  of `main`).
- The demo image is 4.52 GB: the `project` stage (3.36 GB, with OpenCV and
  the build tree) plus ~1.1 GB from `chown -R` of `/project/build` for the
  non-root user. After the run, `docker/Dockerfile.demo` was changed to chown
  only the files ctest writes to (all but executables, `.o` and `.a` files,
  ~0.14 GB instead of ~0.94 GB); 49/49 ctest as uid 1000 was checked with that
  ownership in a container of the `project` image (the demo image itself
  was not rebuilt for this log).
- `WITH_AVX2=ON` is the upstream default in `scripts/ci/normal_build.bash`;
  binaries need an AVX2 CPU.
- Data: the Multi-FoV dataset (3.7 GB compressed, 5.6 GB depth text files
  unpacked) was kept locally for reruns; KITTI and TUM RGB-D not
  used.

## Reviewer note (2026-12-21)

Checked: `run_full1.log` and `run_full2.log` both show `100% tests passed, 0 tests failed out of 49`, criterion B `range PNGs identical … =1; Flexion3x3 mean and std above all four BA variants=0`, criterion C PASS for AKAZE/ORB/SIFT, and `[demo] RESULT: FAIL`; apart from timing lines the two logs agree. The overflow is real: `examples/Zhang/scripts/convert_raw_to_img.py:24` writes `80. * val` and line 36 casts with `np.rint(img).astype(np.uint16)`, so ranges above 819 m wrap.

The result stays `partial`: the library builds, its tests pass and the conversion reproduces the authors' PNGs exactly, but the repo has no VO or ORB-SLAM3 code, so the VO comparison uses the agent's own simple VO with unstated choices (including ground-truth step scale), the brightness criterion failed, RPE is not comparable, and Tables III and V–VIII were not run.

Correction (2026-12-21): the paper values for the SIFT column of the BA rows were misread from Table I/II at first (one row off, because Flexion_normalized has no SIFT entry). From the PDF: BA horizontal SIFT ATE 38.87 m, RPE 92.06 m; BA vertical SIFT ATE 42.53 m, RPE 71.96 m. The tables above and `docker/demo/compare_vo.py` now use these values; the run outputs quoted above were edited in those two cells only. Our own numbers and the criterion C verdict (which compares only our runs) are unchanged.
