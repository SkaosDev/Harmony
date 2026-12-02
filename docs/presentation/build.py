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


def spoken(item):
    """The paragraphs said aloud: a slide's speech, or the lines of a demo step's beats."""
    return item["speech"] if "speech" in item else [beat["say"] for beat in item["beats"]]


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
    if item["n"] not in (1, len(SLIDES)):
        text(slide, .65, .47, 12, .70, item["title"], 34, WHITE, True)
    line(slide, .65, 6.91, 12.68, 6.91, PANEL2)
    text(slide, .65, 7.01, 11.2, .24, reference, 11, MUTED)
    text(slide, 12.12, 7.01, .53, .24, str(item["n"]), 11, MUTED,
         align=PP_ALIGN.RIGHT)
    notes = slide.notes_slide.notes_text_frame
    notes.text = f'{timing(item)}\n{item["cue"]}\n\n' + "\n\n".join(item["speech"])
    if item["n"] == 1:
        notes.text += "\n\nLIVE DEMO\n" + "\n\n".join(
            f'{timing(step)} · {step["screen"]}\n'
            + "\n".join(f'▶ {beat["do"].replace("**", "")}\n{beat["say"]}' for beat in step["beats"])
            + (f'\nIf it fails: {step["fallback"].replace("**", "")}' if "fallback" in step else "")
            for step in DEMO)
    return slide


def opening(slide):
    text(slide, .68, 1.00, 12, 1.22, "Harmony", 72, WHITE, True)
    text(slide, .72, 2.30, 11.7, .59, "Your watch and your music, finally in sync.", 31, GREEN, True)
    card(slide, .72, 3.64, 3.60, 1.20, "Apple Watch", "Heart rate, steps, sleep")
    arrow(slide, 4.35, 4.02)
    card(slide, 4.83, 3.64, 3.60, 1.20, "iPhone", "Estimates, plays, learns")
    arrow(slide, 8.46, 4.02)
    card(slide, 8.94, 3.64, 3.60, 1.20, "Your Spotify library", "Songs you already know")
    text(slide, .72, 5.40, 11.8, .55, "Your health data stays yours.", 25, WHITE, True)


def node(slide, x, y, width, title, detail, ink=GREEN, height=1.05):
    rect(slide, x, y, width, height)
    text(slide, x + .14, y + .10, width - .24, .32, title, 16, ink, True)
    text(slide, x + .14, y + .47, width - .24, height - .54, detail, 13, WHITE if ink == GREEN else MUTED)


def architecture(slide):
    text(slide, .68, 1.28, 11.9, .38,
         "Built offline in Python → the Core ML model and the MuSe table ship inside the app", 16, BLUE, True)
    rect(slide, 2.85, 1.92, 7.67, 4.53, BG, GREEN)
    text(slide, 3.10, 2.02, 6.0, .28, "IPHONE · SWIFT", 14, GREEN, True)
    for x, title, detail in ((3.10, "Energy estimate", "Core ML · 17 inputs"),
                             (5.70, "Queue engine", "Plan · bandit · songs"),
                             (8.25, "Player", "Curve · reason by\nApple Intelligence")):
        node(slide, x, 2.45, 2.05, title, detail)
    for x, title, detail in ((3.10, "Check-ins", "Personal offsets:\nenergy, stress"),
                             (5.70, "Song scores", "MuSe table\n+ neighbours")):
        node(slide, x, 4.15, 2.05, title, detail)
    arrow(slide, 5.22, 2.79)
    arrow(slide, 7.79, 2.79)
    arrow(slide, 3.91, 3.63, "↑")
    arrow(slide, 6.51, 3.63, "↑")
    text(slide, 3.10, 5.66, 7.2, .45, "Health data and answers never leave the phone.", 17, GREEN, True)

    node(slide, .62, 2.45, 1.80, "Apple Watch", "Heart rate,\nsteps, sleep", BLUE)
    arrow(slide, 2.43, 2.79, "→", BLUE)
    node(slide, 10.95, 2.45, 1.78, "Spotify", "Library and\nplayback", BLUE)
    arrow(slide, 10.41, 2.79, "↔", BLUE)
    node(slide, 10.95, 4.15, 1.78, "Worker → LLM", "Scores songs\nMuSe lacks", BLUE)
    line(slide, 7.75, 4.675, 10.45, 4.675, BLUE, 1.4)
    arrow(slide, 10.41, 4.49, "↔", BLUE)
    text(slide, 8.00, 4.27, 2.35, .30, "Titles and artists only", 13, MUTED)


