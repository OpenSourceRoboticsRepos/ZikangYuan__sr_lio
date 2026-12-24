#!/usr/bin/env python3
"""Score SR-LIO trajectories with the metric of the paper (Table III).

usage: evaluate.py <data> <out> <sequence> [...]

ATE: RMSE of the position after a rigid alignment without scale. The ground truth (TUM format, from
the SR-LIO authors) is interpolated at the time of each pose; poses outside it are not scored.
"""
import os
import sys

import numpy as np

# scans in the bag, then Table III "Ours" and Table V "Ours w/o sweep reconstruction" in metres
PAPER = {
    "urban08": (3051, 0.92, 0.95),
    "utbm_1": (9259, 7.70, 10.74),
    "utbm_2": (9590, 16.28, 16.98),
    "utbm_3": (7188, 8.42, 9.94),
}
LIMIT = 1.25
MIN_POSES = 0.95
MAX_GAP = 1.0


def align(est, ref):
    """Rigid transform (rotation, translation) that maps est onto ref with least squares."""
    mean_e, mean_r = est.mean(axis=0), ref.mean(axis=0)
    u, _, vt = np.linalg.svd((ref - mean_r).T.dot(est - mean_e))
    sign = np.diag([1.0, 1.0, np.sign(np.linalg.det(u.dot(vt)))])
    rot = u.dot(sign).dot(vt)
    return rot, mean_r - rot.dot(mean_e)


def score(poses, truth):
    """Return ATE, its horizontal part and the number of scored poses."""
    times = poses[:, 0]
    after = np.searchsorted(truth[:, 0], times)
    inside = (after > 0) & (after < len(truth))
    after = after[inside]
    short = truth[after, 0] - truth[after - 1, 0] <= MAX_GAP
    times, est = times[inside][short], poses[inside][short][:, 1:4]
    ref = np.column_stack([np.interp(times, truth[:, 0], truth[:, i]) for i in (1, 2, 3)])
    rot, trans = align(est, ref)
    err = est.dot(rot.T) + trans - ref
    return (np.sqrt((err ** 2).sum(axis=1).mean()),
            np.sqrt((err[:, :2] ** 2).sum(axis=1).mean()), len(est))


def main():
    """Score each sequence and print the result."""
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    data, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    cut = int(os.environ.get("SWEEP_CUT", "0")) or 2
    good = True
    for name in names:
        scans, ours, without = PAPER[name]
        paper = without if cut == 1 else ours
        path = os.path.join(out, name, "pose.txt")
        if not os.path.exists(path):
            print("[demo] {}: no poses".format(name))
            good = False
            continue
        poses = np.loadtxt(path, ndmin=2)
        truth = np.loadtxt(os.path.join(data, name + "_gt.txt"))
        ate, flat, scored = score(poses, truth)
        share = len(poses) / (scans * cut)
        passed = share >= MIN_POSES and ate <= LIMIT * paper
        good = good and passed
        print("[demo] {}: ATE {:.2f} m, paper {:.2f} ({:+.0%}), limit {:.2f}: {}".format(
            name, ate, paper, ate / paper - 1, LIMIT * paper, "ok" if passed else "NOT MET"))
        print("[demo] {}: {} poses for {} scans x {} ({:.1%}), {} scored, largest gap {:.2f} s; "
              "horizontal ATE {:.2f} m".format(name, len(poses), scans, cut, share, scored,
                                               np.diff(poses[:, 0]).max(), flat))
    print("[demo] RESULT: {}".format("PASS" if good else "FAIL"))


if __name__ == "__main__":
    main()
