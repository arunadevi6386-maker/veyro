"""Executable geometry contracts for Veyro's mobile VisualViewport policy."""

import unittest


class ViewportTransitionModel:
    """Small model of the split pan and keyboard-size controller.

    Pan is a write-only, immediate concern. Size/state derives keyboard
    occlusion from normalized visual height, never from ``top + height``.
    """

    CLOSED_TOLERANCE = 8
    STABILITY_TOLERANCE = 4

    def __init__(self, state="closed", closed_height=662, generation=0):
        self.state = state
        self.closed_height = closed_height
        self.generation = generation
        self.last_pan = None
        self.pan_writes = []
        self.size_writes = []
        self.anchor_reconciliations = 0
        self.last_normalized_height = closed_height
        self.stability = None

    def transition(self, state):
        self.state = state
        self.generation += 1
        self.stability = None

    @staticmethod
    def normalized_height(height, scale):
        return height * scale

    def keyboard_inset(self, height, scale):
        inset = round(max(0, self.closed_height - self.normalized_height(height, scale)))
        return 0 if inset < 40 else inset

    def apply_pan(self, top, left=0):
        pan = (top, left)
        if pan != self.last_pan:
            self.last_pan = pan
            self.pan_writes.append(pan)
            return True
        return False

    def sample_size(self, height, scale=1, width=390, generation=None, reject_size=False):
        if generation is not None and generation != self.generation:
            return False
        if reject_size:
            return False

        normalized = self.normalized_height(height, scale)
        previous = self.stability
        compatible = bool(
            previous
            and abs(previous[0] - normalized) < self.STABILITY_TOLERANCE
            and abs(previous[1] - width) < self.STABILITY_TOLERANCE
            and abs(previous[2] - scale) < 0.02
        )
        stable = compatible
        self.stability = (normalized, width, scale)
        inset = self.keyboard_inset(height, scale)
        matches_closed = abs(normalized - self.closed_height) <= self.CLOSED_TOLERANCE

        if self.state == "opening" and inset >= 80 and stable:
            self.state = "open"
        elif self.state == "dismissing" and matches_closed and stable:
            self.state = "closed"
            self.closed_height = round(normalized)
        elif self.state == "closed" and matches_closed and stable:
            self.closed_height = round(normalized)

        if not self.size_writes or self.size_writes[-1] != (height, width):
            self.size_writes.append((height, width))
            self.anchor_reconciliations += 1
        self.last_normalized_height = normalized
        return True


class MobileViewportTransitionModelTests(unittest.TestCase):
    def test_closed_geometry_has_no_keyboard_inset(self):
        model = ViewportTransitionModel(closed_height=662)
        self.assertEqual(model.keyboard_inset(662, 1), 0)
        model.sample_size(662)
        model.sample_size(662)
        self.assertEqual(model.state, "closed")

    def test_keyboard_open_unpanned_uses_height_shrink(self):
        model = ViewportTransitionModel(closed_height=662)
        model.transition("opening")
        self.assertEqual(model.keyboard_inset(393, 1), 269)
        model.sample_size(393)
        model.sample_size(393)
        self.assertEqual(model.state, "open")

    def test_keyboard_open_panned_keeps_same_inset(self):
        model = ViewportTransitionModel(closed_height=662)
        model.transition("opening")
        model.apply_pan(269)
        self.assertEqual(model.keyboard_inset(393, 1), 269)
        model.sample_size(393)
        model.sample_size(393)
        self.assertEqual(model.state, "open")

    def test_dismissing_panned_open_geometry_does_not_close(self):
        model = ViewportTransitionModel(state="open", closed_height=662)
        model.transition("dismissing")
        model.apply_pan(269)
        model.sample_size(393)
        model.sample_size(393)
        self.assertEqual(model.state, "dismissing")

    def test_real_closed_return_requires_a_compatible_second_sample(self):
        model = ViewportTransitionModel(state="open", closed_height=662)
        model.transition("dismissing")
        model.sample_size(393)
        model.apply_pan(0)
        model.sample_size(662)
        self.assertEqual(model.state, "dismissing")
        model.sample_size(662)
        self.assertEqual(model.state, "closed")

    def test_pan_updates_immediately_even_when_size_validation_defers(self):
        model = ViewportTransitionModel(state="opening", closed_height=662)
        model.sample_size(393)
        initial_anchor_count = model.anchor_reconciliations
        self.assertTrue(model.apply_pan(269))
        self.assertFalse(model.sample_size(393, reject_size=True))
        self.assertEqual(model.pan_writes[-1], (269, 0))
        self.assertEqual(model.anchor_reconciliations, initial_anchor_count)

    def test_zoomed_closed_geometry_is_not_keyboard_open(self):
        model = ViewportTransitionModel(closed_height=662)
        self.assertEqual(model.normalized_height(413.75, 1.6), 662)
        self.assertEqual(model.keyboard_inset(413.75, 1.6), 0)
        model.sample_size(413.75, scale=1.6)
        model.sample_size(413.75, scale=1.6)
        self.assertEqual(model.state, "closed")

    def test_stale_generation_cannot_change_size_or_state(self):
        model = ViewportTransitionModel(state="open", closed_height=662, generation=5)
        prior_writes = list(model.size_writes)
        self.assertFalse(model.sample_size(662, generation=4))
        self.assertEqual(model.state, "open")
        self.assertEqual(model.closed_height, 662)
        self.assertEqual(model.size_writes, prior_writes)

    def test_pure_pan_never_reconciles_chat_anchor(self):
        model = ViewportTransitionModel(state="open", closed_height=662)
        model.sample_size(393)
        prior_anchor_count = model.anchor_reconciliations
        model.apply_pan(269)
        self.assertEqual(model.anchor_reconciliations, prior_anchor_count)

    def test_open_panned_geometry_never_overwrites_closed_baseline(self):
        model = ViewportTransitionModel(state="open", closed_height=662)
        model.apply_pan(269)
        model.sample_size(393)
        model.sample_size(393)
        self.assertEqual(model.closed_height, 662)


