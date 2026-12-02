"""Build the Harmony deck, speaker script, and demo table from presentation.json."""

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


HERE = Path(__file__).resolve().parent
CONTENT = json.loads((HERE / "presentation.json").read_text(encoding="utf-8"))
SLIDES = CONTENT["slides"]
DEMO = CONTENT["demo"]
# The live demo comes right after this slide: the problem and the pipeline first.
DEMO_AFTER = 2

BG = "112229"
PANEL = "1B343C"
PANEL2 = "25434B"
WHITE = "F5FAF8"
MUTED = "C2D4D5"
GREEN = "83E6B7"
BLUE = "90BBF1"
AMBER = "F4CB88"

# The thread of the talk, top right of each technical slide: slide number → current section.
SECTIONS = ("① STATE", "② LEARNING", "③ SONGS", "SOFTWARE", "RESULTS")
SECTION_OF = {3: 0, 4: 1, 5: 1, 6: 2, 7: 3, 8: 3, 9: 4, 10: 4}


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


def line(slide, x1, y1, x2, y2, ink=MUTED, width=1, dashed=False):
    shape = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                       Inches(x2), Inches(y2))
    shape.line.color.rgb = color(ink)
    shape.line.width = Pt(width)
    if dashed:
        shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH


def card(slide, x, y, width, height, title, subtitle, accent=GREEN):
    rect(slide, x, y, width, height)
    rect(slide, x, y, .045, height, accent)
    text(slide, x + .20, y + .12, width - .36, .42, title, 21, accent, True)
    text(slide, x + .20, y + .56, width - .38, height - .65, subtitle, 16, MUTED)


def arrow(slide, x, y, direction="→", ink=GREEN):
    text(slide, x, y, .42, .38, direction, 25, ink, True, PP_ALIGN.CENTER)


def tracker(slide, active):
    shape = slide.shapes.add_textbox(Inches(5.2), Inches(.14), Inches(7.48), Inches(.28))
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    paragraph = frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.RIGHT
    for index, name in enumerate(SECTIONS):
        for value, ink, bold in ((("   ·   ", MUTED, False),) if index else ()) + ((name, GREEN if index == active else MUTED, index == active),):
            run = paragraph.add_run()
            run.text = value
            run.font.name = "Aptos"
            run.font.size = Pt(11)
            run.font.bold = bold
            run.font.color.rgb = color(ink)


def base(deck, item, reference=""):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color(BG)
    if item["n"] not in (1, len(SLIDES)):
        text(slide, .65, .47, 12, .70, item["title"], 34, WHITE, True)
    if item["n"] in SECTION_OF:
        tracker(slide, SECTION_OF[item["n"]])
    line(slide, .65, 6.91, 12.68, 6.91, PANEL2)
    text(slide, .65, 7.01, 11.2, .24, reference, 11, MUTED)
    text(slide, 12.12, 7.01, .53, .24, str(item["n"]), 11, MUTED,
         align=PP_ALIGN.RIGHT)
    notes = slide.notes_slide.notes_text_frame
    notes.text = f'{timing(item)}\n{item["cue"]}\n\n' + "\n\n".join(item["speech"])
    if item["n"] == DEMO_AFTER:
        notes.text += "\n\nLIVE DEMO\n" + "\n\n".join(
            f'{timing(step)} · {step["screen"]}\n'
            + "\n".join(f'▶ {beat["do"].replace("**", "")}\n{beat["say"]}' for beat in step["beats"])
            + (f'\nIf it fails: {step["fallback"].replace("**", "")}' if "fallback" in step else "")
            for step in DEMO)
    return slide