def pipeline(slide):
    card(slide, .68, 1.53, 5.82, 1.34, "Trained on EmoPhone",
         "282 students · Fitbit · ~7 answers a day · 4 weeks", BLUE)
    arrow(slide, 6.58, 2.00)
    card(slide, 7.08, 1.53, 5.55, 1.34, "Runs on the iPhone",
         "Trained in Python → Core ML · ~0.15 s per estimate", BLUE)
    for x, title, subtitle in (
        (.68, "Read", "Heart rate, steps, sleep"),
        (3.74, "Compare", "With your own last 14 days"),
        (6.80, "Build", "17 inputs, incl. time of day"),
        (9.86, "Estimate", "Chance of more energy than usual"),
    ):
        card(slide, x, 3.37, 2.74, 1.63, title, subtitle)
    for x in (3.39, 6.45, 9.51):
        arrow(slide, x, 3.93)
    text(slide, .70, 5.55, 11.7, .56,
         "No heart rate in the last 30 minutes? Clock-only model.", 22, AMBER, True)


# Values from the project blog, Tables IV and VI. The plots are PowerPoint
# shapes, so the presenter can edit the curves, labels, and layout.
BENCHMARK = (
    ("Time of day", .534, .014, .534),
    ("+ Heart rate", .554, .012, .570),
    ("+ Steps and sleep\n13 inputs", .563, .008, .576),
    ("+ Raw HR and steps\n17 inputs", .572, .018, .597),
)
REPLAY = (
    ("Shared model", MUTED, (0.511, 0.534, 0.516, 0.507), 2.0),
    ("1 answer/day", AMBER, (None, 0.637, 0.760, 0.769), 1.9),
    ("4 answers/day", BLUE, (0.694, 0.784, 0.831, 0.833), 1.9),
    ("2 answers/day", GREEN, (0.511, 0.736, 0.820, 0.810), 3.6),
)


def marker(slide, x, y, ink, shape_kind=MSO_SHAPE.OVAL, size=.13):
    shape = slide.shapes.add_shape(shape_kind, Inches(x - size / 2), Inches(y - size / 2),
                                   Inches(size), Inches(size))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color(ink)
    shape.line.fill.background()


def plot_legend(slide, x, y, label, ink, shape_kind=MSO_SHAPE.OVAL, weight=2):
    line(slide, x, y + .16, x + .31, y + .16, ink, weight)
    marker(slide, x + .155, y + .16, ink, shape_kind)
    text(slide, x + .40, y, 3.18, .32, label, 15, ink, ink == GREEN)


def benchmark(slide):
    text(slide, .70, 1.25, 11.7, .35, "EmoPhone · AUROC on unseen participants", 20, WHITE, True)
    plot_legend(slide, .72, 1.77, "Validation mean ± SD", MUTED)
    plot_legend(slide, 4.15, 1.77, "Held-out wave 3", GREEN, MSO_SHAPE.DIAMOND)

    x_min, x_max = 3.21, 9.42

    def x_at(value):
        return x_min + (value - .50) / .12 * (x_max - x_min)

    rect(slide, .70, 4.80, 8.92, .79, PANEL)
    for tick in (.50, .53, .56, .59, .62):
        x = x_at(tick)
        line(slide, x, 2.21, x, 5.63, MUTED if tick == .50 else PANEL2)
        text(slide, x - .28, 5.70, .56, .29, f"{tick:.2f}", 14, MUTED, align=PP_ALIGN.CENTER)
    line(slide, x_min, 5.63, x_max, 5.63, MUTED)
    text(slide, 2.44, 6.12, 1.53, .29, "Chance", 14, MUTED, align=PP_ALIGN.CENTER)
    text(slide, 5.34, 6.12, 2.25, .29, "AUROC", 15, WHITE, True, PP_ALIGN.CENTER)

    for index, (label, mean, sd, held) in enumerate(BENCHMARK):
        y = 2.45 + .825 * index
        text(slide, .83, y - .10, 2.34, .58, label, 17, WHITE, index == 3)
        center, low, high = x_at(mean), x_at(mean - sd), x_at(mean + sd)
        line(slide, low, y, high, y, MUTED, 1.6)
        for cap in (low, high):
            line(slide, cap, y - .07, cap, y + .07, MUTED, 1.6)
        marker(slide, center, y, MUTED)
        text(slide, high + .11, y - .13, .62, .26, f"{mean:.3f}", 14, MUTED)
        marker(slide, x_at(held), y + .34, GREEN, MSO_SHAPE.DIAMOND, .18)
        text(slide, x_at(held) + .13, y + .20, .68, .28, f"{held:.3f}", 16, GREEN, True)

    card(slide, 9.94, 2.26, 2.70, 1.64, "Phase 7 test", "Neural net on minute-by-minute heart rate: passed 1 of 5 folds", BLUE)
    card(slide, 9.94, 4.06, 2.70, 1.40, "Transfer test", "UC Irvine: 0.496, chance level", AMBER)


