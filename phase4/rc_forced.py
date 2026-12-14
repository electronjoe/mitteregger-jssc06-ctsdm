"""Predeclared active-RC forced comparisons, including the withheld record."""
import csv
import hashlib
import json
from math import cos
from pathlib import Path

import numpy as np

from .rc_core import (D, T, W, Drive, Solver, pair_deck, preload, probes,
                      response, sample, simulate)


GATE = 1e-5
DEST = Path("results/phase4")
STIMULUS = Path("phase4/words.csv")


def rows_to_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def to_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, sort_keys=True)+"\n")


def blind():
    with STIMULUS.open() as f:
        j = np.array([int(row["j"]) for row in csv.DictReader(f)])
    if j.shape != (64,) or min(j) < 0 or max(j) > 15:
        raise ValueError("need 64 integers in [0,15]")
    return (2*j-15)/15


def compare(case, words, prev=0., drive=Drive(), path="pair", solver=Solver(),
            aperture_ps=0., baseline=(0., 0., 0.)):
    deck, nodes, end = pair_deck(words, solver, prev, drive, path, baseline)
    wave = simulate(deck, nodes, end)
    times = np.arange(1, len(words)+1) + aperture_ps*1e-12/T
    results, expected = [], []
    for tag, kind in (("p", path), ("d", "direct")):
        results.append(sample(wave, probes(tag), times))
        expected.append(response(times, words, solver.width, prev, drive,
                                 kind, preload(kind, prev, baseline)))
    pair, direct = results
    p, d = expected
    signed = pair[:, 3] - direct[:, 3]
    ref = p[:, 3] - d[:, 3]
    err = np.max(np.abs(np.column_stack((pair-p, direct-d, signed-ref))), axis=1)
    # The negative controls must also agree with their own altered circuit.
    if path != "pair":
        tuned = response(times, words, solver.width, prev, drive,
                         "pair", preload("pair", prev, baseline))
        difference = pair[:, 3] - tuned[:, 3]
    else:
        difference = pair[:, 3]-p[:, 3]
    rows = []
    for i, word in enumerate(words):
        row = dict(case=case, n=i+1, previous=prev if i == 0 else words[i-1],
                   word=word, edge_fs=solver.edge_fs, max_ps=solver.step_ps,
                   method=solver.method, aperture_ps=aperture_ps)
        for k, vals in (("pair", pair), ("direct", direct)):
            row.update(zip((k+"_"+v for v in ("x1", "x2", "x3", "flash")), vals[i]))
        row.update(pair_minus_direct=signed[i], ref_pair=p[i, 3], ref_direct=d[i, 3],
                   ref_pair_minus_direct=ref[i], max_abs_error=err[i],
                   pair_minus_nominal=difference[i])
        rows.append(row)
    return rows


def suite(action):
    if action == "unseen":
        a = blind()
        rows = compare("unseen", a)
        refined = compare("unseen_refine", a, solver=Solver(step_ps=.25))
        rows_to_csv(DEST/"rc_unseen.csv", rows)
        rows_to_csv(DEST/"rc_unseen_refine.csv", refined)
        result = {"word_sha256": hashlib.sha256(STIMULUS.read_bytes()).hexdigest(),
                  "max_abs_error": max(x["max_abs_error"] for x in rows),
                  "refined_max_abs_error": max(x["max_abs_error"] for x in refined),
                  "max_abs_difference": max(abs(x["pair_minus_direct"]) for x in rows)}
        result["pass"] = bool(max(result["max_abs_error"], result["refined_max_abs_error"]) < GATE)
        to_json(DEST/"rc_unseen.json", result)
        return result

    smoke = action == "smoke"
    rows = []
    rails = (1., -1., 1.)
    for tag, a, b in (("idle", 0., (0., 0., 0.)),
                      ("positive", 1/15, (0., 0., 0.)),
                      ("nonzero", -1/15, (.125, -.25, .375))):
        rows += compare(tag, rails, a, baseline=b)
    rows += compare("alternating", np.resize(rails[:2], 3 if smoke else 64))
    analog = compare("analog", rails, drive=Drive(dc=1.))
    rows += analog
    faults = {}
    for fault in ("reverse", "omit", "area"):
        altered = compare(fault, rails, path=fault)
        rows += altered
        faults[fault] = max(abs(x["pair_minus_nominal"]) for x in altered)
    for edge in ((.01, 20000.) if smoke else (.01, .1, 1., 20000.)):
        rows += compare(f"edge_{edge:g}", rails, solver=Solver(edge))
    if not smoke:
        for dt in (.25, .5, 1., 2.):
            rows += compare(f"step_{dt:g}", rails, solver=Solver(step_ps=dt))
        for dt in (-2., 2.):
            rows += compare(f"aperture_{dt:g}", rails, aperture_ps=dt)
        for edge in (1., 20000.):
            rows += compare(f"trap_{edge:g}", rails, solver=Solver(edge, method="trap"))

    codes = (0, 15) if smoke else range(16)
    count = 0
    for a in codes:
        for b in codes:
            rows += compare(f"j{a:02d}_j{b:02d}", [(2*b-15)/15], (2*a-15)/15)
            count += 1
    worst = max(rows, key=lambda r: r["max_abs_error"])
    lim = D*(1-cos(W))
    delta = analog[0]["pair_minus_direct"]
    result = {"decisions": len(rows), "transitions": count, "fault_peak_vs_tuned": faults,
              "max_abs_error": worst["max_abs_error"], "worst_case": worst["case"],
              "worst_n": worst["n"], "analog_n1": delta, "analog_limit": lim,
              "pass": bool(worst["max_abs_error"] < GATE and min(faults.values()) > GATE
                           and abs(delta-lim) < GATE)}
    if not smoke:
        rows_to_csv(DEST/"rc_forced.csv", rows)
        to_json(DEST/"rc_forced.json", result)
    return result