def opening(slide):
    text(slide, .68, .82, 12, 1.22, "Harmony", 72, WHITE, True)
    text(slide, .72, 2.10, 11.7, .59, "Your watch and your music, finally in sync.", 31, GREEN, True)
    text(slide, .72, 2.80, 11.7, .72, "Waking up, stress, an energy dip, winding down: the right music helps, "
         "but nobody wants to search for it in that moment.", 19, MUTED)
    card(slide, .72, 3.90, 3.60, 1.20, "Apple Watch", "Heart rate, steps, sleep")
    arrow(slide, 4.35, 4.28)
    card(slide, 4.83, 3.90, 3.60, 1.20, "iPhone", "Estimates, plays, learns")
    arrow(slide, 8.46, 4.28)
    card(slide, 8.94, 3.90, 3.60, 1.20, "Your Spotify library", "Songs you already know")
    text(slide, .72, 5.60, 11.8, .55, "Your health data stays yours.", 25, WHITE, True)


def node(slide, x, y, width, title, detail, ink=GREEN, height=1.05):
    rect(slide, x, y, width, height)
    text(slide, x + .14, y + .10, width - .24, .32, title, 16, ink, True)
    text(slide, x + .14, y + .47, width - .24, height - .54, detail, 13, WHITE if ink == GREEN else MUTED)


def overview(slide):
    columns = ((.62, 2.30), (3.42, 2.75), (6.70, 2.75), (9.95, 2.73))
    rows = (1.40, 3.00, 4.60)
    for column, row, title, detail, ink in (
        (1, 0, "Worker → LLM", "Titles and artists only", BLUE),
        (2, 0, "③ Score your songs", "Energy + positivity per song", GREEN),
        (3, 0, "Spotify", "Your library + playback", BLUE),
        (0, 1, "Apple Watch", "Heart rate, steps, sleep", BLUE),
        (1, 1, "① Read your state", "Energy vs your own usual", GREEN),
        (2, 1, "Plan and pick", "Start → goal · a song per step", GREEN),
        (3, 1, "Play the queue", "2 to 5 songs you know", GREEN),
        (1, 2, "② Learn you", "Personal offsets + bandit", GREEN),
        (3, 2, "You respond", "Check-in · skip · like · fit", AMBER),
    ):
        x, width = columns[column]
        node(slide, x, rows[row], width, title, detail, ink)
    for x, row, glyph, ink in ((6.22, 0, "↔", BLUE), (9.49, 0, "←", BLUE), (2.96, 1, "→", BLUE),
                               (6.22, 1, "→", GREEN), (9.49, 1, "→", GREEN), (9.49, 2, "←", AMBER),
                               (6.22, 2, "←", AMBER)):
        arrow(slide, x, rows[row] + .335, glyph, ink)
    text(slide, 6.70, rows[2] + .30, 2.75, .45, "answers and feedback", 14, MUTED, align=PP_ALIGN.CENTER)
    for x, y, glyph, ink in ((7.865, 2.535, "↓", GREEN), (11.105, 2.535, "↕", BLUE), (4.585, 4.135, "↑", GREEN),
                             (11.105, 4.135, "↓", AMBER), (6.22, 4.135, "↗", GREEN)):
        arrow(slide, x, y, glyph, ink)
    for x, label, ink in ((7.55, "On your iPhone", GREEN), (9.45, "Outside", BLUE), (10.80, "You", AMBER)):
        rect(slide, x, 1.10, .16, .16, ink)
        text(slide, x + .25, 1.04, 1.6, .28, label, 13, ink)
    text(slide, .65, 5.88, 12.0, .40, "A model trained on other people can't know you.", 22, WHITE, True)
    text(slide, .65, 6.30, 12.0, .40, "So Harmony learns you, on your phone.", 22, GREEN, True)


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