def learning_loop(slide):
    card(slide, .74, 1.61, 3.28, 1.29, "Observe", "Watch + the moment you pick")
    arrow(slide, 4.22, 2.10)
    card(slide, 4.85, 1.61, 3.62, 1.29, "Recommend", "Starting energy → queue")
    arrow(slide, 8.67, 2.10)
    card(slide, 9.28, 1.61, 3.31, 1.29, "Respond", "Check-in, skip, like, fit")
    arrow(slide, 10.80, 3.05, "↓")
    card(slide, 6.87, 3.62, 5.72, 1.16, "Check-ins → personal offsets", "Energy, and stress since Phase 7")
    card(slide, 6.87, 5.01, 5.72, 1.16, "Playback → queue pace", "Bandit that also sees the context (Phase 7)", BLUE)
    card(slide, .74, 4.17, 4.94, 1.51, "Use it next time", "Both shape the next queue")
    arrow(slide, 6.06, 4.62, "←")
    arrow(slide, 1.89, 3.31, "↑")


def replay(slide):
    text(slide, .70, 1.25, 11.7, .35, "Chronological EmoPhone replay · pooled AUROC", 20, WHITE, True)
    for x, series in zip((.73, 2.90, 6.96, 4.88), REPLAY, strict=True):
        label, ink, _, weight = series
        plot_legend(slide, x, 1.77, label, ink, weight=weight)

    days = ("1–3", "4–7", "8–14", "15+")
    positions = (1.83, 3.82, 5.80, 7.79)

    def y_at(value):
        return 5.54 - (value - .50) / .35 * 3.21

    for tick in (.50, .60, .70, .80):
        y = y_at(tick)
        line(slide, 1.45, y, 8.88, y, MUTED if tick == .50 else PANEL2)
        text(slide, .74, y - .15, .61, .30, f"{tick:.2f}", 15, MUTED, align=PP_ALIGN.RIGHT)
    for x, day in zip(positions, days, strict=True):
        text(slide, x - .40, 5.76, .80, .32, day, 17, WHITE, align=PP_ALIGN.CENTER)
    text(slide, 3.79, 6.19, 2.02, .34, "Days of use", 15, MUTED, align=PP_ALIGN.CENTER)
    text(slide, 8.05, 5.62, .80, .26, "Chance", 13, MUTED, align=PP_ALIGN.RIGHT)

    for label, ink, values, weight in REPLAY:
        points = [(x, y_at(value)) for x, value in zip(positions, values, strict=True) if value is not None]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            line(slide, x1, y1, x2, y2, ink, weight)
        for x, y in points:
            marker(slide, x, y, ink, size=.17 if label == "2 answers/day" else .12)

    text(slide, 4.00, y_at(.736) + .11, .73, .29, "0.736", 16, GREEN, True)
    text(slide, 5.49, y_at(.820) + .15, .78, .29, "0.820", 16, GREEN, True)
    card(slide, 9.12, 2.29, 3.50, 1.70, "0.797 overall", "Two answers a day, from the watch or the clock-only model")
    card(slide, 9.12, 4.22, 3.50, 1.67, "Within one person", "Smaller gain: 0.56 → 0.60", AMBER)


# Spearman correlation with MuSe on 2,000 MuSe songs given without their scores (project
# blog, Table VII and Fig. 9): language model alone, mean with MuSe neighbours (E3), and mean of
# the neighbours with the language model given same-artist anchors (A3), as in the app.
AGREEMENT = (
    ("Energy", (.258, .346, .368)),
    ("Positivity", (.316, .392, .423)),
)
AGREEMENT_SERIES = (("LLM alone", MUTED), ("+ MuSe neighbours", BLUE), ("+ artist anchors · in the app", GREEN))


