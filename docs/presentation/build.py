"""Build the Harmony deck, speaker script, and demo table from presentation.json."""

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


HERE = Path(__file__).resolve().parent
CONTENT = json.loads((HERE / "presentation.json").read_text(encoding="utf-8"))
SLIDES = CONTENT["slides"]
DEMO = CONTENT["demo"]

BG = "112229"
PANEL = "1B343C"
PANEL2 = "25434B"
WHITE = "F5FAF8"
MUTED = "C2D4D5"
GREEN = "83E6B7"
BLUE = "90BBF1"
AMBER = "F4CB88"


def color(hex_value):
    return RGBColor.from_string(hex_value)


def seconds(timestamp):
    minutes, remainder = map(int, timestamp.split(":"))
    return minutes * 60 + remainder


def timing(item):
    duration = seconds(item["end"]) - seconds(item["start"])
    return f'{item["start"]}–{item["end"]} · {duration // 60}:{duration % 60:02}'


def text(slide, x, y, width, height, value, size=19, ink=WHITE, bold=False,
         align=PP_ALIGN.LEFT):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(width), Inches(height))
    frame = shape.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.text = value
    for paragraph in frame.paragraphs:
        paragraph.alignment = align
        paragraph.font.name = "Aptos"
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = color(ink)
    return shape


def rect(slide, x, y, width, height, fill=PANEL, outline=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                   Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color(fill)
    if outline:
        shape.line.color.rgb = color(outline)
        shape.line.width = Pt(1.2)
    else:
        shape.line.fill.background()
    return shape


def line(slide, x1, y1, x2, y2, ink=MUTED, width=1):
    shape = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                       Inches(x2), Inches(y2))
    shape.line.color.rgb = color(ink)
    shape.line.width = Pt(width)


def card(slide, x, y, width, height, title, subtitle, accent=GREEN):
    rect(slide, x, y, width, height)
    rect(slide, x, y, .045, height, accent)
    text(slide, x + .20, y + .12, width - .36, .42, title, 21, accent, True)
    text(slide, x + .20, y + .56, width - .38, height - .65, subtitle, 16, MUTED)


def arrow(slide, x, y, direction="→", ink=GREEN):
    text(slide, x, y, .42, .38, direction, 25, ink, True, PP_ALIGN.CENTER)


def base(deck, item, reference=""):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color(BG)
    if item["n"] not in (1, 9):
        text(slide, .65, .47, 12, .70, item["title"], 34, WHITE, True)
    line(slide, .65, 6.91, 12.68, 6.91, PANEL2)
    text(slide, .65, 7.01, 11.2, .24, reference, 11, MUTED)
    text(slide, 12.12, 7.01, .53, .24, str(item["n"]), 11, MUTED,
         align=PP_ALIGN.RIGHT)
    notes = slide.notes_slide.notes_text_frame
    notes.text = f'{timing(item)}\n{item["cue"]}\n\n' + "\n\n".join(item["speech"])
    if item["n"] == 1:
        notes.text += "\n\nLIVE DEMO\n" + "\n\n".join(
            f'{timing(step)} · {step["screen"]}\n{step["action"].replace("**", "")}\n'
            + "\n".join(step["speech"]) for step in DEMO)
    return slide


def opening(slide):
    text(slide, .68, 1.00, 12, 1.22, "Harmony", 72, WHITE, True)
    text(slide, .72, 2.30, 11.7, .59, "Music that adapts. A companion that learns.", 31, GREEN, True)
    card(slide, .72, 3.64, 3.60, 1.20, "Smartwatch", "Heart rate, movement, sleep")
    arrow(slide, 4.35, 4.02)
    card(slide, 4.83, 3.64, 3.60, 1.20, "iPhone", "Estimate, recommend, learn")
    arrow(slide, 8.46, 4.02)
    card(slide, 8.94, 3.64, 3.60, 1.20, "Your music library", "Familiar tracks for this moment")
    text(slide, .72, 5.40, 11.8, .55, "Your health data stays yours.", 25, WHITE, True)


