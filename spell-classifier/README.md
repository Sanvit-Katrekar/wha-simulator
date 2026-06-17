# Witch Hat Atelier — Spell Glyph Classifier

A computer-vision microservice that analyses hand-drawn spell glyphs and classifies them by element, modifier signs, and power metrics — themed around the magic system from *Witch Hat Atelier*.

---

## How It Works

Each glyph image is processed through a four-stage pipeline:

1. **Ring detection** — Hough circle transform (with contour fallback) locates the outer boundary of the glyph, measuring closure and circularity.
2. **Sigil classification** — The central symbol inside the ring is analysed using radial spoke sampling, hole detection, blob geometry, and contour metrics to determine the element.
3. **Sign detection** — An annular region between the inner boundary and the ring edge is searched for modifier signs (column, levitation, convergence) using shape descriptors per quadrant.
4. **Scoring** — Quality, stability, and force scores (0–100) are computed from smoothness, ring integrity, sign balance, and glyph size.

---

## Elements

| Element | Visual Cue |
|---------|-----------|
| 🔥 Fire | Triangular sigil; triangular or polygonal hole detected inside the central shape |
| 💧 Water | S-curve or multi-lobe sigil; two or more rounded blobs of similar area |
| 🌍 Earth | Tall anchor-like sigil; single vertically-oriented blob with moderate solidity |
| 💨 Wind | Swept elongated single-blob sigil with low circularity |
| ✨ Light | Star/asterisk sigil detected via evenly-spaced radial spokes |

---

## Modifier Signs

| Sign | Shape Cue |
|------|-----------|
| `column` | T-bar shape; wide aspect ratio, moderate solidity, 4+ corners |
| `levitation` | Arrow shape; tall or wide, lower solidity, pointed |
| `convergence` | Triangle pointing toward ring centre; apex closest to centre |

Multiple signs can appear in a single glyph, placed in different quadrants of the annular zone.

---

## Spell Name Lookup

Detected signs are mapped to named spells:

| Signs | Spell |
|-------|-------|
| *(none)* | `<Element> Ring Seal (no modifier signs)` |
| `column` | Shoot (Column) |
| `levitation` | Levitation Orb |
| `convergence` | Convergence Focus |
| `column` + `levitation` | Directed Levitation Column |
| `column` + `convergence` | Focused Beam |
| `levitation` + `convergence` | Convergent Float |
| `column` + `levitation` + `convergence` | Raincleaver-class Composite |

The element is prepended, e.g. `Fire — Focused Beam`.

---

## API

### `POST /classify`

Upload a glyph image for classification.

**Request** — multipart form upload:

```
file: <image/png | image/jpeg | image/webp>  (max 10 MB)
```

**Response** — `SpellClassification`:

```json
{
  "element":    "fire",
  "signs":      ["column", "convergence"],
  "quality":    78,
  "stability":  65,
  "force":      82,
  "confidence": 74,
  "spellName":  "Fire — Focused Beam",
  "diagnostics": [
    "Ring at (312,298) r=180px closure=94% circ=0.91",
    "Sigil → 'fire' (conf=0.93)",
    "Found 2 candidate sign contour(s)"
  ],
  "timestamp":  1718000000000
}
```

| Field | Description |
|-------|-------------|
| `element` | Detected element (`fire`, `water`, `earth`, `wind`, `light`) |
| `signs` | Detected modifier signs |
| `quality` | Stroke smoothness and density score (0–100) |
| `stability` | Ring closure, circularity, and sign balance (0–100) |
| `force` | Ring size relative to canvas and number of signs (0–100) |
| `confidence` | Mean confidence across all detection stages (0–100) |
| `spellName` | Human-readable spell name, if matched |
| `diagnostics` | Debug trace from each pipeline stage |
| `timestamp` | Unix timestamp in milliseconds |

### `GET /health`

Returns `{"status": "ok"}` when the service is running.

---

## Side Effect — Spell Dispatch

After classification, if any modifier signs were detected, the result is `POST`ed to `http://localhost:3000/api/spell`. This can be used to trigger downstream game or UI logic.

---

## Setup

**Dependencies:**

```
fastapi
uvicorn
opencv-python
numpy
scipy
httpx
pydantic
```

Install:

```bash
pip install fastapi uvicorn opencv-python numpy scipy httpx pydantic
```

Run:

```bash
uvicorn main:app --reload
```

The service starts on `http://localhost:8000` by default.

**Quick test:**

```bash
curl -X POST http://localhost:8000/classify \
  -F "file=@my_glyph.png"
```

---

## Image Guidelines

For best results:

- Draw glyphs on a **white or light background** with **dark ink**.
- The outer ring should be **closed or nearly closed**.
- Modifier signs should sit clearly in the **space between the inner sigil and the ring edge**.
- Recommended image size: **400–1200px** on the longest side.
- Supported formats: PNG, JPEG, WebP (max 10 MB).