def songs(slide):
    for index, (title, detail) in enumerate((
        ("1 · Look up MuSe", "90,000 songs scored from listener tags\n11.4% of our 2,045-song library"),
        ("2 · Estimate the rest", "Phone: closest MuSe songs\nWorker: LLM + same-artist songs"),
        ("3 · Build the queue", "Closest song to each step of the plan\nLikes ↑ skips ↓ · 2 skips in a row → re-plan"),
    )):
        card(slide, .70, 1.40 + index * 1.78, 5.60, 1.58, title, detail)

    text(slide, 6.85, 1.40, 5.8, .36, "Agreement with MuSe on 2,000 songs", 19, WHITE, True)
    text(slide, 6.85, 1.80, 5.8, .30, "Spearman ρ, higher is better", 14, MUTED)
    for index, (label, ink) in enumerate(AGREEMENT_SERIES):
        rect(slide, 6.88, 2.30 + index * .34, .20, .20, ink)
        text(slide, 7.20, 2.25 + index * .34, 5.3, .30, label, 14, ink, ink == GREEN)
    x0, full = 7.05, 4.60 / .5
    line(slide, x0, 3.42, x0, 6.48, MUTED)
    for group, (label, values) in enumerate(AGREEMENT):
        top = 3.42 + group * 1.60
        text(slide, x0 + .12, top, 2.5, .32, label, 16, WHITE, True)
        for index, (value, (_, ink)) in enumerate(zip(values, AGREEMENT_SERIES, strict=True)):
            y = top + .40 + index * .36
            rect(slide, x0, y, value * full, .26, ink)
            text(slide, x0 + value * full + .10, y - .02, .70, .30, f"{value:.2f}", 15, ink, ink == GREEN)


ADOPTED = (
    ("Stress offset", "0.775 vs 0.560"),
    ("Know when unsure", "0.828 vs 0.776"),
    ("Measured prior", "no loss"),
    ("Song neighbours", "ρ 0.35 vs 0.26"),
    ("Artist anchors", "ρ 0.31 vs 0.26"),
    ("Bandit with context", "lower regret, simulated"),
)
DROPPED = (
    ("Recent-state term", "weight 0 in every fold"),
    ("Minute-by-minute HR", "passed 1 of 5 folds"),
    ("7-level answers", "passed 3 of 5 folds"),
    ("Core ML training on phone", "lost 5 of 5 folds"),
)


def phase7(slide):
    text(slide, .70, 1.28, 11.9, .36,
         "Same EmoPhone replay · whole people kept apart · held-out wave opened only for a winner", 16, MUTED)
    for x, title, rows, ink in ((.70, "Adopted · in the app", ADOPTED, GREEN),
                                (6.83, "Not adopted", DROPPED, AMBER)):
        rect(slide, x, 1.90, 5.80, 4.70)
        rect(slide, x, 1.90, .045, 4.70, ink)
        text(slide, x + .25, 2.04, 5.3, .40, title, 21, ink, True)
        for index, (name, result) in enumerate(rows):
            y = 2.70 + index * .62
            line(slide, x + .25, y - .09, x + 5.55, y - .09, PANEL2)
            text(slide, x + .25, y, 3.10, .42, name, 17, WHITE)
            text(slide, x + 3.15, y, 2.40, .42, result, 17, ink, True, PP_ALIGN.RIGHT)


def pilot(slide):
    text(slide, .70, 1.40, 12.0, .44, "One participant · 23 Nov–2 Dec 2026 · 10 days", 23, WHITE, True)
    card(slide, .72, 2.02, 5.70, 1.41, "Day 4 · learning on",
         "Both loops active from the evening of 26 Nov")
    card(slide, 6.74, 2.02, 5.82, 1.41, "Day 9 · Phase 7 update",
         "Stored data kept · new screens run on the phone")
    card(slide, .72, 3.92, 5.70, 1.79, "Speed on an iPhone 16",
         "Queue on screen: 0.34 s (median of 12)\nFresh estimate: 0.13–0.15 s\nEarlier build, 2,459 songs", BLUE)
    card(slide, 6.74, 3.92, 5.82, 1.79, "Outcomes: a signal, not yet a proof",
         "Watch: 9 of 10 nights · questions: 33 of 41\nSkipped < 30 s: 16 of 80 · fit: 15 of 21\n"
         "Personal 0.76 vs shared 0.58 (28 answers)", AMBER)


def conclusion(slide):
    text(slide, .73, 1.16, 11.88, 1.02, "Harmony learns from you.", 49, GREEN, True)
    text(slide, .73, 2.27, 11.88, .99, "Your health data stays yours.", 45, WHITE, True)
    card(slide, .74, 4.20, 3.68, 1.41, "Read the moment", "Apple Watch signals")
    card(slide, 4.82, 4.20, 3.68, 1.41, "Play familiar music", "Your library, your goal")
    card(slide, 8.90, 4.20, 3.68, 1.41, "Learn on the iPhone", "Check-ins and feedback")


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