def architecture(slide):
    rect(slide, 2.89, 1.55, 6.78, 4.92, BG, GREEN)
    text(slide, 3.13, 1.72, 6.11, .43, "On the iPhone", 24, GREEN, True)
    card(slide, 3.14, 2.30, 6.26, 1.08, "HealthKit + SwiftData", "Read in memory • store summaries and feedback")
    card(slide, 3.14, 3.57, 6.26, 1.08, "Local state AI", "Core ML inference • personal refit • queue learning")
    card(slide, 3.14, 4.84, 6.26, 1.08, "Music selection", "Cached scores • track choice • explanations")
    arrow(slide, 6.05, 3.29, "↓")
    arrow(slide, 6.05, 4.56, "↓")
    text(slide, .68, 2.55, 1.77, .98, "Watch\nhealth readings", 20, WHITE, True)
    arrow(slide, 2.36, 2.83)
    line(slide, 9.41, 5.35, 9.81, 5.35, BLUE, 1.4)
    line(slide, 9.81, 4.01, 9.81, 5.35, BLUE, 1.4)
    arrow(slide, 9.81, 3.82, "↔", BLUE)
    text(slide, 10.29, 3.47, 2.29, .39, "Spotify", 22, BLUE, True)
    text(slide, 10.29, 3.92, 2.29, .64, "Sign-in, library,\nplayback", 16, MUTED)
    arrow(slide, 9.81, 5.16, "↔", BLUE)
    text(slide, 10.29, 4.88, 2.29, .39, "Scoring Worker", 20, BLUE, True)
    text(slide, 10.29, 5.34, 2.29, .82, "Song metadata and\npublic reference tracks", 15, MUTED)


def pipeline(slide):
    card(slide, .68, 1.53, 5.82, 1.34, "Training examples",
         "EmoPhone: Fitbit readings + in-the-moment self-reports", BLUE)
    arrow(slide, 6.58, 2.00)
    card(slide, 7.08, 1.53, 5.55, 1.34, "Shipped model",
         "Python logistic regression → Core ML", BLUE)
    for x, title, subtitle in (
        (.68, "Read", "Heart rate, steps, sleep"),
        (3.74, "Compare", "Recent windows + 14-day personal reference"),
        (6.80, "Build features", "17 inputs, including time of day"),
        (9.86, "Estimate", "Chance of being above your usual energy"),
    ):
        card(slide, x, 3.37, 2.74, 1.63, title, subtitle)
    for x in (3.39, 6.45, 9.51):
        arrow(slide, x, 3.93)
    text(slide, .70, 5.55, 11.7, .56,
         "No heart rate in the last 30 minutes? Use the clock-only model.", 22, AMBER, True)


# Figure inputs transcribed from index.md, tables IV and VI.
HELD_OUT = [("Clock only", .534), ("Clock + heart rate", .570), ("17-input model", .597)]
REPLAY = [("Days 4–7", .534, .736), ("Days 8–14", .516, .820)]
SHARED_CV = .572
EXTERNAL = .496


def benchmark(slide):
    text(slide, .70, 1.48, 8.31, .43, "EmoPhone held-out wave · AUROC", 23, WHITE, True)
    x0, width = 3.58, 4.72
    for i, (label, value) in enumerate(HELD_OUT):
        y = 2.30 + .82 * i
        ink = GREEN if i == 2 else BLUE
        text(slide, .72, y - .06, 2.75, .43, label, 19, WHITE, i == 2)
        rect(slide, x0, y, width, .31, PANEL2)
        rect(slide, x0, y, width * (value - .5) / .11, .31, ink)
        text(slide, 8.45, y - .06, .75, .43, f"{value:.3f}", 19, ink, True)
    for label in (.50, .55, .60):
        x = x0 + width * (label - .5) / .11
        text(slide, x - .28, 4.95, .56, .30, f"{label:.2f}", 13, MUTED,
             align=PP_ALIGN.CENTER)
    card(slide, 9.46, 1.61, 3.14, 1.55, "Cross-validation", f"{SHARED_CV:.3f} · 17 inputs")
    card(slide, 9.46, 3.37, 3.14, 1.55, "External test", f"{EXTERNAL:.3f} · UC Irvine", AMBER)
    text(slide, .72, 5.69, 11.7, .53,
         "0.50 = chance. Larger models offered no clear validation gain.", 20, MUTED)


def learning_loop(slide):
    card(slide, .74, 1.61, 3.28, 1.29, "Observe", "Watch readings + chosen moment")
    arrow(slide, 4.22, 2.10)
    card(slide, 4.85, 1.61, 3.62, 1.29, "Recommend", "Estimate starting energy → queue")
    arrow(slide, 8.67, 2.10)
    card(slide, 9.28, 1.61, 3.31, 1.29, "Respond", "Check in, skip, like, rate fit")
    arrow(slide, 10.80, 3.05, "↓")
    card(slide, 6.87, 3.62, 5.72, 1.16, "Check-ins → energy estimate", "Refit one offset from recent labelled answers")
    card(slide, 6.87, 5.01, 5.72, 1.16, "Playback → queue strategy", "Learn the pace for each situation", BLUE)
    card(slide, .74, 4.17, 4.94, 1.51, "Use it next time", "Both updates can shape the next queue")
    arrow(slide, 6.06, 4.62, "←")
    arrow(slide, 1.89, 3.31, "↑")


