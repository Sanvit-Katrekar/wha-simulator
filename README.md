# A reMarkable Witch Hat Atelier Spell Simulator

> Indeed, its quite reMarkable

A end-to-end simulator for the magic system from *Witch Hat Atelier*. 

Draw a spell glyph on a reMarkable tablet, and the system detects, classifies, and renders it as a live visual effect.

---

## Packages

```
wha-simulator/
├── spell-classifier/        # Spell Glyph Classifier — FastAPI (Python)
├── watcher/           # reMarkable Watcher — watchdog + rsync (Python)
└── spell-simulator/      # SpellCanvas — React component (TypeScript)
```

### `classifier`

A FastAPI service that accepts glyph images and returns a structured spell classification: element, modifier signs, power scores, and a spell name.

See [`spell-classifier/README.md`](./spell-classifier/README.md).

### `watcher`

Polls a reMarkable tablet over the local network via `rsync`, watches the synced thumbnail directory for changes, and forwards updated glyphs to the classifier. Plays a sound when a valid spell is detected.

See [`remarkable-watcher/README.md`](./remarkable-watcher/README.md).

### `spell-simulator`

An animated Canvas component that renders live spell effects when given a classified element, modifier signs, and force value. Falls back to a shimmering idle ring when no spell is active.

See [`spell-simulator/README.md`](./spell-simulator/README.md).


## How They Fit Together

```mermaid
flowchart TD
    A[reMarkable tablet\nDraw glyph in notebook]
    B[watcher\nDetects thumbnail changes]
    C[classifier\nElement, signs, scores]
    D[spell-canvas\nAnimates live visual effect]
    E[🔔 sound\nif spell valid]

    A -->| rsync over LAN | B
    B -->| POST /classify | C
    C -->| SpellClassification JSON | D
    B -.->| side effect | E
```

1. You draw a glyph on the reMarkable.
2. `watcher` detects the updated thumbnail and sends it to `classifier`.
3. `classifier` returns the element, signs, and scores.
4. `spell-simulator` animates the result.


## Prerequisites

- Python 3.9+
- Node.js 18+
- `rsync` on the host machine
- SSH key access to the reMarkable tablet (`root@<TABLET_IP>`)


## Environment Variables

All secrets and machine-specific config live in `watcher/.env`. Copy `watcher/.env.example` and fill in:

| Variable | Description |
|----------|-------------|
| `TABLET_IP` | Local IP of the reMarkable tablet |
| `NOTEBOOK_UUID` | UUID of the notebook to watch |
| `CLASSIFIER_URL` | URL of the classifier endpoint (default: `http://172.27.240.1:8000/classify`) |
| `SYNC_DIR` | Local path where synced thumbnails are stored |
| `SYNC_INTERVAL` | Seconds between rsync polls (default: `2`) |


## .gitignore

Make sure your root `.gitignore` includes:

```
**/.env
**/__pycache__/
**/node_modules/
**/venv/
```