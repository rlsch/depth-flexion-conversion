#!/usr/bin/env python3
"""Brightness / contrast / keypoint statistics of converted images.

Usage: image_stats.py <label>=<glob> [<label>=<glob> ...]
Prints one line per label: mean and standard deviation of the 8-bit grey
values (all pixels), the same for non-zero pixels, and the mean number of
default ORB and AKAZE keypoints per image. Output as JSON lines "[stats] {...}".
"""
import glob
import json
import sys

import cv2
import numpy as np


def gray8(path):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img.ndim == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if img.dtype == np.uint16:
        img = (img // 257).astype(np.uint8)
    return img


def main():
    orb = cv2.ORB_create()
    akaze = cv2.AKAZE_create()
    for arg in sys.argv[1:]:
        label, pattern = arg.split("=", 1)
        files = sorted(glob.glob(pattern))
        if not files:
            print(f"[stats] {label}: no files for {pattern}")
            return 1
        imgs = [gray8(f) for f in files]
        allpix = np.concatenate([i.ravel() for i in imgs]).astype(np.float64)
        nz = allpix[allpix > 0]
        res = {"label": label, "images": len(files),
               "mean": round(float(allpix.mean()), 2),
               "std": round(float(allpix.std()), 2),
               "mean_nonzero": round(float(nz.mean()), 2) if nz.size else 0.0,
               "std_nonzero": round(float(nz.std()), 2) if nz.size else 0.0,
               "orb_kp": round(float(np.mean([len(orb.detect(i, None)) for i in imgs])), 1),
               "akaze_kp": round(float(np.mean([len(akaze.detect(i, None)) for i in imgs])), 1)}
        print("[stats] " + json.dumps(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
