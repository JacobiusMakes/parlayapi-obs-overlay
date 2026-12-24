"""Run with Python, Playwright and Chromium. All feed responses are fixtures."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = {"away_team": "Test Away", "home_team": "Test Home",
        "best_home": {"price": -110, "bookmaker": "Example"}}


class OverlayTest(unittest.TestCase):
    def setUp(self):
        playwright = sync_playwright().start()
        self.addCleanup(playwright.stop)
        browser = playwright.chromium.launch(channel=os.getenv("CHROMIUM_CHANNEL"))
        self.addCleanup(browser.close)
        self.page = browser.new_page(viewport={"width": 1920, "height": 1080})
        self.page.clock.install()

    def test_rehearsal_stays_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            standalone = Path(tmp, "renamed.html")
            subprocess.run([sys.executable, ROOT / "build_rehearsal.py", standalone], check=True)
            addresses = [(standalone, "?mode=preview"), (ROOT / "overlay.html", "?mode=rehearsal")]
            requests = []
            def block(route):
                requests.append(route.request.url)
                route.abort()
            self.page.route("https://**/*", block)
            self.page.route("http://**/*", block)
            for file, options in addresses:
                self.page.goto(file.as_uri() + options)
                expect(self.page.locator("#mode-label")).to_have_text("REHEARSAL")
                expect(self.page.locator(".note")).to_have_text("Fictional teams and prices")
                expect(self.page.locator(".card.on")).to_contain_text("Harbor Owls")
                self.page.clock.fast_forward(8000)
                expect(self.page.locator(".card.on")).to_contain_text("Cedar Kites")
                self.page.clock.fast_forward(8000)
                expect(self.page.locator(".card.on")).to_contain_text("Ridge Comets")
                self.page.clock.fast_forward(120000)
            self.assertEqual(requests, [])

    def test_portrait_rehearsal_clears_the_social_controls(self):
        sizes = [(1080, 1920), (720, 1280), (390, 844), (360, 640)]
        requests = []
        self.page.on("request", lambda req: requests.append(req.url))
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp, "portrait.html")
            subprocess.run([sys.executable, ROOT / "build_rehearsal.py", "--portrait", output], check=True)
            self.page.emulate_media(reduced_motion="reduce")
            for width, height in sizes:
                with self.subTest(width=width, height=height):
                    self.page.set_viewport_size({"width": width, "height": height})
                    self.page.goto(output.as_uri() + "?mode=preview")
                    for i, team in enumerate(["Harbor Owls", "Cedar Kites", "Ridge Comets"]):
                        if i:
                            self.page.clock.fast_forward(8000)
                        card = self.page.locator(".card.on")
                        expect(card.locator(".teams")).to_contain_text(team)
                        expect(card.locator(".side")).to_have_count(2)
                        expect(self.page.locator(".note")).to_have_text("Fictional teams and prices")
                        bounds = self.page.locator("#bar").evaluate("""bar => {
                            const card = bar.querySelector('.card.on');
                            const stage = bar.querySelector('#stage').getBoundingClientRect();
                            const labels = [bar.querySelector('.title'), bar.querySelector('.src'),
                                bar.querySelector('.note'), ...card.querySelectorAll('.teams,.meta,.odds,.book')];
                            return labels.flatMap(label => {
                                const range = document.createRange();
                                range.selectNodeContents(label);
                                return [...range.getClientRects()].map(r => ({
                                    left:r.left, right:r.right, top:r.top, bottom:r.bottom,
                                    inStage: !card.contains(label) || (r.top >= stage.top && r.bottom <= stage.bottom)
                                }));
                            });
                        }""")
                        self.assertTrue(bounds)
                        for rect in bounds:
                            self.assertTrue(rect["inStage"], rect)
                            self.assertGreaterEqual(rect["left"], width * 0.05)
                            self.assertLessEqual(rect["right"], width * 0.78)
                            self.assertGreaterEqual(rect["top"], height * 0.30)
                            self.assertLessEqual(rect["bottom"], height * 0.72)
        self.assertFalse([url for url in requests if url.startswith(("http:", "https:"))])

    def test_failed_empty_and_recovered_snapshots(self):
        replies = iter([{"games": [GAME]}, None, {}, {"games": []}, {"games": [GAME]}])
        def send(route):
            self.assertTrue(route.request.url.endswith("/live/api/command_center?limit=10&sport=nba"))
            data = next(replies)
            if data is None:
                route.abort()
            else:
                route.fulfill(json=data, headers={"Access-Control-Allow-Origin": "*"})
        self.page.route("https://**/*", send)
        self.page.goto((ROOT / "overlay.html").as_uri() + "?sport=nba")
        note = self.page.locator(".note")
        card = self.page.locator(".card.on")
        expect(card).to_contain_text("Test Home")
        expect(note).to_have_text("Public preview")
        for _ in range(2):
            with self.page.expect_console_message(lambda msg: "overlay fetch failed" in msg.text):
                self.page.clock.fast_forward(60000)
            expect(note).to_have_text("Cached · refresh failed")
            expect(card).to_contain_text("Test Home")
        self.page.clock.fast_forward(60000)
        expect(note).to_have_text("Feed checked")
        expect(self.page.locator(".card")).to_have_count(0)
        expect(self.page.locator("#empty")).to_be_visible()
        self.page.clock.fast_forward(60000)
        expect(note).to_have_text("Public preview")
        expect(card).to_contain_text("Test Home")

    def test_labels_are_readable_on_air(self):
        game = {"away_team": "Ohio Bobcats", "home_team": "North Dakota State Bison (FBS)",
                "commence_time": "2027-01-02T21:30:00Z", "book_count": 2,
                "best_away": {"price": 320, "bookmaker": "thescore_bet"},
                "best_home": {"price": -395, "bookmaker": "some_new_book"}}
        def send(route):
            self.assertTrue(route.request.url.endswith("?limit=15&sport=ncaaf"))
            route.fulfill(json={"sport": "americanfootball_ncaaf", "games": [game]},
                          headers={"Access-Control-Allow-Origin": "*"})
        self.page.route("https://**/*", send)
        self.page.clock.set_system_time("2026-12-24T12:00:00Z")
        self.page.goto((ROOT / "overlay.html").as_uri() + "?sport=ncaaf&max=15")
        card = self.page.locator(".card.on")
        expect(card).to_contain_text("theScore Bet")
        expect(card).to_contain_text("Some new book")
        expect(card).to_contain_text("Bison best:")
        expect(card.locator(".meta")).to_contain_text("Jan")
        expect(self.page.locator("#sporttag")).to_have_text("NCAAF")

    def test_empty_and_unknown_sport_say_why(self):
        def send(route):
            headers = {"Access-Control-Allow-Origin": "*"}
            if route.request.url.endswith("sport=nfll"):
                route.fulfill(status=400, json={"error": "Invalid sport key"}, headers=headers)
            else:
                route.fulfill(json={"sport": "baseball_mlb", "games": []}, headers=headers)
        self.page.route("https://**/*", send)
        empty = self.page.locator("#empty")
        self.page.goto((ROOT / "overlay.html").as_uri() + "?sport=mlb")
        expect(empty).to_have_text("No MLB lines right now")
        self.page.goto((ROOT / "overlay.html").as_uri() + "?sport=nfll")
        expect(empty).to_have_text("Unknown sport in the URL. Check ?sport=")


if __name__ == "__main__":
    unittest.main()
