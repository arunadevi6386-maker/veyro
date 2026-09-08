"""Focused contracts for latest-wins mobile visible-frame RAF writes."""

import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class VisibleFrameRafCoalescerModel:
    """A small, deterministic model of the dedicated frame-write queue."""

    def __init__(self, generation=0):
        self.generation = generation
        self.pending = None
        self.raf_pending = False
        self.applied = None
        self.applies = []

    def queue(self, geometry):
        # Deliberately copy only raw frame geometry: no inset or normalization
        # participates in this visible-frame path.
        self.pending = dict(geometry)
        self.raf_pending = True

    def reset(self):
        self.pending = None
        self.raf_pending = False

    def advance_generation(self):
        self.generation += 1
        self.reset()

    def run_frame(self):
        if not self.raf_pending:
            return {"changed": False, "heightChanged": False, "widthChanged": False}
        geometry = self.pending
        self.pending = None
        self.raf_pending = False
        previous = self.applied
        if geometry is None:
            return {"changed": False, "heightChanged": False, "widthChanged": False}
        changed = previous is None or any(previous[key] != geometry[key] for key in ("top", "left", "height", "width"))
        height_changed = previous is None or previous["height"] != geometry["height"]
        width_changed = previous is None or previous["width"] != geometry["width"]
        if changed:
            self.applied = geometry
            self.applies.append(dict(geometry))
        return {"changed": changed, "heightChanged": height_changed if changed else False, "widthChanged": width_changed if changed else False}


class VisibleFrameRafCoalescerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = (ROOT / "static" / "script_v2.js").read_text(encoding="utf-8")

    def test_multiple_events_before_one_raf_apply_only_latest_geometry_once(self):
        queue = VisibleFrameRafCoalescerModel()
        queue.queue({"top": 0, "left": 0, "height": 600, "width": 390})
        queue.queue({"top": 24, "left": 0, "height": 500, "width": 390})
        queue.queue({"top": 269, "left": 0, "height": 393, "width": 390})

        queue.run_frame()
        self.assertEqual(queue.applies, [{"top": 269, "left": 0, "height": 393, "width": 390}])

    def test_raw_top_and_height_are_preserved_including_panned_safari_geometry(self):
        queue = VisibleFrameRafCoalescerModel()
        raw = {"top": 269, "left": 0, "height": 393, "width": 390}
        queue.queue(raw)
        queue.run_frame()
        self.assertEqual(queue.applied, raw)
        self.assertEqual(queue.applied["top"], 269)
        self.assertEqual(queue.applied["height"], 393)

    def test_no_keyboard_inset_rewrites_visible_frame_geometry(self):
        frame_writer = self.script.split("function syncMobileVisibleFrame", 1)[1].split("function cancelMobileVisibleFrameWrite", 1)[0]
        coalescer = self.script.split("function scheduleMobileVisibleFrameWrite", 1)[1].split("function captureMobileKeyboardOpenAnchor", 1)[0]
        self.assertNotIn("getKeyboardInset", frame_writer)
        self.assertNotIn("getKeyboardInset", coalescer)
        self.assertIn("geometry: sample.geometry", coalescer)
        self.assertIn("syncMobileVisibleFrame(window.visualViewport, pending.geometry)", coalescer)

    def test_pure_pan_does_not_manufacture_height_changed(self):
        queue = VisibleFrameRafCoalescerModel()
        queue.queue({"top": 0, "left": 0, "height": 393, "width": 390})
        queue.run_frame()
        queue.queue({"top": 269, "left": 0, "height": 393, "width": 390})
        result = queue.run_frame()
        self.assertTrue(result["changed"])
        self.assertFalse(result["heightChanged"])

    def test_real_height_change_still_reports_height_changed(self):
        queue = VisibleFrameRafCoalescerModel()
        queue.queue({"top": 0, "left": 0, "height": 662, "width": 390})
        queue.run_frame()
        queue.queue({"top": 0, "left": 0, "height": 393, "width": 390})
        self.assertTrue(queue.run_frame()["heightChanged"])

    def test_reset_cancels_pending_frame_and_orientation_generation_cannot_apply_stale_geometry(self):
        queue = VisibleFrameRafCoalescerModel()
        queue.queue({"top": 269, "left": 0, "height": 393, "width": 390})
        queue.reset()
        self.assertFalse(queue.run_frame()["changed"])

        queue.queue({"top": 269, "left": 0, "height": 393, "width": 390})
        queue.advance_generation()
        self.assertFalse(queue.run_frame()["changed"])
        self.assertIsNone(queue.applied)

    def test_source_has_one_dedicated_latest_wins_raf_and_reset_cancellation(self):
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal", 1)[0]
        coalescer = self.script.split("function scheduleMobileVisibleFrameWrite(sample)", 1)[1].split("function captureMobileKeyboardOpenAnchor", 1)[0]
        reset = self.script.split("function resetMobileVisibleFrame()", 1)[1].split("function formatMobileViewportCssPx", 1)[0]
        orientation = self.script.rsplit('window.addEventListener(\n    "orientationchange",', 1)[1].split(");\n\nif (input)", 1)[0]
        self.assertIn("pendingMobileVisibleFrameGeometry = {", coalescer)
        self.assertIn("if (mobileVisibleFrameWriteRaf !== null) return;", coalescer)
        self.assertIn("const pending = pendingMobileVisibleFrameGeometry;", coalescer)
        self.assertIn("pendingMobileVisibleFrameGeometry = null;", coalescer)
        self.assertIn("pending.generation !== mobileViewportGeneration", coalescer)
        self.assertIn("scheduleMobileVisibleFrameWrite(pendingMobileViewportSample);", scheduler)
        self.assertNotIn("syncMobileVisibleFrame(\n        window.visualViewport", scheduler)
        self.assertIn("cancelMobileVisibleFrameWrite();", reset)
        self.assertIn("cancelScheduledMobileViewportSync();", orientation)

    def test_keyboard_state_validation_remains_in_the_existing_separate_raf(self):
        scheduler = self.script.split('function scheduleMobileViewportSync(eventName = "SYNC")', 1)[1].split("function beginSendButtonKeyboardDismissal", 1)[0]
        self.assertIn("const decision = mobileViewportSampleDecision(sample);", scheduler)
        self.assertIn("const applied = syncMobileViewportHeight(sample);", scheduler)
        self.assertIn("if (!decision.accepted)", scheduler)
        self.assertIn("sample.visibleFrameHeightChanged = pendingMobileVisibleFrameHeightChanged;", scheduler)
        self.assertIn('recordViewportTrace("RAW_EVENT_GEOMETRY"', scheduler)
        self.assertIn('recordViewportTrace("FRAME_GEOMETRY_APPLIED"', self.script)


if __name__ == "__main__":
    unittest.main()
