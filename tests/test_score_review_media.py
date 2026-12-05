"""Compare decoded movie frames with the manual scorebug on either side of each cut."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from playwright.sync_api import sync_playwright

from build_score_review_media import build


def validate_clip(clip, page, width, height):
    def run(*args, data=None):
        return subprocess.run(args, input=data, check=True, stdout=subprocess.PIPE).stdout

    info = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-of", "json", str(clip)))
    stream, = info["streams"]
    expected = ("qtrle", "argb", width, height, "30/1", 450, 15)
    got = (stream["codec_name"], stream["pix_fmt"], stream["width"], stream["height"],
           stream["r_frame_rate"], int(stream["nb_frames"]), float(stream["duration"]))
    if got != expected:
        raise AssertionError((got, expected))

    source = Path(__file__).resolve().parents[1] / "score-review.html"
    page.goto(source.as_uri())
    references = []
    for index, cue in enumerate(("before", "basket", "review", "confirmed", "final")):
        if index:
            page.locator("#board").click()
        if page.locator("#board").get_attribute("data-cue") != cue:
            raise AssertionError(cue)
        raw = run("ffmpeg", "-v", "error", "-i", "pipe:0", "-pix_fmt", "rgba",
                  "-f", "rawvideo", "-threads", "1", "pipe:1",
                  data=page.screenshot(omit_background=True))
        alpha = raw[3::4]
        if alpha[0] != 0 or alpha[-1] != 0 or 255 not in alpha:
            raise AssertionError("Expected a transparent canvas and an opaque graphic")
        references.append(hashlib.sha256(raw).hexdigest())
    if len(set(references)) != 5:
        raise AssertionError("Expected five distinct cues")

    frames = (0, 89, 90, 149, 150, 269, 270, 359, 360, 449)
    selector = "+".join(f"eq(n,{n})" for n in frames)
    hashes = run("ffmpeg", "-v", "error", "-i", str(clip), "-vf",
                 f"select='{selector}',format=rgba", "-fps_mode", "passthrough",
                 "-threads", "1", "-f", "framehash", "-hash", "sha256", "pipe:1").decode()
    observed = [line.split(",")[-1].strip() for line in hashes.splitlines()
                if line and not line.startswith("#")]
    if observed != [digest for digest in references for _ in range(2)]:
        raise AssertionError(f"Frames at the cue boundaries differ: {observed}")
    return {"stream": stream, "boundary_frames": dict(zip(frames, observed))}


class TimedMediaTest(unittest.TestCase):
    def test_both_canvases_match_manual_cues(self):
        channel = os.getenv("CHROMIUM_CHANNEL")
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)
            build(destination, channel)
            with sync_playwright() as driver:
                browser = driver.chromium.launch(channel=channel)
                try:
                    for name, width, height in (("landscape", 1920, 1080), ("portrait", 1080, 1920)):
                        with self.subTest(canvas=name):
                            page = browser.new_page(viewport={"width": width, "height": height}, offline=True)
                            try:
                                validate_clip(destination / f"score-review-{name}.mov", page, width, height)
                            finally:
                                page.close()
                finally:
                    browser.close()
