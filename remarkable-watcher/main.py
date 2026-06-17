import subprocess
import time
import os
import httpx
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# --- CONFIG ---
TABLET_IP = os.getenv("TABLET_IP")
NOTEBOOK_UUID = os.getenv("NOTEBOOK_UUID")
SYNC_DIR = Path(os.getenv("SYNC_DIR"))
SYNC_INTERVAL = 2
# --------------

THUMBNAILS_DIR = SYNC_DIR / f"{NOTEBOOK_UUID}.thumbnails"
TABLET_PATH = f"root@{TABLET_IP}:/home/root/.local/share/remarkable/xochitl/"

# debounce store (prevents duplicate triggers from rsync/rename events)
last_seen = {}

def rsync():
    result = subprocess.run([
        "rsync", "-az",
        f"--include={NOTEBOOK_UUID}.thumbnails/",
        f"--include={NOTEBOOK_UUID}.thumbnails/*",
        "--exclude=*",
        TABLET_PATH,
        str(SYNC_DIR) + "/"
    ], capture_output=True, text=True)

    if result.returncode != 0:
        print("❌ rsync error:")
        print(result.stderr)

def send_classify_request(filename: str) -> None:
    url = os.getenv("CLASSIFIER_URL")

    file_path = THUMBNAILS_DIR / filename

    try:

        with file_path.open("rb") as f:
            files = {
                "file": (filename, f, "image/png")
            }

            with httpx.Client() as client:
                response = client.post(url, files=files)
                response.raise_for_status()

                data = response.json()

                signs = data.get("signs", [])

                if len(signs) == 0:
                    print("No signs detected in response.")
                    return False

                return True
    except Exception as e:
        print("Error", e)
        return False

def play_sound():
    if os.system("which aplay > /dev/null 2>&1") == 0:
        os.system("aplay /usr/share/sounds/alsa/Front_Left.wav >/dev/null 2>&1 &")
    elif os.system("which afplay > /dev/null 2>&1") == 0:
        os.system("afplay /System/Library/Sounds/Ping.aiff >/dev/null 2>&1 &")
    else:
        print("\a")


class ThumbnailHandler(FileSystemEventHandler):

    def handle(self, event):
        if event.is_directory:
            return

        path = Path(event.src_path)

        if not path.name.endswith(".png"):
            return

        now = time.time()
        key = str(path)

        if key in last_seen and now - last_seen[key] < 1:
            return

        last_seen[key] = now

        print(f"📄 Change detected: {path.name}")

        is_valid_spell = send_classify_request(filename=path.name)
        if is_valid_spell:
            print(f"🧙 Spell detected: {path.name}")
            play_sound()

    def on_created(self, event):
        self.handle(event)

    def on_modified(self, event):
        self.handle(event)

    def on_moved(self, event):
        if hasattr(event, "dest_path"):
            event.src_path = event.dest_path
        self.handle(event)


# --- START ---
print("Starting reMarkable watcher...")

rsync()

THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)

observer = Observer()
observer.schedule(ThumbnailHandler(), str(THUMBNAILS_DIR), recursive=False)
observer.start()

print(f"Watching: {THUMBNAILS_DIR}")
print(f"Sync interval: {SYNC_INTERVAL}s")

try:
    while True:
        rsync()
        time.sleep(SYNC_INTERVAL)
except KeyboardInterrupt:
    observer.stop()
    print("\nStopped.")

observer.join()