def state_model(slide):
    """From EmoPhone to the phone (top row), then the benchmark on people never seen."""
    for index, (title, subtitle, ink) in enumerate((
        ("EmoPhone", "282 students, Fitbit", BLUE),
        ("Your usual", "vs your last 14 days", GREEN),
        ("17 inputs", "Incl. time of day", GREEN),
        ("On the phone", "Logistic regression", GREEN),
    )):
        x = .65 + index * 3.08
        card(slide, x, 1.28, 2.78, 1.00, title, subtitle, ink)
        if index:
            arrow(slide, x - .36, 1.58)

    text(slide, .70, 2.52, 4.5, .32, "AUROC on people the model never saw", 17, WHITE, True)
    plot_legend(slide, 5.30, 2.52, "Cross-validation, mean ± SD", MUTED)
    plot_legend(slide, 8.95, 2.52, "Held-out wave 3", GREEN, MSO_SHAPE.DIAMOND)

    x_min, x_max = 3.21, 9.42

    def x_at(value):
        return x_min + (value - .50) / .12 * (x_max - x_min)

    rect(slide, .70, 4.98, 8.92, .64, PANEL)
    for tick in (.50, .53, .56, .59, .62):
        x = x_at(tick)
        line(slide, x, 2.98, x, 5.70, MUTED if tick == .50 else PANEL2)
        text(slide, x - .28, 5.76, .56, .27, f"{tick:.2f}", 14, MUTED, align=PP_ALIGN.CENTER)
    line(slide, x_min, 5.70, x_max, 5.70, MUTED)
    text(slide, 2.44, 6.12, 1.53, .29, "Chance", 14, MUTED, align=PP_ALIGN.CENTER)
    text(slide, 5.34, 6.12, 2.25, .29, "AUROC", 15, WHITE, True, PP_ALIGN.CENTER)

    for index, (label, mean, sd, held) in enumerate(BENCHMARK):
        y = 3.20 + .66 * index
        text(slide, .83, y - .10, 2.34, .56, label, 16, WHITE, index == 3)
        center, low, high = x_at(mean), x_at(mean - sd), x_at(mean + sd)
        line(slide, low, y, high, y, MUTED, 1.6)
        for cap in (low, high):
            line(slide, cap, y - .07, cap, y + .07, MUTED, 1.6)
        marker(slide, center, y, MUTED)
        text(slide, high + .11, y - .13, .62, .26, f"{mean:.3f}", 14, MUTED)
        marker(slide, x_at(held), y + .30, GREEN, MSO_SHAPE.DIAMOND, .18)
        text(slide, x_at(held) + .13, y + .16, .68, .28, f"{held:.3f}", 16, GREEN, True)

    card(slide, 9.94, 3.05, 2.70, 1.25, "Best published", "About 0.58\non EmoPhone", BLUE)
    card(slide, 9.94, 4.50, 2.70, 1.25, "Transfer test", "UC Irvine: 0.496\nother people, devices", AMBER)


def learning_loop(slide):
    card(slide, .74, 1.61, 3.28, 1.29, "Observe", "Watch + the moment you pick")
    arrow(slide, 4.22, 2.10)
    card(slide, 4.85, 1.61, 3.62, 1.29, "Recommend", "Starting energy → queue")
    arrow(slide, 8.67, 2.10)
    card(slide, 9.28, 1.61, 3.31, 1.29, "Respond", "Check-in, skip, like, fit")
    arrow(slide, 10.80, 3.05, "↓")
    card(slide, 6.87, 3.62, 5.72, 1.16, "Check-ins → personal offset", "Bayesian · energy and stress")
    card(slide, 6.87, 5.01, 5.72, 1.16, "Playback → queue shape", "Thompson-sampling bandit · 3 ways", BLUE)
    card(slide, .74, 4.17, 4.94, 1.51, "Use it next time", "Both shape the next queue;\nthe shared model never changes")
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
        ("1 · Look up MuSe", "90,000 songs scored from listener tags\nOnly 11.4% of a 2,045-song library"),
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


# Seconds after the tap on an iPhone 16 with 2,459 songs (ml/make_figures.py, LATENCY):
# (label, low, typical, high).
LATENCY = (
    ("One state estimate", .13, .14, .15),
    ("Queue on screen, median of 12", .28, .34, .37),
    ("Queue with a fresh estimate", .54, .54, .54),
)