def replay(slide):
    text(slide, .70, 1.43, 8.23, .50, "EmoPhone replay · two check-ins per day", 23, WHITE, True)
    text(slide, .70, 1.97, 8.32, .34, "Pooled AUROC across participants", 16, MUTED)
    x0, width = 2.79, 5.08
    for index, (label, shared, personal) in enumerate(REPLAY):
        y = 2.63 + 1.25 * index
        text(slide, .72, y + .13, 1.92, .36, label, 19, WHITE, True)
        for offset, value, ink in ((0, shared, BLUE), (.40, personal, GREEN)):
            rect(slide, x0, y + offset, width, .28, PANEL2)
            rect(slide, x0, y + offset, width * (value - .50) / .35, .28, ink)
            text(slide, 8.02, y + offset - .05, .85, .40, f"{value:.3f}", 17, ink, True)
    rect(slide, .73, 5.55, .17, .17, BLUE)
    text(slide, 1.01, 5.46, 2.30, .35, "Shared model", 16, MUTED)
    rect(slide, 3.40, 5.55, .17, .17, GREEN)
    text(slide, 3.68, 5.46, 2.40, .35, "Personal offset", 16, MUTED)
    card(slide, 9.30, 1.73, 3.31, 2.17, "Core ML challenger",
         "Offline weight updates lost to the offset in all 5 folds.", AMBER)
    card(slide, 9.30, 4.15, 3.31, 1.82, "Debug only",
         "Train now fits a copy and saves a comparison.", BLUE)


def queue(slide):
    card(slide, .72, 1.64, 3.60, 1.70, "Look up", "MuSe tag-based catalog\n11.4% match in one library")
    arrow(slide, 4.34, 2.21)
    card(slide, 4.84, 1.64, 3.60, 1.70, "Estimate gaps", "Song metadata + reference tracks\nLocal neighbors when available")
    arrow(slide, 8.47, 2.21)
    card(slide, 8.96, 1.64, 3.60, 1.70, "Build a queue", "Match the energy plan and rank tracks within the situation")
    card(slide, .72, 4.07, 5.70, 1.74, "Across sessions",
         "Choose a pace: gradual, early move, or longer match. Learn from fit, skips and likes.", BLUE)
    card(slide, 6.76, 4.07, 5.80, 1.74, "During a session",
         "Two early skips can trigger one replan of the remaining songs.", AMBER)


def pilot(slide):
    text(slide, .70, 1.40, 12.0, .44, "One participant · 26 Nov–2 Dec 2026", 23, WHITE, True)
    card(slide, .72, 2.02, 5.70, 1.41, "Day 1 · Learning switched on",
         "Both loops active from the first evening")
    card(slide, 6.74, 2.02, 5.82, 1.41, "Day 6 · Phase 7 installed",
         "Stored counts preserved • local checks completed")
    card(slide, .72, 3.92, 5.70, 1.79, "Earlier device benchmark",
         "0.34 s median to show a queue\n0.13–0.15 s for a fresh estimate", BLUE)
    card(slide, 6.74, 3.92, 5.82, 1.79, "Pilot evidence",
         "Real-device feasibility. Final fit, skip and personal-accuracy aggregates unavailable.", AMBER)


def conclusion(slide):
    text(slide, .73, 1.16, 11.88, 1.02, "Harmony learns from you.", 49, GREEN, True)
    text(slide, .73, 2.27, 11.88, .99, "Your health data stays yours.", 45, WHITE, True)
    card(slide, .74, 4.20, 3.68, 1.41, "Read the moment", "Smartwatch signals")
    card(slide, 4.82, 4.20, 3.68, 1.41, "Play familiar music", "Your library, your chosen goal")
    card(slide, 8.90, 4.20, 3.68, 1.41, "Learn on-device", "Check-ins and listening feedback")


def backup(deck):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide._element.set("show", "0")
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color(BG)
    text(slide, .65, .37, 12, .63, "Demo fallback", 34, WHITE, True)
    text(slide, .65, 1.05, 12, .34, "Archived project captures · earlier build and example history", 17, AMBER)
    for x, name, label in ((1.00, "home", "Choose the moment"), (4.13, "player", "See the reason"),
                           (7.28, "queue", "Check the songs"), (10.38, "learned", "See what changed")):
        path = HERE.parent / "blog" / f"{name}.png"
        with Image.open(path) as picture:
            width, height = picture.size
        scale = min(2.32 / width, 4.44 / height)
        w, h = width * scale, height * scale
        slide.shapes.add_picture(str(path), Inches(x + (2.32 - w) / 2),
                                 Inches(1.54 + (4.44 - h) / 2), Inches(w), Inches(h))
        text(slide, x - .12, 6.12, 2.56, .44, label, 15, WHITE, True, PP_ALIGN.CENTER)
    slide.notes_slide.notes_text_frame.text = (
        "Untimed fallback. Say that these are earlier app captures and the learning history "
        "is an example. Use the slides to explain the current queue curve and input contributions. "
        "Return to slide 2 by 5:20."
    )


