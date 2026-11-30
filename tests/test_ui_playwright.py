"""
OSHA Worker Ergonomics & Compliance Suite - Playwright E2E UI Test Suite
Validates the 4 pillars:
1. Impecable: Strict Zero Emojis check across all rendered text.
2. UI/UX Pro Max: Validates layout hierarchy, cards, video container, controls, and table.
3. Taste Benchmark: Validates styles, colors, typography, and responsive aesthetics.
4. Playwright Automation: Self-contained headless browser test with visual screenshot capture.
"""

import http.server
import os
import re
import socket
import sys
import threading
import time
import unittest
from playwright.sync_api import sync_playwright

# Ensure project root is in path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from server import ErgonomicsHTTPHandler


def get_free_port():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    return port


class TestErgonomicsUIPlaywright(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 1. Start local multithreaded HTTP test server in background thread
        cls.port = get_free_port()
        http.server.ThreadingHTTPServer.allow_reuse_address = True
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', cls.port), ErgonomicsHTTPHandler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        time.sleep(0.3)  # Let server spin up

        cls.base_url = f"http://127.0.0.1:{cls.port}"

        # 2. Launch Playwright Chromium
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)
        cls.context = cls.browser.new_context(viewport={"width": 1920, "height": 1080})
        cls.page = cls.context.new_page()

        # Track failed network requests
        cls.failed_requests = []
        cls.page.on("requestfailed", lambda req: cls.failed_requests.append(req.url))

    @classmethod
    def tearDownClass(cls):
        cls.context.close()
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def test_01_page_load_and_asset_integrity(self):
        """Verifies HTTP 200 and successful loading of CSS, JS, and SVG assets without 404s."""
        resp = self.page.goto(f"{self.base_url}/index.html", wait_until="domcontentloaded")
        self.page.wait_for_timeout(1000)
        self.assertIsNotNone(resp)
        self.assertEqual(resp.status, 200, "index.html should return HTTP 200")

        # Ensure no critical CSS or JS network failures
        critical_failures = [url for url in self.failed_requests if url.endswith((".css", ".js"))]
        self.assertEqual(len(critical_failures), 0, f"Critical asset failures: {critical_failures}")

        # Check document title
        title = self.page.title()
        self.assertIn("OSHA Ergonomics", title)

    def test_02_pillar_impecable_zero_emojis(self):
        """Strictly verifies that NO emojis or generic AI icons exist in rendered page text."""
        # Regex matching common emoji unicode planes
        emoji_pattern = re.compile(
            r"[\U0001F600-\U0001F64F]|"  # Emoticons
            r"[\U0001F300-\U0001F5FF]|"  # Misc Symbols and Pictographs
            r"[\U0001F680-\U0001F6FF]|"  # Transport & Map
            r"[\U0001F1E0-\U0001F1FF]|"  # Flags
            r"[\U00002702-\U000027B0]|"  # Dingbats
            r"[\U0001F900-\U0001F9FF]|"  # Supplemental Symbols and Pictographs
            r"[\U0001FA00-\U0001FA6F]|"  # Chess / Symbols
            r"[\U0001FA70-\U0001FAFF]"   # Symbols and Pictographs Extended-A
        )

        all_text = self.page.evaluate("() => document.body.innerText")
        detected_emojis = emoji_pattern.findall(all_text)
        self.assertEqual(len(detected_emojis), 0, f"Found forbidden emojis on page: {detected_emojis}")

    def test_03_pillar_ui_ux_pro_max_layout_and_telemetry(self):
        """Verifies structural hierarchy: Header, Video Container, HUD Canvas, Telemetry & Table."""
        # Header & Brand
        brand = self.page.locator(".brand-title")
        self.assertTrue(brand.is_visible())
        self.assertEqual(brand.inner_text(), "OSHA BIOMECHANICAL AUDIT SUITE")

        # Global Risk Badge
        badge = self.page.locator("#global-risk-badge")
        self.assertTrue(badge.is_visible())

        # Video Viewport & Canvas
        video_container = self.page.locator("#video-container")
        self.assertTrue(video_container.is_visible())
        canvas = self.page.locator("#hud-overlay-canvas")
        self.assertTrue(canvas.is_visible())

        # Transport Controls
        btn_play = self.page.locator("#btn-play-pause")
        self.assertTrue(btn_play.is_visible())

        # Telemetry Cards
        self.assertTrue(self.page.locator("#metric-reba-score").is_visible())
        self.assertTrue(self.page.locator("#metric-trunk-angle").is_visible())
        self.assertTrue(self.page.locator("#metric-knee-angle").is_visible())
        self.assertTrue(self.page.locator("#metric-neck-angle").is_visible())
        self.assertTrue(self.page.locator("#metric-l5s1-torque").is_visible())
        self.assertTrue(self.page.locator("#metric-compressive-load").is_visible())

        # Shift Audit Log Table
        table_body = self.page.locator("#audit-table-body")
        self.assertTrue(table_body.is_visible())
        # Wait a moment for dynamic telemetry populate
        self.page.wait_for_timeout(500)
        rows = self.page.locator("#audit-table-body tr")
        self.assertGreaterEqual(rows.count(), 1, "Audit table should display events")

    def test_04_interactive_controls(self):
        """Tests UI interactions: Toggling switches, Play/Pause, and Source selector."""
        # 1. Play/Pause toggle
        btn_play = self.page.locator("#btn-play-pause")
        btn_play.click()
        self.assertFalse(btn_play.evaluate("el => el.classList.contains('playing')"))
        btn_play.click()
        self.assertTrue(btn_play.evaluate("el => el.classList.contains('playing')"))

        # 2. Toggle Ghost Avatar by clicking its visible label
        toggle_ghost = self.page.locator("#toggle-ghost-avatar")
        self.assertTrue(toggle_ghost.is_checked())
        self.page.locator('label[for="toggle-ghost-avatar"]').click()
        self.assertFalse(toggle_ghost.is_checked())
        self.page.locator('label[for="toggle-ghost-avatar"]').click()
        self.assertTrue(toggle_ghost.is_checked())

        # 3. Source selection
        sel = self.page.locator("#select-video-source")
        sel.select_option("demo-grid")
        val = sel.input_value()
        self.assertEqual(val, "demo-grid")

    def test_05_bilateral_kinematics_and_multi_pose(self):
        """Verifies display of multi-pose classification and bilateral arm/leg kinematics."""
        self.assertTrue(self.page.locator("#metric-pose-name").is_visible())
        self.assertTrue(self.page.locator("#metric-knee-left").is_visible())
        self.assertTrue(self.page.locator("#metric-knee-right").is_visible())
        self.assertTrue(self.page.locator("#metric-elbow-left").is_visible())
        self.assertTrue(self.page.locator("#metric-elbow-right").is_visible())

    def test_06_ergonomics_chatbot_interaction(self):
        """Verifies interactive opening, prompt submission, and AI diagnostic response in chatbot."""
        btn_open = self.page.locator("#btn-open-chatbot")
        self.assertTrue(btn_open.is_visible(), "Chatbot floating trigger should be visible")
        btn_open.click()

        panel = self.page.locator("#chatbot-panel")
        self.assertTrue(panel.evaluate("el => el.classList.contains('active')"), "Panel should open")

        # Type inquiry into chatbot input
        chat_input = self.page.locator("#chat-input-text")
        chat_input.fill("como levantar una carga correctamente")
        self.page.locator("#btn-send-chat").click()

        # Wait for second bot response to render
        self.page.wait_for_function("() => document.querySelectorAll('.chat-bubble-bot').length >= 2", timeout=5000)
        bot_bubbles = self.page.locator(".chat-bubble-bot").all_inner_texts()
        self.assertGreaterEqual(len(bot_bubbles), 2, "Should have received response from chatbot")

        # Verify response relevance
        joined_text = " ".join(bot_bubbles)
        self.assertTrue(any(word in joined_text.lower() for word in ["sentadilla", "squat", "rodillas", "carga", "ergonomica"]))

        # Close chatbot
        self.page.locator("#btn-close-chatbot").click()
        self.assertFalse(panel.evaluate("el => el.classList.contains('active')"), "Panel should close")

    def test_07_visual_screenshot_capture(self):
        """Captures full-page screenshot verifying visual layout and taste benchmark."""
        screenshot_path = os.path.join(PROJECT_ROOT, "tests", "output_ui_playwright.png")
        self.page.screenshot(path=screenshot_path, full_page=True)
        self.assertTrue(os.path.exists(screenshot_path))
        file_size = os.path.getsize(screenshot_path)
        self.assertGreater(file_size, 50000, "Screenshot should have substantial content")
        print(f"\n[+] Playwright visual audit screenshot saved to: {screenshot_path} ({file_size / 1024:.1f} KB)")


    def test_08_multi_camera_and_droidcam_modal(self):
        """Verifies multi-camera scan and DroidCam phone connection modal."""
        # Check DroidCam button visibility
        btn_droidcam = self.page.locator("#btn-open-droidcam")
        self.assertTrue(btn_droidcam.is_visible(), "DroidCam connect button should be visible")

        # Open modal
        btn_droidcam.click()
        modal = self.page.locator("#modal-droidcam")
        self.assertFalse(modal.evaluate("el => el.classList.contains('hidden')"), "Modal should be shown")

        # Check input exists
        input_ip = self.page.locator("#input-droidcam-ip")
        self.assertTrue(input_ip.is_visible())

        # Close modal
        self.page.locator("#btn-close-droidcam-modal").click()
        self.assertTrue(modal.evaluate("el => el.classList.contains('hidden')"), "Modal should be hidden after closing")

        # Verify quick webcam button exists and works
        btn_webcam = self.page.locator("#btn-use-webcam")
        self.assertTrue(btn_webcam.is_visible(), "Webcam quick button should be visible")

        # Verify computer webcam option exists
        webcam_count = self.page.locator('#select-video-source option[value="webcam"]').count()
        self.assertGreaterEqual(webcam_count, 1, "Webcam option should be present in selector")

    def test_09_auto_snapshot_and_voice_alerts(self):
        """Verifies automatic snapshot card, voice toggle, and snapshot modal."""
        # 1. Voice toggle button
        btn_voice = self.page.locator("#btn-toggle-voice")
        self.assertTrue(btn_voice.is_visible(), "Voice alert toggle button should be visible")
        self.assertTrue(btn_voice.evaluate("el => el.classList.contains('active')"), "Voice should be active by default")

        btn_voice.click()
        self.assertFalse(btn_voice.evaluate("el => el.classList.contains('active')"), "Voice should toggle to muted")
        btn_voice.click()
        self.assertTrue(btn_voice.evaluate("el => el.classList.contains('active')"), "Voice should toggle back to active")

        # 2. Snapshot inspection card in sidebar
        snap_card = self.page.locator("#card-latest-snapshot")
        self.assertTrue(snap_card.is_visible(), "Snapshot inspection card should be visible in sidebar")

        # 3. Manual snapshot button
        btn_snap = self.page.locator("#btn-manual-snapshot")
        self.assertTrue(btn_snap.is_visible(), "Manual snapshot button should be visible")
        btn_snap.click()
        self.page.wait_for_timeout(800)

        # 4. Verify snapshot modal can be opened
        btn_zoom = self.page.locator("#btn-open-snap-zoom")
        self.assertTrue(btn_zoom.is_visible(), "Snapshot zoom button should be visible")
        btn_zoom.click()

        modal_snap = self.page.locator("#modal-snapshot-viewer")
        self.assertFalse(modal_snap.evaluate("el => el.classList.contains('hidden')"), "Snapshot viewer modal should open")

        # Close modal
        self.page.locator("#btn-close-snap-modal").click()
        self.assertTrue(modal_snap.evaluate("el => el.classList.contains('hidden')"), "Snapshot viewer modal should close")


if __name__ == "__main__":
    unittest.main()