def quality(slide):
    for x, title, detail, ink in (
        (.65, "648 automated tests", "369 Swift, 202 Python,\n77 Worker · e.g. “Wind-down\nnever ends more energetic”", GREEN),
        (4.72, "Swift = Python", "Python writes shared test\nfiles; Swift must match them\nto one millionth", BLUE),
        (8.79, "Robust without data", "No recent heart rate →\nclock-only model\nMissing night = unknown, not 0", AMBER),
    ):
        card(slide, x, 1.30, 3.87, 1.95, title, detail, ink)

    text(slide, .70, 3.55, 7.6, .36, "Seconds from the tap · iPhone 16 · 2,459 songs", 18, WHITE, True)
    x0, scale = 4.30, 3.40
    goal = x0 + 2.0 * scale
    text(slide, goal - 2.55, 3.55, 2.50, .36, "Requirement: 2 s", 16, AMBER, True, PP_ALIGN.RIGHT)
    for index, (label, low, typical, high) in enumerate(LATENCY):
        y = 4.15 + index * .62
        ink = GREEN if index == 1 else BLUE
        text(slide, .70, y, 3.45, .36, label, 16, WHITE, index == 1)
        rect(slide, x0, y + .04, typical * scale, .28, ink)
        if high > low:
            line(slide, x0 + low * scale, y + .18, x0 + high * scale, y + .18, WHITE, 1.2)
            for cap in (low, high):
                line(slide, x0 + cap * scale, y + .11, x0 + cap * scale, y + .25, WHITE, 1.2)
        text(slide, x0 + high * scale + .12, y, 1.0, .36, f"{typical:.2f} s", 16, ink, index == 1)
    line(slide, x0, 6.08, x0 + 2.2 * scale, 6.08, MUTED)
    for tick in (0, .5, 1, 1.5, 2):
        x = x0 + tick * scale
        line(slide, x, 6.08, x, 6.14, MUTED)
        text(slide, x - .30, 6.18, .60, .26, f"{tick:g} s", 13, MUTED, align=PP_ALIGN.CENTER)
    line(slide, goal, 3.98, goal, 6.08, AMBER, 2, dashed=True)


# Pilot, one participant, Nov 23 to Dec 2 (report §VII-H, Table X and the M1 figure):
# (period, labelled answers, shared, interval, personal, interval, simulated shared, simulated personal).
# The simulation is the EmoPhone replay at two answers a day (REPLAY); days 1–3 have no interval.
PILOT = (
    ("Days 1–3", 4, 1.00, None, .75, None, .511, .511),
    ("Days 4–7", 12, .72, (.44, 1.00), .81, (.40, 1.00), .534, .736),
    ("Whole pilot", 28, .58, (.41, .80), .76, (.61, .88), None, None),
)
PILOT_USE = (
    ("21", "queues, on all\n10 days"),
    ("15 of 21", "answered\n“yes, it fit”"),
    ("1 in 5", "songs skipped\nbefore 30 s"),
    ("217/220", "hours with\na heart rate"),
    ("33 of 41", "questions\nanswered"),
)


