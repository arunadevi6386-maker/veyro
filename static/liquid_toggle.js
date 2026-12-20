(() => {
    "use strict";

    const selector = "[data-liquid-toggle]";
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const motions = new Map();
    const pointers = new Map();
    let frame = 0;

    function checked(control) {
        return control.matches("input") ? control.checked : control.getAttribute("aria-checked") === "true";
    }

    function trackFor(control) {
        if (control.matches("input")) return control.nextElementSibling;
        return control.querySelector(":scope > .liquid-toggle-track");
    }

    function restingPose(position) {
        return { x: position, scaleX: 1, scaleY: 1 };
    }

    function currentPose(thumb) {
        const matrix = new DOMMatrixReadOnly(getComputedStyle(thumb).transform);
        return { x: matrix.m41, scaleX: matrix.m11, scaleY: matrix.m22 };
    }

    function transform({ x, scaleX, scaleY }) {
        return `translateX(${x}px) scale(${scaleX}, ${scaleY})`;
    }

    function clear(control) {
        const motion = motions.get(control);
        if (!motion) return;
        motions.delete(control);
        motion.animation.onfinish = null;
        motion.animation.cancel();
    }

    function scheduleCheck() {
        if (!frame) frame = requestAnimationFrame(checkMotions);
    }

    function checkMotions() {
        frame = 0;
        let running = false;
        for (const [control, motion] of motions) {
            if (!control.isConnected || control.closest("[hidden]")) {
                clear(control);
                continue;
            }
            if (checked(control) !== motion.destination) move(control, motion.destination);
            running ||= motion.animation.pending || motion.animation.playState === "running";
        }
        if (running) scheduleCheck();
    }

    function play(control, thumb, destination, phase, keyframes, duration, easing) {
        clear(control);
        const animation = thumb.animate(keyframes, { duration, easing, fill: "both" });
        const motion = { animation, destination, phase, thumb };
        motions.set(control, motion);
        animation.onfinish = () => {
            if (motions.get(control) !== motion) return;
            if (checked(control) !== destination) move(control, destination);
            else if (phase !== "press") clear(control);
        };
        scheduleCheck();
        return motion;
    }

    function visibleThumb(control, track) {
        if (reducedMotion.matches || !control.getClientRects().length) return null;
        const thumb = track?.firstElementChild;
        return thumb && typeof thumb.animate === "function" ? thumb : null;
    }

    function move(control, previous) {
        const destination = checked(control);
        const motion = motions.get(control);
        if (previous === destination || (motion?.phase === "move" && motion.destination === destination)) return;
        const track = trackFor(control);
        const thumb = visibleThumb(control, track);
        if (!thumb) {
            clear(control);
            return;
        }
        const distance = parseFloat(getComputedStyle(track).getPropertyValue("--liquid-toggle-travel"));
        const start = motion ? currentPose(thumb) : restingPose(previous ? distance : 0);
        const end = destination ? distance : 0;
        const direction = destination ? 1 : -1;
        const stretch = start.x + direction * Math.min(10, Math.abs(end - start.x));
        const keyframes = [
            { offset: 0, transform: transform(start), easing: "cubic-bezier(.2,.65,.4,1)" },
            { offset: .24, transform: transform({ x: stretch, scaleX: 1.35, scaleY: .83 }),
                easing: "cubic-bezier(.24,.1,.3,1)" },
            { offset: .63, transform: transform({ x: end + direction * 2, scaleX: .91, scaleY: 1.08 }) },
            { offset: .82, transform: transform({ x: end - direction, scaleX: 1.04, scaleY: .97 }) },
            { offset: 1, transform: transform(restingPose(end)) },
        ];
        play(control, thumb, destination, "move", keyframes, 240, "linear");
    }

    function press(control) {
        if (!control || motions.has(control) || control.matches(':disabled, [aria-disabled="true"]')) return;
        const thumb = visibleThumb(control, trackFor(control));
        if (!thumb) return;
        const start = currentPose(thumb);
        return play(control, thumb, checked(control), "press", [
            { transform: transform(start) },
            { transform: transform({ ...start, scaleX: 1.12, scaleY: .90 }) },
        ], 65, "ease-out");
    }

    function release(control, motion) {
        if (!motion || motion.phase !== "press") return;
        // Native click and change can follow pointerup or keyup. Let either
        // replace the press animation before restoring an uncommitted press.
        requestAnimationFrame(() => {
            if (motions.get(control) !== motion) return;
            if (!control.isConnected || reducedMotion.matches) {
                clear(control);
                return;
            }
            const pose = currentPose(motion.thumb);
            play(control, motion.thumb, motion.destination, "release", [
                { transform: transform(pose) },
                { transform: transform(restingPose(pose.x)) },
            ], 65, "ease-out");
        });
    }

    function actionControl(target) {
        return target.closest(selector) || target.closest("label")?.querySelector(`input${selector}`);
    }

    function endPointer(event) {
        const entry = pointers.get(event.pointerId);
        if (!entry) return;
        pointers.delete(event.pointerId);
        release(entry.control, entry.motion);
    }

    document.addEventListener("pointerdown", event => {
        if (event.button !== 0 || !(event.target instanceof Element)) return;
        endPointer(event);
        const control = actionControl(event.target);
        const motion = press(control);
        if (motion) pointers.set(event.pointerId, { control, motion });
    }, true);
    window.addEventListener("pointerup", endPointer, true);
    window.addEventListener("pointercancel", endPointer, true);

    document.addEventListener("keydown", event => {
        if (!event.repeat && (event.key === " " || event.key === "Enter" && event.target.matches?.(`button${selector}`))
            && event.target.matches?.(selector)) press(event.target);
    }, true);
    document.addEventListener("keyup", event => {
        if (event.key === " " || event.key === "Enter") release(event.target, motions.get(event.target));
    }, true);
    document.addEventListener("change", event => {
        const control = event.target;
        if (control.matches?.(`input${selector}`)) move(control, !control.checked);
    }, true);

    new MutationObserver(records => {
        const previousStates = new Map();
        for (const { target, oldValue } of records) {
            if (target.matches(`button${selector}`) && oldValue !== null && !previousStates.has(target)) {
                previousStates.set(target, oldValue === "true");
            }
        }
        for (const [control, previous] of previousStates) move(control, previous);
    }).observe(document.documentElement, {
        subtree: true, attributes: true, attributeOldValue: true, attributeFilter: ["aria-checked"],
    });

    function reset() {
        if (frame) cancelAnimationFrame(frame);
        frame = 0;
        for (const control of motions.keys()) clear(control);
        pointers.clear();
    }
    window.addEventListener("blur", reset);
    window.addEventListener("pagehide", reset);
    document.addEventListener("visibilitychange", () => { if (document.hidden) reset(); });
    reducedMotion.addEventListener("change", reset);
})();