class StableRootVisibleFrameModel:
    """Geometry contract for the stable-root / nested-frame architecture."""

    def __init__(self, root_height=662, topbar_height=56, composer_height=96):
        self.root = {"top": 0, "height": root_height}
        self.topbar_height = topbar_height
        self.composer_height = composer_height
        self.frame = None
        self.anchor_reconciliations = 0
        self.state = "closed"

    def apply_raw_frame(self, top, height, width=390):
        previous = self.frame
        self.frame = {"top": top, "height": height, "width": width}
        height_changed = previous is None or previous["height"] != height
        if height_changed:
            self.anchor_reconciliations += 1
        return height_changed

    @property
    def topbar_top(self):
        return self.frame["top"]

    @property
    def composer_bottom(self):
        return self.frame["top"] + self.frame["height"]

    @property
    def chat_height(self):
        return self.frame["height"] - self.topbar_height - self.composer_height


class StableRootVisibleFrameTests(unittest.TestCase):
    def test_initial_load_has_a_stable_root_and_full_visible_frame(self):
        model = StableRootVisibleFrameModel()
        model.apply_raw_frame(0, 662)
        self.assertEqual(model.root, {"top": 0, "height": 662})
        self.assertEqual(model.topbar_top, 0)
        self.assertEqual(model.composer_bottom, 662)

    def test_focus_keyboard_open_reduces_only_the_visible_frame(self):
        model = StableRootVisibleFrameModel()
        model.apply_raw_frame(0, 662)
        closed_chat_height = model.chat_height
        model.state = "opening"
        model.apply_raw_frame(0, 393)
        self.assertEqual(model.root["height"], 662)
        self.assertEqual(model.composer_bottom, 393)
        self.assertEqual(model.chat_height, closed_chat_height - 269)
        self.assertEqual(model.state, "opening")

    def test_pure_pan_moves_frame_without_resizing_chat_or_root(self):
        model = StableRootVisibleFrameModel()
        model.apply_raw_frame(0, 393)
        chat_height = model.chat_height
        anchor_count = model.anchor_reconciliations
        self.assertFalse(model.apply_raw_frame(269, 393))
        self.assertEqual(model.root, {"top": 0, "height": 662})
        self.assertEqual(model.topbar_top, 269)
        self.assertEqual(model.composer_bottom, 662)
        self.assertEqual(model.chat_height, chat_height)
        self.assertEqual(model.anchor_reconciliations, anchor_count)

    def test_pure_pan_preserves_bottom_anchor(self):
        model = StableRootVisibleFrameModel()
        model.apply_raw_frame(0, 393)
        anchor_count = model.anchor_reconciliations
        model.apply_raw_frame(269, 393)
        self.assertEqual(model.anchor_reconciliations, anchor_count)

    def test_keyboard_dismissal_restores_full_frame_before_state_settles(self):
        model = StableRootVisibleFrameModel()
        model.state = "dismissing"
        model.apply_raw_frame(269, 393)
        model.apply_raw_frame(0, 662)
        self.assertEqual(model.root["height"], 662)
        self.assertEqual(model.topbar_top, 0)
        self.assertEqual(model.composer_bottom, 662)

    def test_rapid_repeated_open_close_cycles_never_move_root(self):
        model = StableRootVisibleFrameModel()
        for _ in range(50):
            model.apply_raw_frame(0, 662)
            model.apply_raw_frame(0, 393)
            model.apply_raw_frame(269, 393)
            model.apply_raw_frame(0, 662)
        self.assertEqual(model.root, {"top": 0, "height": 662})

    def test_zoomed_frame_remains_geometry_not_keyboard_state(self):
        model = StableRootVisibleFrameModel()
        model.apply_raw_frame(0, 413.75, width=243.75)
        self.assertEqual(model.root["height"], 662)
        self.assertEqual(model.frame["height"], 413.75)

    def test_orientation_width_change_updates_only_frame_dimensions(self):
        model = StableRootVisibleFrameModel()
        model.apply_raw_frame(0, 662, width=390)
        model.apply_raw_frame(0, 390, width=662)
        self.assertEqual(model.root["height"], 662)
        self.assertEqual(model.frame, {"top": 0, "height": 390, "width": 662})

    def test_composer_growth_reduces_chat_but_keeps_composer_at_frame_bottom(self):
        model = StableRootVisibleFrameModel(composer_height=96)
        model.apply_raw_frame(0, 393)
        initial_chat_height = model.chat_height
        model.composer_height = 140
        self.assertLess(model.chat_height, initial_chat_height)
        self.assertEqual(model.composer_bottom, 393)

    def test_trace_geometry_can_prove_stable_root_and_raw_frame(self):
        model = StableRootVisibleFrameModel()
        model.apply_raw_frame(269, 393)
        trace = {
            "app": dict(model.root),
            "frame": dict(model.frame),
            "topbarTop": model.topbar_top,
            "composerBottom": model.composer_bottom,
            "chatHeight": model.chat_height,
        }
        self.assertEqual(trace["app"], {"top": 0, "height": 662})
        self.assertEqual(trace["frame"], {"top": 269, "height": 393, "width": 390})
        self.assertEqual(trace["composerBottom"], 662)