def build_powerpoint(output_path=HERE / "Harmony.pptx"):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.3333), Inches(7.5)
    deck.core_properties.title = "Harmony — Final project presentation"
    deck.core_properties.subject = "On-device learning and privacy-first music recommendations"
    renderers = (opening, architecture, pipeline, benchmark, learning_loop, replay, songs, phase7, pilot,
                 conclusion)
    sources = (
        "CSE 406 Software Engineering · Team G02 · Hanyang University",
        "Source  •  Submission C, §V-A, Fig. 3  /  simplified to the current app",
        "Sources  •  Submission C, §V and §VII  /  StateEstimator  /  FeatureBuilder",
        "Sources  •  Project blog, Fig. 5 and Table IV  /  Phase 7 track M4",
        "Sources  •  PersonalLayer  /  CheckInRecorder  /  QueueBandit  /  Phase 7 tracks M2 and R1",
        "Sources  •  Project blog, Fig. 7 and Table VI",
        "Sources  •  Project blog, MuSe coverage, Table VII and Fig. 9  /  Phase 7 tracks E3, A3, A1, A2",
        "Source  •  Project blog, Table VIII (Phase 7 tracks M2–M8, E3, A3, R1)",
        "Sources  •  Pilot protocol §10.6–10.8  /  Submission C §VII-E and VII-F  /  project blog, Fig. 10 and Table IX",
        "CSE 406 Software Engineering · Team G02 · Hanyang University",
    )
    for item, renderer, source in zip(SLIDES, renderers, sources, strict=True):
        renderer(base(deck, item, source))
    backup(deck)
    deck.save(output_path)


def build_script():
    schedule = [SLIDES[0], *DEMO, *SLIDES[1:]]
    assert seconds(schedule[0]["start"]) == 0 and seconds(schedule[-1]["end"]) == 900
    assert all(current["end"] == following["start"] for current, following in zip(schedule, schedule[1:]))
    assert seconds(DEMO[-1]["end"]) - seconds(DEMO[0]["start"]) <= 300
    words = sum(len(" ".join(spoken(item)).split()) for item in schedule)
    demo = seconds(DEMO[-1]["end"]) - seconds(DEMO[0]["start"])
    document = [
        "# Harmony oral presentation",
        f"*15:00 total · {demo // 60}:{demo % 60:02} live demo · {words:,} spoken words by whitespace count.*",
        "One presenter throughout, phone mirrored for the demo. Speak the plain paragraphs. "
        "In the demo, each ▶ line is what you do on the iPhone, and the paragraph under it is what "
        "you say while doing it. Slide titles, times and italic cues are for rehearsal.",
    ]
    for item in schedule:
        if "n" in item:
            document.extend([
                f'## Slide {item["n"]} · {item["title"]} · {timing(item)}',
                f'*On screen — {item["visual"]}*',
                f'*Presenter cue — {item["cue"]}*',
                *item["speech"],
            ])
        else:
            document.extend([
                f'## Live demo · {item["title"]} · {timing(item)}',
                f'*On screen — {item["screen"]}*',
            ])
            for beat in item["beats"]:
                document.extend([f'> ▶ {beat["do"]}', beat["say"]])
            if "fallback" in item:
                document.append(f'*If it fails — {item["fallback"]}*')
        if item.get("n", 0) in range(2, len(SLIDES)):
            document.append(f'*Advance to slide {item["n"] + 1} at {item["end"]}.*')
    document.extend([
        "## Untimed backup",
        f"Slide {len(SLIDES) + 1} is hidden during the normal show. It contains archived app captures. "
        "Use it only if the prepared recording and the live or bundled demo are unavailable. "
        "Return to slide 2 at 5:20. See the [demo guide](demo-guide.md) for the exact fallback lines.",
    ])
    (HERE / "oral-script.md").write_text("\n\n".join(document) + "\n", encoding="utf-8")


def build_demo():
    setup = (HERE / "demo-preflight.txt").read_text(encoding="utf-8").strip()
    order = []
    for step in DEMO:
        order.extend([
            f'### {timing(step)} · {step["title"]}',
            f'*Écran — {step["screen"]} · Message clé — {step["key"]}*',
            "| Action à effectuer | Texte à prononcer |\n|---|---|\n" + "\n".join(
                f'| ▶ {beat["do"]} | {beat["say"]} |' for beat in step["beats"]),
        ])
        if "fallback" in step:
            order.append(f'*If it fails — {step["fallback"]}*')
    guide = "# Harmony live demo guide\n\n" + setup + "\n\n## Running order\n\n" + "\n\n".join(order)
    (HERE / "demo-guide.md").write_text(guide + "\n", encoding="utf-8")


if __name__ == "__main__":
    build_script()
    build_demo()
    build_powerpoint()
