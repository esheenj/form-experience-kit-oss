"""Real-browser regression for the original fictional picnic form.

Uses a loopback server and an installed Chromium/Chrome; never downloads a
browser or submits user data. Playwright is a test-only MIT dependency.
"""
import functools
import http.server
import json
import os
from pathlib import Path
import shutil
import threading
import unittest

from playwright.sync_api import sync_playwright, expect

ROOT = Path(os.environ.get("FORM_DEMO_ROOT") or Path(__file__).resolve().parents[1]).resolve()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


class BrowserFormTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        executable = os.environ.get("BROWSER_EXECUTABLE") or next(
            (path for name in ("google-chrome", "chromium", "chromium-browser")
             if (path := shutil.which(name))), None)
        if not executable:
            raise RuntimeError("Install Chrome/Chromium or set BROWSER_EXECUTABLE")
        cls.engine = sync_playwright().start()
        cls.browser = cls.engine.chromium.launch(
            executable_path=executable, headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"])
        print("Observed browser version:", cls.browser.version, flush=True)
        cls.server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT)))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.origin = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.engine.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def setUp(self):
        self.context = self.browser.new_context(viewport={"width": 1440, "height": 900})
        self.addCleanup(self.context.close)
        self.external = []
        self.errors = []
        def allow_local(route):
            if route.request.url.startswith(self.origin + "/"):
                route.continue_()
            else:
                self.external.append(route.request.url)
                route.abort()
        self.context.route("**/*", allow_local)
        self.page = self.context.new_page()
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.goto(self.origin)
        expect(self.page.locator("#progress")).to_have_text("Step 1 of 3")

    def tearDown(self):
        self.assertEqual(self.errors, [], "Browser script error")
        self.assertEqual(self.external, [], "Unexpected external request")

    def to_review(self, activity="Imaginary park lunch"):
        self.page.locator("#activity").fill(activity)
        self.page.locator("#next").click()
        self.page.locator("#supply").fill("Reusable napkin")
        self.page.locator("#quantity").fill("2")
        self.page.locator("#next").click()
        expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")

    def test_keyboard_navigation_and_error_summary_focus(self):
        self.page.keyboard.press("Tab")
        expect(self.page.locator("#activity")).to_be_focused()
        self.page.keyboard.press("Tab")
        expect(self.page.locator("#next")).to_be_focused()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#errors")).to_be_focused()
        expect(self.page.locator("#errors")).to_contain_text("3 and 80")
        expect(self.page.locator("[data-stage='1']")).to_be_hidden()
        self.page.locator("#activity").focus()
        self.page.keyboard.insert_text("Imaginary park lunch")
        self.page.keyboard.press("Tab")
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#progress")).to_have_text("Step 2 of 3")
        expect(self.page.locator("#form-title")).to_be_focused()
        self.page.locator("#supply").fill("Reusable napkin")
        self.page.locator("#quantity").fill("21")
        self.page.locator("#next").click()
        expect(self.page.locator("#errors")).to_be_focused()
        expect(self.page.locator("#progress")).to_have_text("Step 2 of 3")
        expect(self.page.locator("#errors")).to_contain_text("1 to 20")
        self.page.locator("#quantity").fill("2")
        self.page.locator("#next").click()
        expect(self.page.locator("#review-data")).to_contain_text("Reusable napkin")
        self.page.locator("#back").click()
        expect(self.page.locator("#quantity")).to_have_value("2")

    def test_export_restore_and_invalid_draft_preserves_progress(self):
        self.to_review()
        self.page.locator("#save").click()
        expect(self.page.locator("#draft")).to_be_focused()
        saved = self.page.locator("#draft").input_value()
        self.page.reload()
        expect(self.page.locator("#progress")).to_have_text("Step 1 of 3")
        self.page.locator("#draft").fill(saved)
        self.page.locator("#restore").click()
        expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")
        for invalid in ('{bad', '<script>window.injected=true</script>'):
            with self.subTest(draft=invalid):
                self.page.locator("#draft").fill(invalid)
                self.page.locator("#restore").click()
                expect(self.page.locator("#errors")).to_be_focused()
                expect(self.page.locator("#errors")).to_contain_text("invalid")
                expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")
                self.page.locator("#save").click()
                self.assertEqual(self.page.locator("#draft").input_value(), saved)
                self.assertIsNone(self.page.evaluate("window.injected"))
        self.page.locator("#next").click()
        expect(self.page.locator("#done")).to_be_visible()
        expect(self.page.locator("#picnic-form")).to_be_hidden()
        self.page.locator("#save").click()
        complete = self.page.locator("#draft").input_value()
        self.page.reload()
        self.page.locator("#draft").fill(complete)
        self.page.locator("#restore").click()
        expect(self.page.locator("#done")).to_contain_text("complete")
        expect(self.page.locator("#picnic-form")).to_be_hidden()

    def test_local_file_roundtrip_and_invalid_import_preserve_current_state(self):
        self.to_review()
        self.page.locator("#save").click()
        saved = self.page.locator("#draft").input_value()
        with self.page.expect_download() as event:
            self.page.locator("#download").click()
        self.assertEqual(event.value.suggested_filename, "fictional-picnic-draft.json")
        self.page.reload()
        expect(self.page.locator("#progress")).to_have_text("Step 1 of 3")
        self.page.locator("#file-draft").set_input_files({
            "name": "fictional.json", "mimeType": "application/json",
            "buffer": saved.encode("utf-8")
        })
        expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")
        self.assertEqual(self.page.locator("#draft").input_value(), saved)
        expect(self.page.locator("#file-draft")).to_have_value("")
        for bad in (b"{bad", b"X" * 2050, b'<script>window.injected=true</script>'):
            with self.subTest(bad_size=len(bad)):
                self.page.locator("#file-draft").set_input_files({
                    "name": "invalid.json", "mimeType": "application/json", "buffer": bad
                })
                expect(self.page.locator("#errors")).to_be_focused()
                expect(self.page.locator("#errors")).to_contain_text("unchanged")
                expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")
                expect(self.page.locator("#file-draft")).to_have_value("")
                self.page.locator("#save").click()
                self.assertEqual(self.page.locator("#draft").input_value(), saved)
                self.assertIsNone(self.page.evaluate("window.injected"))

    def test_exact_file_byte_limit_and_recoverable_size_error(self):
        # Valid JSON plus legal whitespace exercises file bytes, not JSON syntax.
        self.to_review("Imaginary café picnic")
        self.page.locator("#save").click()
        saved = self.page.locator("#draft").input_value()
        raw = saved.encode("utf-8")
        self.assertGreater(len(raw), len(saved), "Fixture must contain multibyte UTF-8")
        exact = raw + b" " * (2048 - len(raw))
        self.assertEqual(len(exact), 2048)
        self.page.reload()
        self.page.locator("#file-draft").set_input_files({
            "name": "exact.json", "mimeType": "application/json", "buffer": exact
        })
        expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")
        expect(self.page.locator("#review-data")).to_contain_text("Imaginary café picnic")
        expect(self.page.locator("#file-draft")).to_have_value("")
        for contents, message in ((exact + b" ", "2,048-byte limit"),
                                  (b"{" + b" " * 2047, "invalid or from an unsupported version")):
            with self.subTest(bytes=len(contents)):
                self.page.locator("#file-draft").set_input_files({
                    "name": "retry.json", "mimeType": "application/json", "buffer": contents
                })
                expect(self.page.locator("#errors")).to_be_focused()
                expect(self.page.locator("#errors")).to_contain_text(message)
                expect(self.page.locator("#errors")).to_contain_text("unchanged")
                expect(self.page.locator("#file-draft")).to_have_value("")
                expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")
                self.page.locator("#save").click()
                self.assertEqual(self.page.locator("#draft").input_value(), saved)
        # A new selection can immediately recover after either rejection.
        self.page.locator("#file-draft").set_input_files({
            "name": "retry.json", "mimeType": "application/json", "buffer": exact
        })
        expect(self.page.locator("#errors")).to_be_empty()
        expect(self.page.locator("#form-title")).to_be_focused()
        expect(self.page.locator("#file-draft")).to_have_value("")

    def test_review_renders_user_text_without_executing_markup(self):
        text = '<img src=x onerror="window.injected=true">'
        self.to_review(text)
        expect(self.page.locator("#review-data")).to_contain_text(text)
        self.assertEqual(self.page.locator("#review-data img").count(), 0)
        self.assertIsNone(self.page.evaluate("window.injected"))

    def test_maximum_unbroken_values_reflow_without_losing_text(self):
        # Accepted input can be much wider than the empty first-step fixture.
        activity, supply = "A" * 80, "S" * 60
        for width, height in ((320, 640), (375, 812), (812, 375), (1440, 900)):
            self.page.goto(self.origin)
            self.page.set_viewport_size({"width": width, "height": height})
            self.page.locator("#activity").fill(activity)
            self.page.locator("#next").click()
            self.page.locator("#supply").fill(supply)
            self.page.locator("#quantity").fill("20")
            self.page.locator("#next").click()
            for phase in ("review", "complete"):
                with self.subTest(width=width, phase=phase):
                    if phase == "review":
                        expect(self.page.locator("#progress")).to_have_text("Step 3 of 3")
                        self.assertEqual(self.page.locator("#review-data dd").all_text_contents(),
                                         [activity, supply, "20"])
                        targets = ("#review-data", "#next", "#back")
                    else:
                        expect(self.page.locator("#done")).to_have_text(
                            f"Your fictional {activity} checklist is complete.")
                        targets = ("#done",)
                    size = self.page.evaluate("""() => ({
                        scroll:document.documentElement.scrollWidth, viewport:innerWidth
                    })""")
                    self.assertLessEqual(size["scroll"], size["viewport"] + 1,
                                         f"Horizontal overflow: {size}")
                    for selector in targets:
                        box = self.page.locator(selector).bounding_box()
                        self.assertIsNotNone(box)
                        self.assertGreaterEqual(box["x"], 0)
                        self.assertLessEqual(box["x"] + box["width"], width + 1)
                    # No clipping/ellipsis may hide accepted text to make the test pass.
                    selector = "#review-data dd" if phase == "review" else "#done"
                    self.assertTrue(self.page.locator(selector).evaluate_all("""els => els.every(el => {
                        const css=getComputedStyle(el);
                        return css.overflowX === 'visible' && css.textOverflow !== 'ellipsis'
                               && el.scrollWidth <= el.clientWidth + 1;
                    })"""))
                if phase == "review":
                    self.page.locator("#next").click()

    def test_visible_controls_fit_small_portrait_and_landscape_viewports(self):
        for width, height in ((320, 640), (375, 812), (812, 375), (1440, 900)):
            with self.subTest(width=width, height=height):
                self.page.set_viewport_size({"width": width, "height": height})
                self.assertTrue(self.page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"))
                for selector in ("#activity", "#next", "#draft", "#save", "#restore"):
                    box = self.page.locator(selector).bounding_box()
                    self.assertIsNotNone(box)
                    self.assertGreaterEqual(box["x"], 0)
                    self.assertLessEqual(box["x"] + box["width"], width)



    def test_offline_onboarding_lab_flags_and_inert_user_text(self):
        self.page.goto(self.origin+"/onboarding.html")
        expect(self.page.locator("#status")).to_have_text("4 heuristic flags for 3 fictional steps.")
        expect(self.page.locator("#duration")).to_have_text("210 estimated seconds")
        self.assertEqual(self.page.locator("#flags li").count(),4)
        self.page.locator("#input").evaluate("""el=>{
          const x=JSON.parse(el.value);
          x[0].title='<img src=x onerror=alert(1)>';
          x[0].accountGate=true;
          el.value=JSON.stringify(x);
        }""")
        self.page.locator("#review").click()
        expect(self.page.locator("#status")).to_have_text("5 heuristic flags for 3 fictional steps.")
        self.assertEqual(self.page.locator("#flags img").count(),0)
        self.page.locator("#input").fill('[{"id":"bad","title":"X","seconds":-1}]')
        self.page.locator("#review").click()
        expect(self.page.locator("#status")).to_contain_text("Rejected:")
        expect(self.page.locator("#output")).to_be_hidden()
        self.page.locator("#reset").click()
        expect(self.page.locator("#input")).to_be_focused()
        self.page.set_viewport_size({"width":320,"height":720})
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"),320)
        self.assertIn("connect-src 'none'",self.page.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute("content"))


    def test_onboarding_skip_path_timing_and_stale_result_recovery(self):
        self.page.goto(self.origin+"/onboarding.html")
        expect(self.page.locator("#timing")).to_have_text(
            "210 non-skippable seconds + 0 skippable seconds = 210 total estimated seconds.")
        expect(self.page.locator("#steps li")).to_have_count(3)
        expect(self.page.locator("#steps li").nth(2)).to_have_text(
            "Pick invented preferences (preferences): 60 seconds — optional, no skip path")
        steps = json.loads(self.page.locator("#input").input_value())
        title = '<img src=x onerror="window.injected=true">'
        steps[0]["title"] = title
        steps[2]["skippable"] = True
        self.page.locator("#input").fill(json.dumps(steps))
        expect(self.page.locator("#output")).to_be_hidden()
        expect(self.page.locator("#status")).to_contain_text("Inputs changed")
        expect(self.page.locator("#input")).to_be_focused()
        self.page.keyboard.press("Tab")
        expect(self.page.locator("#review")).to_be_focused()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#timing")).to_have_text(
            "150 non-skippable seconds + 60 skippable seconds = 210 total estimated seconds.")
        expect(self.page.locator("#steps li").nth(0)).to_contain_text(title)
        expect(self.page.locator("#steps li").nth(2)).to_contain_text("optional, skippable")
        self.assertEqual(self.page.locator("#steps img").count(), 0)
        self.assertIsNone(self.page.evaluate("window.injected"))
        self.page.set_viewport_size({"width":320,"height":720})
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"),320)
        # A required+skippable conflict is rejected and cannot display old savings.
        steps[0]["skippable"] = True
        self.page.locator("#input").fill(json.dumps(steps))
        self.page.locator("#review").click()
        expect(self.page.locator("#status")).to_contain_text("Rejected:")
        expect(self.page.locator("#output")).to_be_hidden()
        self.page.locator("#reset").click()
        expect(self.page.locator("#input")).to_be_focused()
        expect(self.page.locator("#output")).to_be_visible()
        expect(self.page.locator("#timing")).to_have_text(
            "210 non-skippable seconds + 0 skippable seconds = 210 total estimated seconds.")
        expect(self.page.locator("#steps li").nth(0)).not_to_contain_text(title)

    def test_consent_simulator_defaults_withdraws_and_has_no_network(self):
        self.page.goto(self.origin+"/consent.html")
        expect(self.page.locator("#necessary")).to_be_checked()
        expect(self.page.locator("#necessary")).to_be_disabled()
        expect(self.page.locator("#analytics")).not_to_be_checked()
        expect(self.page.locator("#personalization")).not_to_be_checked()
        self.page.locator("#analytics").check()
        expect(self.page.locator("#status")).to_contain_text("Optional analytics on")
        expect(self.page.locator("#personalization")).not_to_be_checked()
        self.page.locator("#accept").click()
        expect(self.page.locator("#analytics")).to_be_checked()
        expect(self.page.locator("#personalization")).to_be_checked()
        self.page.locator("#withdraw").click()
        expect(self.page.locator("#analytics")).not_to_be_checked()
        expect(self.page.locator("#personalization")).not_to_be_checked()
        expect(self.page.locator("#necessary")).to_be_checked()
        expect(self.page.locator("#status")).to_be_focused()
        self.page.locator("#reset").click()
        expect(self.page.locator("#analytics")).to_be_focused()
        self.page.set_viewport_size({"width":320,"height":720})
        self.assertLessEqual(self.page.evaluate("document.documentElement.scrollWidth"),320)
        self.assertIn("connect-src 'none'",self.page.locator('meta[http-equiv="Content-Security-Policy"]').get_attribute("content"))

    def delay_file_reads(self):
        self.page.evaluate("""() => {
            window.realFileText = File.prototype.text;
            window.pendingReads = [];
            File.prototype.text = function() {
                return new Promise((resolve, reject) => {
                    window.pendingReads.push({resolve, reject, name:this.name});
                });
            };
        }""")

    def choose_delayed_file(self, name):
        self.page.locator("#file-draft").set_input_files({
            "name": name, "mimeType": "application/json", "buffer": b"{}"
        })

    def release_file_read(self, index, activity):
        # Resolve a controlled File.text promise; no timing sleeps or real files.
        self.page.evaluate("""async ({index, activity}) => {
            const text = activity === null ? "{bad" : JSON.stringify({
                format:"picnic-checklist-v1", step:0, complete:false,
                values:{activity, supply:"", quantity:"1"}
            });
            window.pendingReads[index].resolve(text);
            await new Promise(resolve => setTimeout(resolve, 0));
        }""", {"index": index, "activity": activity})

    def test_delayed_file_import_preserves_newer_edits_and_can_retry(self):
        self.delay_file_reads()
        self.choose_delayed_file("older.json")
        self.page.locator("#activity").fill("Newer fictional edit")
        self.release_file_read(0, "Older fictional import")
        expect(self.page.locator("#activity")).to_have_value("Newer fictional edit")
        expect(self.page.locator("#progress")).to_have_text("Step 1 of 3")
        expect(self.page.locator("#activity")).to_be_focused()
        expect(self.page.locator("#errors")).to_contain_text("changed")
        expect(self.page.locator("#file-draft")).to_have_value("")
        self.choose_delayed_file("retry.json")
        self.release_file_read(1, "Current fictional import")
        expect(self.page.locator("#activity")).to_have_value("Current fictional import")
        expect(self.page.locator("#errors")).to_be_empty()

    def test_only_latest_file_selection_can_apply_in_either_completion_order(self):
        for order in ((0, 1), (1, 0)):
            with self.subTest(order=order):
                self.page.goto(self.origin)
                self.delay_file_reads()
                self.choose_delayed_file("older.json")
                self.choose_delayed_file("newer.json")
                for index in order:
                    self.release_file_read(index, ("Older fictional import",
                                                   "Newer fictional import")[index])
                    if index == 0 and order[0] == 0:
                        expect(self.page.locator("#activity")).to_have_value("")
                        self.assertEqual(self.page.locator("#file-draft").evaluate(
                            "el=>el.files[0]?.name"), "newer.json")
                expect(self.page.locator("#activity")).to_have_value("Newer fictional import")
                self.assertIn("Newer fictional import", self.page.locator("#draft").input_value())
                expect(self.page.locator("#file-draft")).to_have_value("")

    def test_latest_invalid_import_cannot_be_replaced_by_older_success(self):
        self.page.locator("#activity").fill("Preserved fictional edit")
        self.delay_file_reads()
        self.choose_delayed_file("older.json")
        self.choose_delayed_file("invalid.json")
        self.release_file_read(1, None)
        expect(self.page.locator("#errors")).to_contain_text("invalid")
        self.release_file_read(0, "Older fictional import")
        expect(self.page.locator("#activity")).to_have_value("Preserved fictional edit")
        expect(self.page.locator("#errors")).to_contain_text("invalid")
        expect(self.page.locator("#draft")).to_have_value("")

    def test_pasted_restore_supersedes_a_pending_file_import(self):
        self.page.locator("#activity").fill("Pasted fictional draft")
        self.page.locator("#save").click()
        saved = self.page.locator("#draft").input_value()
        self.delay_file_reads()
        self.choose_delayed_file("older.json")
        self.page.locator("#draft").fill(saved)
        self.page.locator("#restore").click()
        self.release_file_read(0, "Older fictional import")
        expect(self.page.locator("#activity")).to_have_value("Pasted fictional draft")
        expect(self.page.locator("#draft")).to_have_value(saved)
        expect(self.page.locator("#errors")).to_be_empty()

if __name__ == "__main__":
    unittest.main(verbosity=2)


