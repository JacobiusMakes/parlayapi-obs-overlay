"""Render the manual scorebug's five cues as transparent QuickTime Animation clips."""
import argparse
from pathlib import Path
from shutil import copyfile
import subprocess
import tempfile

from playwright.sync_api import sync_playwright


SOURCE = Path(__file__).with_name("score-review.html")
CUES = [("before", 3), ("basket", 2), ("review", 4), ("confirmed", 3), ("final", 3)]
CANVASES = {"landscape": (1920, 1080), "portrait": (1080, 1920)}


def build(output, channel=None):
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as driver, tempfile.TemporaryDirectory() as temporary:
        browser = driver.chromium.launch(channel=channel)
        try:
            for orientation, (width, height) in CANVASES.items():
                work = Path(temporary) / orientation
                work.mkdir()
                page = browser.new_page(viewport={"width": width, "height": height},
                                        device_scale_factor=1, offline=True)
                try:
                    page.goto(SOURCE.resolve().as_uri())
                    playlist = []
                    for index, (cue, seconds) in enumerate(CUES):
                        if index:
                            page.keyboard.press("ArrowRight")
                        if page.locator("#board").get_attribute("data-cue") != cue:
                            raise ValueError("The scorebug did not advance to " + cue)
                        name = f"cue-{index}.png"
                        page.screenshot(path=work / name, omit_background=True)
                        playlist.extend([f"file '{name}'", f"duration {seconds}"])
                    # The concat demuxer needs a following frame for the final duration.
                    playlist.append(f"file 'cue-{len(CUES) - 1}.png'")
                    (work / "cues.txt").write_text("\n".join(playlist) + "\n")
                finally:
                    page.close()
                clip = work / "score-review.mov"
                subprocess.run([
                    "ffmpeg", "-v", "error", "-nostdin", "-f", "concat", "-safe", "1",
                    "-i", "cues.txt", "-t", str(sum(seconds for _, seconds in CUES)),
                    "-vf", "fps=30", "-an", "-c:v", "qtrle", "-pix_fmt", "argb",
                    "-threads", "2", "-movflags", "+faststart", str(clip),
                ], cwd=work, check=True)
                # Finish the file before exposing it in the output directory.
                dest = output / f"score-review-{orientation}.mov"
                with tempfile.NamedTemporaryFile(dir=output, delete=False) as handle:
                    staging = Path(handle.name)
                try:
                    copyfile(clip, staging)
                    staging.chmod(0o644)
                    staging.replace(dest)
                finally:
                    staging.unlink(missing_ok=True)
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--browser-channel", help="Optional installed Chromium channel, for example chrome")
    args = parser.parse_args()
    build(args.output.resolve(), args.browser_channel)
