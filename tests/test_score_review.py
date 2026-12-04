"""Exercise the single-file rehearsal using the browser that renders the overlay."""
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright

SOURCE = Path(__file__).resolve().parents[1] / "score-review.html"
CUES = [
    ("before", "0:08", "60", "Valley possession"),
    ("basket", "0:05", "62", "Basket counted · 2 points"),
    ("review", "0:05", "62", "Official review · 2 or 3?"),
    ("confirmed", "0:05", "63", "Review complete · 3 points"),
    ("final", "0:00", "63", "Final"),
]


class ScoreReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        cls.browser = playwright.chromium.launch(channel=os.getenv("CHROMIUM_CHANNEL"))
        cls.addClassCleanup(cls.browser.close)

    def check_cue(self, page, index):
        cue, clock, score, call = CUES[index]
        expect(page.locator("#board")).to_have_attribute("data-cue", cue)
        expect(page.locator("#clock")).to_have_text(clock)
        expect(page.locator("#valley")).to_have_text(score)
        expect(page.locator("#ruling")).to_have_text(call)
        expect(page.locator("#board")).to_contain_text("Fictional game")

    def test_cues_keys_pointer_and_layout(self):
        for width, height in ((1920, 1080), (1080, 1920), (390, 844)):
            with self.subTest(viewport=(width, height)):
                context = self.browser.new_context(viewport={"width": width, "height": height}, offline=True)
                try:
                    page = context.new_page()
                    requests = []
                    page.on("request", lambda req: requests.append(req.url))
                    page.goto(SOURCE.as_uri())
                    self.check_cue(page, 0)
                    for index in range(1, 5):
                        page.locator("#board").click()
                        self.check_cue(page, index)
                        box = page.locator("#board").bounding_box()
                        self.assertGreaterEqual(box["x"], 0)
                        self.assertLessEqual(box["x"] + box["width"], width * .80)
                        self.assertLessEqual(box["y"] + box["height"], height * .70)
                        self.assertTrue(page.locator("#board").evaluate("el => el.scrollWidth <= el.clientWidth"))
                    page.keyboard.press("Enter")
                    self.check_cue(page, 4)
                    page.keyboard.press("ArrowLeft")
                    self.check_cue(page, 3)
                    page.keyboard.press("Home")
                    self.check_cue(page, 0)
                    page.keyboard.press("Space")
                    self.check_cue(page, 1)
                    page.keyboard.down("ArrowRight")
                    page.keyboard.down("ArrowRight")
                    page.keyboard.up("ArrowRight")
                    self.check_cue(page, 2)
                    page.reload()
                    self.check_cue(page, 0)
                    self.assertEqual(set(requests), {SOURCE.as_uri()})
                finally:
                    context.close()
