"""Derive transparent, orb-only animations from the approved Voice GIFs.

The approved files are poster-shaped compositions.  This script keeps their
orb frames and timing, removes the baked-in text area, and reconstructs alpha
from the near-black background so the animation can sit directly on the Voice
panel.  It is deterministic and intentionally does not modify the sources.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageChops, ImageEnhance, ImageSequence


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "assets" / "voice-orb"
OUTPUT_DIR = ROOT / "static" / "voice" / "orb"

SOURCES = {
    "idle": "veyro_idle_professional_v2.gif",
    # The approved Listening poster contains many crossing orbital lines. Use
    # the approved calm glass motion as its base and let the state-specific UI
    # glow communicate listening without retaining music-visualizer clutter.
    "listening": "veyro_idle_professional_v2.gif",
    "thinking": "veyro_thinking_professional_v2.gif",
    "speaking": "veyro_speaking_professional_v2.gif",
}

# The four approved posters share the same composition.  This square contains
# every orb ring/particle while the native-text cutoff excludes the first row
# of the baked-in labels.
CROP_BOX = (120, 120, 480, 480)
ORB_CENTER = (300, 300)
TEXT_CUTOFF_Y = 508
CORE_SOLID_RADIUS = 135.0
CORE_FEATHER_RADIUS = 140.0
TRACE_LIMITS = {
    "idle": (154.0, 150),
    "listening": (154.0, 165),
    "thinking": (154.0, 155),
    "speaking": (154.0, 145),
}


def _presentation_masks(name: str) -> tuple[Image.Image, Image.Image, Image.Image]:
    width = CROP_BOX[2] - CROP_BOX[0]
    height = CROP_BOX[3] - CROP_BOX[1]
    core = Image.new("L", (width, height))
    cutoff = Image.new("L", (width, height))
    trace = Image.new("L", (width, height))
    core_pixels = core.load()
    cutoff_pixels = cutoff.load()
    trace_pixels = trace.load()
    trace_radius, trace_opacity = TRACE_LIMITS[name]
    for y in range(height):
        source_y = y + CROP_BOX[1]
        cutoff_alpha = 255 if source_y < TEXT_CUTOFF_Y - 5 else max(
            0, min(255, round(255 * (TEXT_CUTOFF_Y - source_y) / 5))
        )
        for x in range(width):
            source_x = x + CROP_BOX[0]
            radius = ((source_x - ORB_CENTER[0]) ** 2 + (source_y - ORB_CENTER[1]) ** 2) ** 0.5
            if radius <= CORE_SOLID_RADIUS:
                core_alpha = 255
            elif radius < CORE_FEATHER_RADIUS:
                core_alpha = round(
                    255 * (CORE_FEATHER_RADIUS - radius)
                    / (CORE_FEATHER_RADIUS - CORE_SOLID_RADIUS)
                )
            else:
                core_alpha = 0
            if radius <= CORE_FEATHER_RADIUS:
                trace_alpha = 255
            elif radius < trace_radius:
                trace_alpha = round(
                    trace_opacity * (trace_radius - radius)
                    / (trace_radius - CORE_FEATHER_RADIUS)
                )
            else:
                trace_alpha = 0
            core_pixels[x, y] = core_alpha
            cutoff_pixels[x, y] = cutoff_alpha
            trace_pixels[x, y] = trace_alpha
    return core, cutoff, trace


def _derive_frame(
    frame: Image.Image,
    masks: tuple[Image.Image, Image.Image, Image.Image],
    name: str,
) -> Image.Image:
    rgb = frame.convert("RGB")
    if name == "listening":
        rgb = ImageEnhance.Brightness(rgb).enhance(1.06)
        rgb = ImageEnhance.Color(rgb).enhance(1.04)
    cropped = rgb.crop(CROP_BOX)
    red, green, blue = cropped.split()
    maximum_channel = ImageChops.lighter(
        ImageChops.lighter(red, green),
        blue,
    )
    # Reject near-black contamination decisively. Brighter cyan/violet detail
    # ramps up quickly, while state-specific trace masks keep only a restrained
    # amount of exterior energy around the glass sphere.
    alpha_lut = [max(0, min(255, (value - 120) * 8)) for value in range(256)]
    detail_alpha = maximum_channel.point(alpha_lut)
    core_mask, cutoff_mask, trace_mask = masks
    detail_alpha = ImageChops.multiply(detail_alpha, trace_mask)
    alpha = ImageChops.lighter(core_mask, detail_alpha)
    alpha = ImageChops.multiply(alpha, cutoff_mask)
    output = cropped.convert("RGBA")
    output.putalpha(alpha)
    return output


def build_asset(name: str, filename: str) -> Path:
    source_path = SOURCE_DIR / filename
    if not source_path.is_file():
        raise FileNotFoundError(source_path)

    with Image.open(source_path) as source:
        frames = []
        durations = []
        masks = _presentation_masks(name)
        default_duration = int(source.info.get("duration", 60))
        loop = int(source.info.get("loop", 0))
        for frame in ImageSequence.Iterator(source):
            frames.append(_derive_frame(frame.copy(), masks, name))
            durations.append(int(frame.info.get("duration", default_duration)))

    output_path = OUTPUT_DIR / f"{name}.png"
    temporary_path = OUTPUT_DIR / f".{name}.png.tmp"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        temporary_path,
        format="PNG",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=loop,
        disposal=1,
        blend=0,
        optimize=True,
        compress_level=9,
    )
    temporary_path.replace(output_path)
    return output_path


def main() -> None:
    for name, filename in SOURCES.items():
        output = build_asset(name, filename)
        print(output.relative_to(ROOT))


if __name__ == "__main__":
    main()
