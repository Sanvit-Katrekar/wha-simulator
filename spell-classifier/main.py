"""
Witch Hat Atelier — Spell Glyph Classifier
"""

import math
import time
from typing import Optional

import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile, HTTPException
from pydantic import BaseModel
from scipy.stats import circstd
import httpx


class SpellClassification(BaseModel):
    element: str
    signs: list[str]
    quality: int
    stability: int
    force: int
    confidence: int
    spellName: Optional[str] = None
    diagnostics: Optional[list[str]] = None
    timestamp: Optional[int] = None


SPELL_NAME_TABLE: dict[tuple, str] = {
    ("column",):                             "Shoot (Column)",
    ("levitation",):                         "Levitation Orb",
    ("convergence",):                        "Convergence Focus",
    ("column", "levitation"):                "Directed Levitation Column",
    ("column", "convergence"):               "Focused Beam",
    ("levitation", "convergence"):           "Convergent Float",
    ("column", "levitation", "convergence"): "Raincleaver-class Composite",
}


def load_gray(data: bytes) -> np.ndarray:
    arr = np.frombuffer(data, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Cannot decode image")
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def binarise(gray: np.ndarray) -> np.ndarray:
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    binary = cv2.adaptiveThreshold(
        blurred, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 31, 8,
    )
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    return cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)


def detect_ring(binary: np.ndarray) -> tuple[Optional[tuple], float, float]:
    h, w = binary.shape
    diag = math.hypot(h, w)
    min_r = max(20, int(diag * 0.08))
    edges = cv2.Canny(binary, 30, 100)
    circles = cv2.HoughCircles(
        edges, cv2.HOUGH_GRADIENT, dp=1.2,
        minDist=diag * 0.10,
        param1=60, param2=20,
        minRadius=min_r,
        maxRadius=int(diag * 0.50),
    )
    if circles is None:
        return None, 0.0, 0.0

    circles = np.round(circles[0]).astype(int)
    best_ring, best_score, best_closure = None, -1.0, 0.0
    for cx, cy, r in circles:
        if r < min_r:
            continue
        angles = np.linspace(0, 2 * math.pi, 360)
        xs = np.clip((cx + r * np.cos(angles)).astype(int), 0, w - 1)
        ys = np.clip((cy + r * np.sin(angles)).astype(int), 0, h - 1)
        closure = float(np.count_nonzero(binary[ys, xs])) / 360.0
        size_penalty = min(1.0, (diag * 0.35) / max(r, 1))
        score = closure * size_penalty
        if score > best_score:
            best_score = score
            best_ring = (int(cx), int(cy), int(r))
            best_closure = closure

    if best_ring is None:
        return None, 0.0, 0.0

    cx, cy, r = best_ring

    # Circularity from contours near the detected ring
    cnts, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    circularity = 0.0
    if cnts:
        best_cnt = None
        best_dist = float('inf')
        for cnt in cnts:
            M = cv2.moments(cnt)
            if M["m00"] == 0:
                continue
            ccx = M["m10"] / M["m00"]
            ccy = M["m01"] / M["m00"]
            dist = math.hypot(ccx - cx, ccy - cy)
            if dist < best_dist:
                best_dist = dist
                best_cnt = cnt
        if best_cnt is not None:
            area = cv2.contourArea(best_cnt)
            perim = cv2.arcLength(best_cnt, closed=True)
            if perim > 0:
                circularity = min(1.0, 4 * math.pi * area / perim ** 2)

    # If circularity too low, fall back to contour-based ring detection
    if circularity < 0.10:
        best_ring, best_closure, circularity = None, 0.0, 0.0
        best_score = -1.0
        for cnt in cnts:
            area = cv2.contourArea(cnt)
            perim = cv2.arcLength(cnt, closed=True)
            if perim < 10 or area < 100:
                continue
            circ = min(1.0, 4 * math.pi * area / perim ** 2)
            if circ < 0.30:
                continue
            (ccx, ccy), cr = cv2.minEnclosingCircle(cnt)
            cr = int(cr)
            if cr < min_r:
                continue
            size_penalty = min(1.0, (diag * 0.35) / max(cr, 1))
            score = circ * size_penalty
            if score > best_score:
                best_score = score
                best_ring = (int(ccx), int(ccy), cr)
                best_closure = circ
                circularity = circ

    return best_ring, best_closure, circularity

