#!/usr/bin/env python3
"""Convert Multi-FoV ".depth" text files into 16-bit range PNGs.

Vectorised equivalent of examples/Zhang/scripts/convert_raw_to_img.py:
every value is the euclidean distance along the ray, "1e+12" (sky) becomes
0, values are multiplied by 80 and rounded to uint16, exactly as upstream.

Usage: fov_depth_to_range.py <out_dir> <file.depth> [<file.depth> ...]
Output name: <out_dir>/<basename without .depth>.png
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np

WIDTH, HEIGHT = 640, 480


def convert(args):
    depth_file, out_dir = args
    with open(depth_file, "r", encoding="ascii") as handle:
        values = np.array(handle.read().split(), dtype=np.float64)
    values[values >= 1e11] = 0.0
    img = (80.0 * values).reshape(HEIGHT, WIDTH)
    # Same cast as upstream (np.rint(img).astype(np.uint16)); count overflows.
    overflow = int(np.count_nonzero(np.rint(img) > 65535))
    name = os.path.basename(depth_file)[:-len(".depth")] + ".png"
    cv2.imwrite(os.path.join(out_dir, name), np.rint(img).astype(np.uint16))
    return overflow


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    jobs = [(f, out_dir) for f in sys.argv[2:]]
    workers = int(os.environ.get("JOBS", "3"))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        overflow = sum(pool.map(convert, jobs, chunksize=8))
    print(f"[convert] {len(jobs)} depth files -> {out_dir}; "
          f"pixels above 65535 (wrapped as upstream): {overflow}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
