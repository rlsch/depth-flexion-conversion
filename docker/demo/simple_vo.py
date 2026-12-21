#!/usr/bin/env python3
"""Simple monocular visual odometry as described in Sec. IV-B.1 of the paper.

The repository does not contain the authors' VO code; this is a
re-implementation from the paper's description: OpenCV feature detector
(AKAZE, ORB or SIFT with default parameters), knnMatch with Lowe's ratio
test, findEssentialMat with RANSAC and recoverPose between consecutive
frames. Monocular VO has no metric scale, so the length of each step is
taken from the ground truth (a choice the paper does not state).

Metrics follow the TUM RGB-D benchmark defaults the paper cites [8]:
ATE = RMSE of the translational residuals after a rigid (rotation +
translation, no scale) Horn alignment; RPE = mean translational error over
all frame pairs (random subset of 10000 pairs, as evaluate_rpe.py does when
there are more pairs than that; the seed is fixed here).

Usage:
  simple_vo.py --images <pattern with {:04d}> --gt groundtruth.txt
               --feature orb|akaze|sift [--first 1] [--last 2500]
               [--ratio 0.8] [--label name] [--json out.json]
"""
import argparse
import json
import sys

import cv2
import numpy as np

K = np.array([[329.115520046, 0.0, 320.0],
              [0.0, 329.115520046, 240.0],
              [0.0, 0.0, 1.0]])


def quat_to_rot(qx, qy, qz, qw):
    n = np.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
    qx, qy, qz, qw = qx / n, qy / n, qz / n, qw / n
    return np.array([
        [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
        [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
        [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])


def load_gt(path):
    poses = {}
    with open(path, "r", encoding="ascii") as handle:
        for line in handle:
            parts = line.split()
            if len(parts) != 8:
                continue
            idx = int(parts[0])
            vals = [float(v) for v in parts[1:]]
            pose = np.eye(4)
            pose[:3, :3] = quat_to_rot(*vals[3:])
            pose[:3, 3] = vals[:3]
            poses[idx] = pose
    return poses


def make_feature(name):
    if name == "orb":
        return cv2.ORB_create(), cv2.NORM_HAMMING
    if name == "akaze":
        return cv2.AKAZE_create(), cv2.NORM_HAMMING
    if name == "sift":
        return cv2.SIFT_create(), cv2.NORM_L2
    raise ValueError(name)


def load_gray8(path):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise FileNotFoundError(path)
    if img.ndim == 3:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    if img.dtype == np.uint16:
        img = (img // 257).astype(np.uint8)
    return img


def horn_align(model, data):
    """Rigid alignment of model onto data (both 3xN), TUM evaluate_ate.align."""
    model_zc = model - model.mean(1, keepdims=True)
    data_zc = data - data.mean(1, keepdims=True)
    w = model_zc @ data_zc.T
    u, _, vh = np.linalg.svd(w.T)
    s = np.eye(3)
    if np.linalg.det(u) * np.linalg.det(vh) < 0:
        s[2, 2] = -1
    rot = u @ s @ vh
    trans = data.mean(1, keepdims=True) - rot @ model.mean(1, keepdims=True)
    aligned = rot @ model + trans
    err = np.sqrt(np.sum((aligned - data) ** 2, axis=0))
    return err


def rpe_all_pairs(gt, est, max_pairs=10000, seed=0):
    n = len(gt)
    if n * n > max_pairs:
        rng = np.random.default_rng(seed)
        sel = rng.choice(n * n, size=max_pairs, replace=False)
        pairs = [(int(k) // n, int(k) % n) for k in sel]
    else:
        pairs = [(i, j) for i in range(n) for j in range(n)]
    errs = []
    for i, j in pairs:
        rel_gt = np.linalg.inv(gt[i]) @ gt[j]
        rel_est = np.linalg.inv(est[i]) @ est[j]
        err = np.linalg.inv(rel_gt) @ rel_est
        errs.append(np.linalg.norm(err[:3, 3]))
    return float(np.mean(errs))


def run(args):
    gt_all = load_gt(args.gt)
    ids = [i for i in range(args.first, args.last + 1) if i in gt_all]
    detector, norm = make_feature(args.feature)
    matcher = cv2.BFMatcher(norm)
    est = [gt_all[ids[0]].copy()]
    prev_kp, prev_des = detector.detectAndCompute(load_gray8(args.images.format(ids[0])), None)
    last_rel = np.eye(4)
    failures = 0
    n_matches = []
    for k in range(1, len(ids)):
        img = load_gray8(args.images.format(ids[k]))
        kp, des = detector.detectAndCompute(img, None)
        rel = None
        good = []
        if des is not None and prev_des is not None and len(kp) >= 8 and len(prev_kp) >= 8:
            for pair in matcher.knnMatch(prev_des, des, k=2):
                if len(pair) == 2 and pair[0].distance < args.ratio * pair[1].distance:
                    good.append(pair[0])
        n_matches.append(len(good))
        if len(good) >= 8:
            p_prev = np.float64([prev_kp[m.queryIdx].pt for m in good])
            p_cur = np.float64([kp[m.trainIdx].pt for m in good])
            ess, mask = cv2.findEssentialMat(p_prev, p_cur, K, cv2.RANSAC, 0.999, 1.0)
            if ess is not None and ess.shape == (3, 3):
                inl, rot, trans, _ = cv2.recoverPose(ess, p_prev, p_cur, K, mask=mask)
                if inl >= 5:
                    scale = np.linalg.norm(gt_all[ids[k]][:3, 3] - gt_all[ids[k - 1]][:3, 3])
                    t_cur_prev = np.eye(4)
                    t_cur_prev[:3, :3] = rot
                    t_cur_prev[:3, 3] = trans.ravel() * scale
                    rel = np.linalg.inv(t_cur_prev)
        if rel is None:
            failures += 1
            rel = last_rel
        last_rel = rel
        est.append(est[-1] @ rel)
        prev_kp, prev_des = kp, des
    gt = [gt_all[i] for i in ids]
    gt_xyz = np.array([p[:3, 3] for p in gt]).T
    est_xyz = np.array([p[:3, 3] for p in est]).T
    ate = float(np.sqrt(np.mean(horn_align(est_xyz, gt_xyz) ** 2)))
    rpe = rpe_all_pairs(gt, est)
    length = float(np.sum(np.linalg.norm(np.diff(gt_xyz, axis=1), axis=0)))
    result = {"label": args.label, "feature": args.feature, "frames": len(ids),
              "gt_length_m": round(length, 2), "ate_m": round(ate, 2),
              "rpe_m": round(rpe, 2), "failed_steps": failures,
              "median_matches": float(np.median(n_matches))}
    print("[vo] " + json.dumps(result), flush=True)
    if args.json:
        with open(args.json, "w", encoding="ascii") as handle:
            json.dump(result, handle)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--images", required=True)
    parser.add_argument("--gt", required=True)
    parser.add_argument("--feature", required=True, choices=["orb", "akaze", "sift"])
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=2500)
    parser.add_argument("--ratio", type=float, default=0.8)
    parser.add_argument("--label", default="")
    parser.add_argument("--json", default="")
    return run(parser.parse_args())


if __name__ == "__main__":
    sys.exit(main())