def _blob_circ(cnt) -> float:
    a = cv2.contourArea(cnt)
    p = cv2.arcLength(cnt, True)
    return (4 * math.pi * a / p ** 2) if p > 5 else 0.0

def classify_sigil(
    binary: np.ndarray,
    ring: Optional[tuple],
) -> tuple[str, float]:
    h, w = binary.shape

    if ring:
        cx, cy, r = ring
    else:
        cx, cy, r = w // 2, h // 2, min(h, w) // 4

    # ── FIRE fast-path: triangular hole is unambiguous ────────────────────
    _factor  = max(0.35, min(0.50, 25.0 / r))
    _inner_r = int(r * _factor)
    _x1 = max(0, cx - _inner_r); _x2 = min(w, cx + _inner_r)
    _y1 = max(0, cy - _inner_r); _y2 = min(h, cy + _inner_r)
    _roi = binary[_y1:_y2, _x1:_x2]
    _cnts_early, _hier_early = cv2.findContours(_roi, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if _cnts_early:
        _min_a = _roi.shape[0] * _roi.shape[1] * 0.01
        _outers = [(i, c) for i, c in enumerate(_cnts_early)
                   if _hier_early[0][i][3] == -1 and cv2.contourArea(c) > _min_a]
        if not _outers:
            _outers = [(0, max(_cnts_early, key=cv2.contourArea))]
        if len(_outers) == 1:
            _didx, _dom_e = _outers[0]
            _holes_early = [(i, c) for i, c in enumerate(_cnts_early)
                            if _hier_early[0][i][3] == _didx and cv2.contourArea(c) > 20]
            if _holes_early:
                _, _hc = max(_holes_early, key=lambda x: cv2.contourArea(x[1]))
                _hp = cv2.arcLength(_hc, True)
                _hc_corners = len(cv2.approxPolyDP(_hc, max(1.0, 0.04 * _hp), True))
                print(f"FIRE FASTPATH hole_corners={_hc_corners}")
                if _hc_corners == 3:
                    return "fire", 0.93

    # ── LIGHT detection: star/asterisk via radial spoke analysis ──────────
    n_samples = 72

    def _sample_spokes(sr):
        angles_arr = np.linspace(0, 2 * math.pi, n_samples, endpoint=False)
        xs = np.clip((cx + sr * np.cos(angles_arr)).astype(int), 0, w - 1)
        ys = np.clip((cy + sr * np.sin(angles_arr)).astype(int), 0, h - 1)
        return (binary[ys, xs] > 0).astype(int)

    best_n_runs, best_mean_run, best_max_run, best_gap_cv = 0, 999.0, 999.0, 999.0

    for spoke_r in (max(2, int(r * 0.05)), max(3, int(r * 0.07)), max(4, int(r * 0.10)), max(6, int(r * 0.18)), max(12, int(r * 0.35))):
        spoke_vals  = _sample_spokes(spoke_r)
        ink_indices = np.where(spoke_vals)[0]
        if len(ink_indices) == 0:
            continue
        runs        = np.split(ink_indices, np.where(np.diff(ink_indices) > 1)[0] + 1)
        run_lengths = [len(run) for run in runs if len(run) > 0]
        run_centers = [float(np.mean(run)) for run in runs if len(run) > 0]
        n_runs      = len(run_lengths)
        mean_run    = float(np.mean(run_lengths))
        max_run     = max(run_lengths)
        run_angles_sorted = sorted(rc * 360.0 / n_samples for rc in run_centers)
        gaps = [(run_angles_sorted[(i + 1) % n_runs] - run_angles_sorted[i]) % 360.0
                for i in range(n_runs)]
        mean_gap = float(np.mean(gaps)) if gaps else 0.0
        std_gap  = float(np.std(gaps))  if gaps else 999.0
        gap_cv   = std_gap / max(mean_gap, 1.0)
        if n_runs >= 4 and gap_cv < best_gap_cv:
            best_n_runs, best_mean_run, best_max_run, best_gap_cv = n_runs, mean_run, max_run, gap_cv

    n_runs, mean_run, max_run, gap_cv = best_n_runs, best_mean_run, best_max_run, best_gap_cv

    tiny_r = max(4, int(r * 0.12))
    x1c = max(0, cx - tiny_r); x2c = min(w, cx + tiny_r)
    y1c = max(0, cy - tiny_r); y2c = min(h, cy + tiny_r)
    center_roi     = binary[y1c:y2c, x1c:x2c]
    center_density = np.count_nonzero(center_roi) / max(center_roi.size, 1)

    print(f"SPOKE DEBUG r={r} n_runs={n_runs} mean_run={mean_run:.1f} max_run={max_run} gap_cv={best_gap_cv:.2f} center_density={center_density:.2f}")

    # ── Compute ROI (single pass, reused for light veto + element detection)
    factor  = max(0.30, min(0.45, 20.0 / r))
    inner_r = int(r * factor)
    x1 = max(0, cx - inner_r); x2 = min(w, cx + inner_r)
    y1 = max(0, cy - inner_r); y2 = min(h, cy + inner_r)
    roi = binary[y1:y2, x1:x2]

    if roi.size == 0 or np.count_nonzero(roi) < 20:
        return "fire", 0.3

    cnts_all, hier = cv2.findContours(roi, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts_all:
        return "fire", 0.3

    min_area   = roi.shape[0] * roi.shape[1] * 0.01
    outer_cnts = [
        (i, c) for i, c in enumerate(cnts_all)
        if hier[0][i][3] == -1 and cv2.contourArea(c) > min_area
    ]
    if not outer_cnts:
        outer_cnts = [(0, max(cnts_all, key=cv2.contourArea))]

    n_outer      = len(outer_cnts)
    dom_idx, dom = max(outer_cnts, key=lambda x: cv2.contourArea(x[1]))

    area      = cv2.contourArea(dom)
    perim     = cv2.arcLength(dom, True)
    if perim < 5:
        return "fire", 0.3

    circ      = 4 * math.pi * area / perim ** 2
    hull_area = cv2.contourArea(cv2.convexHull(dom))
    solidity  = area / hull_area if hull_area > 0 else 0
    _, _, bw, bh = cv2.boundingRect(dom)
    aspect_vh = bh / max(bw, 1)

    outer_areas  = sorted([cv2.contourArea(c) for _, c in outer_cnts], reverse=True)
    lobe_balance = outer_areas[1] / outer_areas[0] if len(outer_areas) >= 2 else 0.0

    hole_corners, hole_circ = 0, 0.0
    if n_outer == 1:
        holes = [
            (i, c) for i, c in enumerate(cnts_all)
            if hier[0][i][3] == dom_idx and cv2.contourArea(c) > 20
        ]
        if holes:
            _, hc        = max(holes, key=lambda x: cv2.contourArea(x[1]))
            hp           = cv2.arcLength(hc, True)
            ha           = cv2.contourArea(hc)
            hole_circ    = (4 * math.pi * ha / hp ** 2) if hp > 0 else 0
            hole_corners = len(cv2.approxPolyDP(hc, max(1.0, 0.04 * hp), True))

    # FIRE: moderate circ, no hole, two blobs, balanced — triangle without detectable hole
    if n_outer == 2 and 0.25 <= circ <= 0.45 and lobe_balance > 0.15 and hole_corners == 0 and n_runs <= 4 and center_density > 0.30:
        return "fire", 0.75

    print(f"ROI DEBUG n_outer={n_outer} circ={circ:.2f} solidity={solidity:.2f} hole_corners={hole_corners} hole_circ={hole_circ:.2f} aspect_vh={aspect_vh:.2f} lobe_balance={lobe_balance:.2f}")

    # ── LIGHT star detection ───────────────────────────────────────────────
    is_star = (
        n_runs  >= 4  and
        max_run >= 4  and
        max_run <= 12 and
        gap_cv  <  0.55 and
        n_outer <= 2
    )

    is_star_dense = (
        n_runs         >= 5   and
        max_run        >= 4   and
        max_run        <= 18  and
        gap_cv         <  0.90 and
        center_density >  0.30 and
        n_outer        <= 2
    )

    is_star_sparse = (
        n_runs         >= 4   and
        max_run        >= 4   and
        max_run        <= 12  and
        gap_cv         <  0.80 and
        center_density >  0.25 and
        n_outer        <= 2   and
        lobe_balance   <  0.30
    )

    is_star_tiny = (
        n_runs         >= 4   and
        max_run        <= 4   and
        gap_cv         <  0.70 and
        center_density >  0.15 and
        n_outer        <= 2   and
        lobe_balance   <  0.30 and
        circ           >  0.10 and
        hole_corners   == 0
    )

    if (is_star or is_star_dense or is_star_sparse or is_star_tiny) and center_density > 0.10:
        return "light", 0.88

    # n_runs==0 fallbacks: star too faint/small for spoke sampling
    if n_runs == 0 and center_density > 0.25 and n_outer <= 2 and lobe_balance < 0.20 and circ > 0.15 and hole_corners == 0:
        return "light", 0.72

    # Tall stacked blobs = tiny star split vertically (not water S-lobes side by side)
    if n_outer == 2 and lobe_balance > 0.50 and aspect_vh > 1.8 and hole_corners == 0 and circ > 0.15:
        return "light", 0.65

    if n_runs == 0 and center_density > 0.03 and n_outer <= 2 and lobe_balance < 0.20 and circ > 0.15 and hole_corners == 0:
        return "light", 0.60

    # ── Element detection ─────────────────────────────────────────────────

    # FIRE: triangle stroke — extremely low circularity and solidity
    if n_outer == 1 and circ < 0.25 and solidity < 0.40:
        return "fire", 0.82

    # WATER: fragmented S-sigil — 3+ blobs, moderate lobe balance
    if n_outer >= 3 and lobe_balance > 0.30 and circ < 0.25 and hole_corners == 0:
        return "water", 0.75

    # WATER: multiple rounded blobs of similar area (S/ψ lobes)
    if n_outer >= 2 and lobe_balance > 0.55 and aspect_vh < 1.8:
        round_lobes = sum(1 for _, c in outer_cnts if _blob_circ(c) > 0.65)
        if round_lobes >= 2:
            return "water", 0.88

    # WATER fallback: single S-curve blob
    if n_outer == 1 and circ < 0.35 and 0.35 < solidity < 0.80 and hole_corners == 0:
        return "water", 0.78

    # FIRE: any significant hole
    if n_outer == 1 and hole_corners >= 3 and hole_circ > 0.50:
        return "fire", 0.80

    # FIRE: triangular hole
    if n_outer == 1 and hole_corners == 3:
        return "fire", 0.93

    # FIRE: rectangular/diamond hole
    if n_outer == 1 and hole_corners == 4 and hole_circ < 0.75 and circ < 0.50:
        return "fire", 0.80

    # EARTH: anchor — vertical, single blob, moderate solidity
    if n_outer <= 2 and aspect_vh > 1.3 and 0.30 < solidity < 0.72 and circ < 0.60:
        return "earth", 0.72

    # WIND: swept elongated single blob
    if circ < 0.45 and solidity < 0.65 and n_outer == 1:
        return "wind", 0.62

    # FIRE: fragmented triangle — multi-blob, very low circularity
    if n_outer >= 2 and circ < 0.20 and solidity < 0.45 and lobe_balance < 0.40:
        return "fire", 0.75

    return ("water" if n_outer >= 2 and lobe_balance > 0.70 else "fire"), 0.38

def detect_signs(
    binary: np.ndarray,
    ring: Optional[tuple],
) -> tuple[list[str], float, list[str]]:
    diags: list[str] = []
    h, w = binary.shape

    sign_mask = binary.copy()
    if ring:
        cx, cy, r = ring
        ring_area  = math.pi * r * r
        inner_r    = int(r * 0.40)
        outer_r    = int(r * 0.92)
        ring_thick = max(5, int(r * 0.16))
        cv2.circle(sign_mask, (cx, cy), inner_r, 0, -1)
        outer_mask = np.zeros_like(sign_mask)
        cv2.circle(outer_mask, (cx, cy), outer_r, 255, -1)
        sign_mask = cv2.bitwise_and(sign_mask, outer_mask)
        cv2.circle(sign_mask, (cx, cy), outer_r, 0, ring_thick)
        if r < 70:
            split_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            sign_mask_split = cv2.erode(sign_mask, split_kernel, iterations=1)
            cnts, _ = cv2.findContours(sign_mask_split, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if len(cnts) < 2:
                cnts, _ = cv2.findContours(sign_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        else:
            cnts, _ = cv2.findContours(sign_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    else:
        cx, cy    = w // 2, h // 2
        ring_area = h * w * 0.25
        cnts, _ = cv2.findContours(sign_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    min_area = ring_area * 0.001

    if ring and r < 70:
        split_cnts = []
        for cnt in cnts:
            if cv2.contourArea(cnt) < min_area:
                continue
            x, y, bw, bh = cv2.boundingRect(cnt)
            straddles_x = x < cx < x + bw
            straddles_y = y < cy < y + bh
            if straddles_x and straddles_y:
                for (ya, yb), (xa, xb) in [
                    ((y, cy), (x, cx)), ((y, cy), (cx, x+bw)),
                    ((cy, y+bh), (x, cx)), ((cy, y+bh), (cx, x+bw)),
                ]:
                    quad = sign_mask[ya:yb, xa:xb]
                    qcnts, _ = cv2.findContours(quad, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    for qc in qcnts:
                        if cv2.contourArea(qc) > min_area * 0.5:
                            qc[:, :, 0] += xa
                            qc[:, :, 1] += ya
                            split_cnts.append(qc)
            elif straddles_x:
                for xa, xb in [(x, cx), (cx, x+bw)]:
                    quad = sign_mask[y:y+bh, xa:xb]
                    qcnts, _ = cv2.findContours(quad, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    for qc in qcnts:
                        if cv2.contourArea(qc) > min_area * 0.5:
                            qc[:, :, 0] += xa
                            qc[:, :, 1] += y
                            split_cnts.append(qc)
            elif straddles_y:
                for ya, yb in [(y, cy), (cy, y+bh)]:
                    quad = sign_mask[ya:yb, x:x+bw]
                    qcnts, _ = cv2.findContours(quad, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    for qc in qcnts:
                        if cv2.contourArea(qc) > min_area * 0.5:
                            qc[:, :, 0] += x
                            qc[:, :, 1] += ya
                            split_cnts.append(qc)
            else:
                split_cnts.append(cnt)
        cnts = split_cnts
    else:
        cnts = [c for c in cnts if cv2.contourArea(c) >= min_area]

    if not cnts:
        diags.append("No sign contours in annular region")
        return [], 0.3, diags

    diags.append(f"Found {len(cnts)} candidate sign contour(s)")

    def _quadrant(bcx, bcy):
        return (0 if bcx >= cx else 1) + (0 if bcy < cy else 2)

    best_per_quadrant: dict[int, tuple] = {}
    for cnt in cnts:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue
        M = cv2.moments(cnt)
        if M["m00"] == 0:
            continue
        bcx = M["m10"] / M["m00"]
        bcy = M["m01"] / M["m00"]
        q = _quadrant(bcx, bcy)
        if q not in best_per_quadrant or area > best_per_quadrant[q][0]:
            best_per_quadrant[q] = (area, cnt)

    cnts = [v[1] for v in best_per_quadrant.values()]

    votes: dict[str, list[float]] = {"column": [], "levitation": [], "convergence": []}
    max_lev_aspect = 0.0
    max_col_aspect = 0.0

    for cnt in cnts:
        area  = cv2.contourArea(cnt)
        perim = cv2.arcLength(cnt, True)
        if perim < 5:
            continue

        hull_area = cv2.contourArea(cv2.convexHull(cnt))
        solidity  = area / hull_area if hull_area > 0 else 1.0

        x, y, bw, bh = cv2.boundingRect(cnt)
        long_side    = max(bw, bh)
        short_side   = max(min(bw, bh), 1)
        aspect       = long_side / short_side
        is_landscape = bw > bh * 1.2
        is_portrait  = bh > bw * 1.2

        eps       = 0.04 * perim
        approx    = cv2.approxPolyDP(cnt, eps, True)
        n_corners = len(approx)

        M = cv2.moments(cnt)
        if M["m00"] == 0:
            continue

        bcx = M["m10"] / M["m00"]
        bcy = M["m01"] / M["m00"]
        dist_from_center = math.hypot(bcx - cx, bcy - cy)
        rel_dist = dist_from_center / max(ring[2], 1) if ring else 0.5

        diags.append(
            f"  contour: asp={aspect:.1f} sol={solidity:.2f} "
            f"corners={n_corners} rel_dist={rel_dist:.2f} "
            f"landscape={is_landscape} portrait={is_portrait}"
        )

        # ── Levitation rules first — arrows must be caught before column ──

        # LEVITATION portrait arrow (tall, thin, low-mid solidity)
        if is_portrait and aspect > 2.5 and n_corners <= 7 and 0.20 <= solidity <= 0.55 and rel_dist > 0.40:
            votes["levitation"].append(0.70)
            max_lev_aspect = max(max_lev_aspect, aspect)
            diags.append(f"  → levitation-portrait (asp={aspect:.1f} sol={solidity:.2f} corners={n_corners} rel_dist={rel_dist:.2f})")

        # LEVITATION landscape arrow (wide, strict solidity to avoid T-bar crossbars)
        elif is_landscape and aspect > 2.85 and n_corners <= 4 and 0.30 <= solidity < 0.42 and rel_dist > 0.40:
            votes["levitation"].append(0.70)
            max_lev_aspect = max(max_lev_aspect, aspect)
            diags.append(f"  → levitation-landscape (asp={aspect:.1f} sol={solidity:.2f} corners={n_corners} rel_dist={rel_dist:.2f})")

        # LEVITATION standard (solid filled arrowhead, not portrait)
        elif 1.4 < aspect < 4.0 and 0.55 <= solidity <= 0.75 and n_corners <= 4 and rel_dist > 0.40 and not is_portrait:
            votes["levitation"].append(0.72)
            max_lev_aspect = max(max_lev_aspect, aspect)
            diags.append(f"  → levitation (asp={aspect:.1f} sol={solidity:.2f} corners={n_corners} rel_dist={rel_dist:.2f})")

        # ── COLUMN (T-bar) — wide range to catch all orientations/sizes ──
        elif 1.15 <= aspect <= 5.0 and 0.20 <= solidity <= 0.62 and n_corners >= 4:
            conf = min(0.88, 0.65 + (aspect - 1.15) * 0.06)
            votes["column"].append(conf)
            max_col_aspect = max(max_col_aspect, aspect)
            diags.append(f"  → column (asp={aspect:.1f} sol={solidity:.2f} corners={n_corners} rel_dist={rel_dist:.2f})")

        # ── CONVERGENCE (∇): apex pointing toward center ──
        elif n_corners <= 4 and 0.25 <= solidity < 0.60 and rel_dist < 0.55 and aspect < 2.0:
            pts   = approx.reshape(-1, 2)
            dists = [math.hypot(p[0] - cx, p[1] - cy) for p in pts]
            if dists:
                ratio = min(dists) / max(dists) if max(dists) > 0 else 1.0
                conf  = 0.70 if ratio < 0.70 else 0.50
                votes["convergence"].append(conf)
                diags.append(f"  → convergence (corners={n_corners} apex={ratio:.2f} sol={solidity:.2f})")

        else:
            diags.append(f"  ✗ unclassified: asp={aspect:.1f} sol={solidity:.2f} corners={n_corners}")

    # Subsume threshold lowered to 2.6 — portrait arrows at asp~2.7 can subsume
    if votes["levitation"] and votes["column"] and max_lev_aspect > 2.6:
        votes["column"] = []

    detected  = sorted(k for k, v in votes.items() if v)
    avg_confs = [float(np.mean(v)) for v in votes.values() if v]
    mean_conf = float(np.mean(avg_confs)) if avg_confs else 0.3
    return detected, mean_conf, diags

def score_quality(binary: np.ndarray, ring: Optional[tuple]) -> int:
    cnts, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnts:
        return 30
    cnt   = max(cnts, key=cv2.contourArea)
    perim = cv2.arcLength(cnt, True)
    hull  = cv2.convexHull(cnt)
    smoothness    = min(1.0, cv2.arcLength(hull, True) / max(perim, 1))
    x, y, bw, bh  = cv2.boundingRect(cnt)
    roi            = binary[y:y+bh, x:x+bw]
    density        = np.count_nonzero(roi) / max(roi.size, 1)
    density_score  = max(0.0, 1.0 - abs(density - 0.25) / 0.25)
    return min(100, max(0, int(40 * smoothness + 30 * density_score + 30 * smoothness)))


def score_stability(ring, ring_closure, ring_circ, sign_angles) -> int:
    if ring is None:
        return 20
    if len(sign_angles) >= 2:
        angles_rad    = [a * math.pi / 180 for a in sign_angles]
        balance_score = max(0.0, 1.0 - circstd(angles_rad) / math.pi)
    elif len(sign_angles) == 1:
        balance_score = 0.5
    else:
        balance_score = 0.8
    return min(100, max(0, int(40 * ring_closure + 30 * ring_circ + 30 * balance_score)))


def score_force(binary, ring, n_signs) -> int:
    h, w = binary.shape
    if ring:
        _, _, r    = ring
        area_ratio = min(1.0, math.pi * r * r / (h * w))
    else:
        area_ratio = min(1.0, np.count_nonzero(binary) / (h * w) * 4)
    return min(100, max(0, int(60 * area_ratio + 40 * min(1.0, n_signs / 4))))


def get_sign_angles(binary: np.ndarray, ring: Optional[tuple]) -> list[float]:
    if not ring:
        return []
    cx, cy, r = ring
    sign_mask = binary.copy()
    cv2.circle(sign_mask, (cx, cy), int(r * 0.40), 0, -1)   # matches new inner_r
    outer_mask = np.zeros_like(sign_mask)
    cv2.circle(outer_mask, (cx, cy), int(r * 0.88), 255, -1)
    sign_mask = cv2.bitwise_and(sign_mask, outer_mask)
    cv2.circle(sign_mask, (cx, cy), int(r * 0.88), 0, max(5, int(r * 0.16)))
    cnts, _ = cv2.findContours(sign_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    min_area = math.pi * r * r * 0.002
    angles   = []
    for cnt in cnts:
        if cv2.contourArea(cnt) < min_area:
            continue
        M = cv2.moments(cnt)
        if M["m00"] == 0:
            continue
        angles.append(math.degrees(math.atan2(
            M["m01"] / M["m00"] - cy,
            M["m10"] / M["m00"] - cx,
        )) % 360)
    return angles


def lookup_spell_name(element: str, signs: list[str]) -> Optional[str]:
    key  = tuple(sorted(signs))
    base = SPELL_NAME_TABLE.get(key)
    if base:
        return f"{element.capitalize()} — {base}"
    if not signs:
        return f"{element.capitalize()} Ring Seal (no modifier signs)"
    return None


def analyse_glyph(image_bytes: bytes) -> SpellClassification:
    gray   = load_gray(image_bytes)
    binary = binarise(gray)

    ring, ring_closure, ring_circ = detect_ring(binary)
    diagnostics: list[str] = []
    if ring:
        diagnostics.append(
            f"Ring at ({ring[0]},{ring[1]}) r={ring[2]}px "
            f"closure={ring_closure:.0%} circ={ring_circ:.2f}"
        )
    else:
        diagnostics.append("No ring detected")

    element, sigil_conf = classify_sigil(binary, ring)
    diagnostics.append(f"Sigil → '{element}' (conf={sigil_conf:.2f})")

    signs, sign_conf, sign_diags = detect_signs(binary, ring)
    diagnostics.extend(sign_diags)

    sign_angles = get_sign_angles(binary, ring)
    quality     = score_quality(binary, ring)
    stability   = score_stability(ring, ring_closure, ring_circ, sign_angles)
    force       = score_force(binary, ring, len(signs))

    conf_factors = [sigil_conf, sign_conf]
    if ring:
        conf_factors += [ring_closure, ring_circ]
    confidence = int(np.mean(conf_factors) * 100)

    return SpellClassification(
        element=element,
        signs=signs,
        quality=quality,
        stability=stability,
        force=force,
        confidence=min(100, max(0, confidence)),
        spellName=lookup_spell_name(element, signs),
        diagnostics=diagnostics,
        timestamp=int(time.time() * 1000),
    )


async def send_spell(spell_classification: SpellClassification):
    url = "http://localhost:3000/api/spell"
    if not spell_classification.signs:
        return
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=spell_classification.model_dump())
        print(response.json())


app = FastAPI(title="Witch Hat Atelier — Spell Classifier", version="6.0.0")


@app.post("/classify", response_model=SpellClassification)
async def classify_spell(
    file: UploadFile = File(...),
) -> SpellClassification:
    if file.content_type not in ("image/png", "image/jpeg", "image/jpg", "image/webp"):
        raise HTTPException(status_code=415, detail="Unsupported image type.")
    data = await file.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large (max 10 MB)")
    try:
        result = analyse_glyph(data)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    await send_spell(result)
    return result


@app.get("/health")
async def health():
    return {"status": "ok"}