def pilot(slide):
    text(slide, .70, 1.28, 7.2, .38, "One participant · 23 Nov–2 Dec 2026 · learning on from day 4", 18, WHITE, True)
    plot_legend(slide, .72, 1.80, "Shared model", MUTED)
    plot_legend(slide, 2.85, 1.80, "Personal layer", GREEN)
    line(slide, 5.05, 1.96, 5.36, 1.96, MUTED, 1.6, dashed=True)
    text(slide, 5.45, 1.80, 2.3, .32, "Simulation", 15, MUTED)

    def y_at(value):
        return 5.62 - (value - .30) / .70 * 3.00

    for tick in (.40, .50, .60, .80, 1.00):
        y = y_at(tick)
        line(slide, 1.40, y, 7.55, y, MUTED if tick == .50 else PANEL2)
        if tick != .50:
            text(slide, .72, y - .14, .55, .28, f"{tick:.1f}", 14, MUTED, align=PP_ALIGN.RIGHT)
    text(slide, 6.75, y_at(.50) + .02, .80, .26, "Chance", 13, MUTED, align=PP_ALIGN.RIGHT)
    text(slide, .40, y_at(1.0) - .46, .87, .26, "AUROC", 13, MUTED, True, PP_ALIGN.RIGHT)

    for index, (period, answers, shared, shared_ci, personal, personal_ci, sim_shared, sim_personal) in enumerate(PILOT):
        center = 2.35 + index * 2.15
        text(slide, center - 1.0, 5.74, 2.0, .30, f"{period} · n = {answers}", 14, WHITE, index == 2,
             PP_ALIGN.CENTER)
        for x, value, interval, simulated, ink in ((center - .30, shared, shared_ci, sim_shared, MUTED),
                                                   (center + .30, personal, personal_ci, sim_personal, GREEN)):
            if simulated is not None:
                line(slide, x - .24, y_at(simulated), x + .24, y_at(simulated), ink, 1.6, dashed=True)
            if interval:
                low, high = (y_at(bound) for bound in interval)
                line(slide, x, low, x, high, ink, 1.8)
                for cap in (low, high):
                    line(slide, x - .07, cap, x + .07, cap, ink, 1.8)
            marker(slide, x, y_at(value), ink, size=.18 if index == 2 else .14)
            text(slide, x + .11, y_at(value) - .15, .62, .28, f"{value:.2f}", 16 if index == 2 else 13, ink,
                 index == 2)

    for index, (number, label) in enumerate(PILOT_USE):
        y = 1.30 + index * .86
        rect(slide, 8.10, y, 4.55, .74)
        text(slide, 8.28, y, 2.00, .74, number, 24, GREEN, True)
        text(slide, 10.35, y, 2.25, .74, label, 14, MUTED)

    text(slide, .70, 6.25, 12.0, .45,
         "1 person · 28 answers · personal − shared = +0.18 [−0.03, 0.38]: a signal, not yet a proof.",
         17, AMBER, True)


def honest(slide):
    for index, (title, detail) in enumerate((
        ("Whole people kept apart", "Every test on people never seen;\nwave 3 opened only once"),
        ("Only the past predicts", "Each answer predicted from\nearlier answers only"),
        ("Rule written before the result", "Our last 10 ideas:\n6 kept, 4 dropped"),
    )):
        card(slide, .70, 1.30 + index * 1.36, 5.95, 1.22, title, detail)

    rect(slide, 6.95, 1.30, 5.70, 3.94)
    for top, heading, rows, ink in (
        (1.40, "Kept · in the app · AUROC", (("Stress offset", "0.775 vs 0.560"), ("Quiet when unsure", "0.828 vs 0.776")), GREEN),
        (3.27, "Dropped", (("Minute-level neural net", "1 of 5 folds"), ("Retraining on the phone", "lost 5 of 5")), AMBER),
    ):
        text(slide, 7.20, top, 5.2, .40, heading, 20, ink, True)
        for index, (name, result) in enumerate(rows):
            y = top + .55 + index * .58
            line(slide, 7.20, y - .08, 12.40, y - .08, PANEL2)
            text(slide, 7.20, y, 3.20, .42, name, 17, WHITE)
            text(slide, 10.30, y, 2.10, .42, result, 17, ink, True, PP_ALIGN.RIGHT)

    text(slide, .70, 5.62, 12.0, .45,
         "Limits: a modest shared model · rough song scores · a one-person pilot", 19, AMBER, True)


def conclusion(slide):
    text(slide, .73, 1.00, 11.88, 1.02, "Harmony learns from you.", 49, GREEN, True)
    text(slide, .73, 2.05, 11.88, .99, "Your health data stays yours.", 45, WHITE, True)
    for index, (number, label) in enumerate((
        ("0.597", "reads your body,\non people never seen"),
        ("0.82", "learns you within a\nweek, in simulation"),
        ("0.76", "vs 0.58 shared,\nin ten real days"),
        ("0.34 s", "from the tap to\nthe queue on screen"),
    )):
        x = .74 + index * 2.98
        rect(slide, x, 3.75, 2.80, 1.80)
        rect(slide, x, 3.75, .045, 1.80, GREEN)
        text(slide, x + .22, 3.90, 2.45, .62, number, 32, GREEN, True)
        text(slide, x + .22, 4.62, 2.45, .75, label, 15, MUTED)