def build_powerpoint():
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.3333), Inches(7.5)
    deck.core_properties.title = "Harmony — Final project presentation"
    deck.core_properties.subject = "On-device learning and privacy-first music recommendations"
    renderers = (opening, architecture, pipeline, benchmark, learning_loop, replay, queue, pilot, conclusion)
    sources = (
        "CSE 406 Software Engineering · Team G02 · Hanyang University",
        "Sources  •  HealthKitProvider  /  HarmonyStore  /  QueueMaker  /  WorkerClient",
        "Sources  •  Submission C, §V and §VII  /  StateEstimator  /  FeatureBuilder",
        "Sources  •  Project blog, Table IV and Phase 7 experiment M4",
        "Sources  •  PersonalLayer  /  CheckInRecorder  /  QueueStart  /  QueueBandit",
        "Sources  •  Project blog, Table VI  /  PROJECT §6.9, M8  /  EnergyShadow",
        "Sources  •  Project blog, MuSe coverage and Phase 7  /  SongScorer  /  PlayerController",
        "Sources  •  Pilot protocol §10.6–10.7  /  Submission C §VII-E",
        "CSE 406 Software Engineering · Team G02 · Hanyang University",
    )
    for item, renderer, source in zip(SLIDES, renderers, sources, strict=True):
        renderer(base(deck, item, source))
    backup(deck)
    deck.save(HERE / "Harmony.pptx")


def build_script():
    schedule = [SLIDES[0], *DEMO, *SLIDES[1:]]
    assert seconds(schedule[0]["start"]) == 0 and seconds(schedule[-1]["end"]) == 900
    assert all(current["end"] == following["start"] for current, following in zip(schedule, schedule[1:]))
    assert seconds(DEMO[-1]["end"]) - seconds(DEMO[0]["start"]) <= 300
    words = sum(len(" ".join(item["speech"]).split()) for item in schedule)
    document = [
        "# Harmony oral presentation",
        f"*15:00 total · 4:35 live demo · {words:,} spoken words by whitespace count.*",
        "Use one presenter throughout, as in the previous script. If someone else drives the demo, "
        "keep the narration with the presenter and use the same cues. Speak the unlabelled paragraphs. "
        "The slide titles, times, and italicized cues are for rehearsal.",
    ]
    for item in schedule:
        if "n" in item:
            document.extend([
                f'## Slide {item["n"]} · {item["title"]} · {timing(item)}',
                f'*On screen — {item["visual"]}*',
                f'*Presenter cue — {item["cue"]}*',
            ])
        else:
            document.extend([
                f'## Live demo · {item["title"]} · {timing(item)}',
                f'*On screen — {item["screen"]}*',
                f'*Presenter cue — {item["action"]}*',
            ])
        document.extend(item["speech"])
        if item.get("n", 0) in range(2, 9):
            document.append(f'*Advance to slide {item["n"] + 1} at {item["end"]}.*')
        if "n" not in item:
            document.append(f'*Transition — {item["next"]}*')
    document.extend([
        "## Untimed backup",
        "Slide 10 is hidden during the normal show. It contains archived app captures. "
        "Use it only if the prepared recording and the live or bundled demo are unavailable. "
        "Return to slide 2 at 5:20. See the [demo guide](demo-guide.md) for the exact fallback lines.",
    ])
    (HERE / "oral-script.md").write_text("\n\n".join(document) + "\n", encoding="utf-8")


def build_demo():
    setup = (HERE / "demo-preflight.txt").read_text(encoding="utf-8").strip()
    header = [
        "| Timing | Écran | Action à effectuer | Texte à prononcer | Message clé |",
        "|---|---|---|---|---|",
    ]
    for step in DEMO:
        action = f'{step["action"]}<br><br>**Transition** — {step["next"]}'
        speech = "<br><br>".join(step["speech"])
        header.append(f'| {timing(step)} | {step["screen"]} | {action} | {speech} | {step["key"]} |')
    guide = "# Harmony live demo guide\n\n" + setup + "\n\n## Running order\n\n" + "\n".join(header)
    (HERE / "demo-guide.md").write_text(guide + "\n", encoding="utf-8")


if __name__ == "__main__":
    build_script()
    build_demo()
    build_powerpoint()