class ViewportTraceSessionModel:
    """Lifecycle contract for the opt-in temporary device trace."""

    def __init__(self):
        self.active = False
        self._next_session = 0
        self.events = None
        self.session_id = None
        self.session_started_at = None

    def start(self, started_at):
        self._next_session += 1
        self.active = True
        self.events = []
        self.session_id = f"viewport-session-{self._next_session}"
        self.session_started_at = started_at
        self.events.append({"source": "TRACE_START", "at": started_at})

    def record(self, source, timestamp):
        if self.active:
            self.events.append({"source": source, "at": timestamp})

    def stop_and_export(self, exported_at):
        self.record("TRACE_STOP", exported_at)
        self.active = False
        return {
            "traceSessionId": self.session_id,
            "sessionStartedAt": self.session_started_at,
            "exportedAt": exported_at,
            "eventCount": len(self.events),
            "events": list(self.events),
        }


class ViewportTraceSessionModelTests(unittest.TestCase):
    def test_new_session_never_exports_prior_session_payload(self):
        trace = ViewportTraceSessionModel()

        trace.start("2026-09-03T17:20:00.000Z")
        trace.record("VV_RESIZE", "2026-09-03T17:20:01.000Z")
        export_a = trace.stop_and_export("2026-09-03T17:20:02.000Z")

        self.assertFalse(trace.active)
        self.assertEqual(export_a["events"][0]["source"], "TRACE_START")
        self.assertEqual(export_a["events"][-1]["source"], "TRACE_STOP")

        trace.start("2026-09-03T17:25:00.000Z")
        self.assertTrue(trace.active)
        self.assertNotEqual(trace.session_id, export_a["traceSessionId"])
        self.assertEqual(trace.events, [{"source": "TRACE_START", "at": "2026-09-03T17:25:00.000Z"}])

        trace.record("VV_SCROLL", "2026-09-03T17:25:01.000Z")
        export_b = trace.stop_and_export("2026-09-03T17:25:02.000Z")

        self.assertNotEqual(export_b["traceSessionId"], export_a["traceSessionId"])
        self.assertNotEqual(export_b["sessionStartedAt"], export_a["sessionStartedAt"])
        self.assertNotEqual(export_b, export_a)
        self.assertEqual(export_b["eventCount"], len(export_b["events"]))
        self.assertEqual(export_b["events"][0]["source"], "TRACE_START")
        self.assertEqual(export_b["events"][-1]["source"], "TRACE_STOP")

    def test_next_gesture_after_export_is_always_a_fresh_start(self):
        trace = ViewportTraceSessionModel()
        trace.start("2026-09-03T17:20:00.000Z")
        trace.stop_and_export("2026-09-03T17:20:01.000Z")

        trace.start("2026-09-03T17:30:00.000Z")
        self.assertTrue(trace.active)
        self.assertEqual(len(trace.events), 1)
        self.assertEqual(trace.events[0]["source"], "TRACE_START")


if __name__ == "__main__":
    unittest.main()
