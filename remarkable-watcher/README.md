# reMarkable Spell Watcher

Watches a reMarkable tablet over the local network for new or updated page thumbnails, forwards them to the Spell Glyph Classifier, and plays a sound when a valid spell glyph is detected.

---

## How It Works

1. **Sync** — `rsync` pulls the thumbnail directory for a specific notebook from the tablet every `SYNC_INTERVAL` seconds.
2. **Watch** — `watchdog` monitors the local thumbnail directory for created, modified, or renamed PNG files.
3. **Classify** — each changed thumbnail is `POST`ed to the classifier API at `/classify`.
4. **Alert** — if the response contains at least one modifier sign, a sound plays (`aplay` on Linux, `afplay` on macOS, terminal bell as fallback).

---

## Prerequisites

- SSH access to the reMarkable tablet (`root@<TABLET_IP>`) with key-based auth (no password prompt)
- `rsync` available on the host machine
- Python 3.9+

```bash
pip install httpx watchdog
```

---

## Configuration

Edit the config block at the top of the script (or, preferably, move these to environment variables before committing — see [Safety](#safety)):

| Variable | Description |
|----------|-------------|
| `TABLET_IP` | Local IP of the reMarkable tablet |
| `NOTEBOOK_UUID` | UUID of the notebook to watch (found in `/home/root/.local/share/remarkable/xochitl/` on the tablet) |
| `CLASSIFIER_URL` | URL of the spell classifier endpoint |
| `SYNC_DIR` | Local directory where synced files are stored |
| `SYNC_INTERVAL` | Seconds between background `rsync` polls (default: `2`) |

---

## Usage

```bash
python watcher.py
```

The script will:
- Run an initial `rsync` on startup
- Begin watching `<SYNC_DIR>/<NOTEBOOK_UUID>.thumbnails/`
- Log detections to stdout

```
Starting reMarkable watcher...
Watching: /home/.../remarkable-watcher/ef1e6b46-....thumbnails
Sync interval: 2s
📄 Change detected: 1a2b3c.png
🧙 Spell detected: 1a2b3c.png
```

Stop with `Ctrl+C`.

---

## Event Debouncing

`rsync` typically fires multiple filesystem events per file update (write + rename). 

The handler ignores repeat events for the same path within a 1-second window to avoid duplicate classify requests.

---

## Project Structure

```
remarkable-watcher/
├── watcher.py
├── .env                  # local only — never commit
├── .gitignore
└── <NOTEBOOK_UUID>.thumbnails/   # synced automatically
```