def backup(deck):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide._element.set("show", "0")
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color(BG)
    text(slide, .65, .37, 12, .63, "Demo fallback", 34, WHITE, True)
    text(slide, .65, 1.05, 12, .34, "Archived project captures · earlier build and example history", 17, AMBER)
    for index, (name, label) in enumerate((("home", "Choose the moment"), ("library", "Your library"),
                                           ("player", "See the reason"), ("queue", "Check the songs"),
                                           ("learned", "See what it learned"))):
        x = .65 + index * 2.43
        path = HERE.parent / "blog" / f"{name}.png"
        with Image.open(path) as picture:
            width, height = picture.size
        scale = min(2.25 / width, 4.44 / height)
        w, h = width * scale, height * scale
        slide.shapes.add_picture(str(path), Inches(x + (2.25 - w) / 2),
                                 Inches(1.54 + (4.44 - h) / 2), Inches(w), Inches(h))
        text(slide, x - .10, 6.12, 2.45, .44, label, 15, WHITE, True, PP_ALIGN.CENTER)
    slide.notes_slide.notes_text_frame.text = (
        "Untimed fallback. Say that these are earlier app captures and the learning history "
        "is an example. Use the slides to explain the current queue curve and input contributions. "
        f"Return to slide {DEMO_AFTER + 1} by {DEMO[-1]['end']}."
    )


def build_powerpoint(output_path=HERE / "Harmony.pptx"):
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.3333), Inches(7.5)
    deck.core_properties.title = "Harmony — Final project presentation"
    deck.core_properties.subject = "On-device learning and privacy-first music recommendations"
    renderers = (opening, overview, state_model, learning_loop, replay, songs, architecture, quality, pilot,
                 honest, conclusion)
    sources = (
        "CSE 406 Software Engineering · ITE351 · Team G02 · Hanyang University",
        "Source  •  Report §I-D, system overview  /  §V-A, architecture",
        "Sources  •  Report §VII-B  /  project blog, Fig. 5 and Table IV  /  StateEstimator  /  FeatureBuilder",
        "Sources  •  PersonalLayer  /  CheckInRecorder  /  QueueBandit  /  project blog §III-F",
        "Sources  •  Report §VII-C  /  project blog, Fig. 7 and Table VI",
        "Sources  •  Report §VII-D  /  project blog, MuSe coverage, Table VII and Fig. 9  /  SongScorer",
        "Source  •  Submission C, §V-A, Fig. 3  /  simplified to the current app",
        "Sources  •  Report §VII-A and §VII-G  /  ml/make_figures.py (latency)",
        "Sources  •  Report §VII-H and Table X  /  pilot protocol  /  ml/pilot_analysis.py",
        "Sources  •  Report §VII-E (tracks written before the results)  /  §VII-I, limitations",
        "CSE 406 Software Engineering · ITE351 · Team G02 · Hanyang University",
    )
    for item, renderer, source in zip(SLIDES, renderers, sources, strict=True):
        renderer(base(deck, item, source))
    backup(deck)
    deck.save(output_path)


def build_script():
    schedule = [*SLIDES[:DEMO_AFTER], *DEMO, *SLIDES[DEMO_AFTER:]]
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
            if item["n"] == DEMO_AFTER:
                document.append(f'*Switch the projection to the mirrored iPhone at {item["end"]}.*')
            elif item["n"] < len(SLIDES):
                document.append(f'*Advance to slide {item["n"] + 1} at {item["end"]}.*')
        else:
            document.extend([
                f'## Live demo · {item["title"]} · {timing(item)}',
                f'*On screen — {item["screen"]}*',
            ])
            for beat in item["beats"]:
                document.extend([f'> ▶ {beat["do"]}', beat["say"]])
            if "fallback" in item:
                document.append(f'*If it fails — {item["fallback"]}*')
    document.extend([
        "## Untimed backup",
        f"Slide {len(SLIDES) + 1} is hidden during the normal show. It contains archived app captures. "
        "Use it only if the prepared recording and the live or bundled demo are unavailable. "
        f"Return to slide {DEMO_AFTER + 1} at {DEMO[-1]['end']}. "
        "See the [demo guide](demo-guide.md) for the exact fallback lines.",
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
