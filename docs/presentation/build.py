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
# The live demo comes right after this slide: the hook first, then the app, then how it works.
DEMO_AFTER = 1

BG = "112229"
PANEL = "1B343C"
PANEL2 = "25434B"
WHITE = "F5FAF8"
MUTED = "C2D4D5"
GREEN = "83E6B7"
BLUE = "90BBF1"
AMBER = "F4CB88"

# The four moments, in the app's colours (Theme.swift, HomeView.swift).
MOMENTS = (("Wake-up", "E8A21A"), ("Stress", "E8115B"), ("Low energy", "E13300"), ("Wind-down", "477D95"))

# The thread of the talk, top right of each technical slide: slide number → current section.
SECTIONS = ("ARCHITECTURE", "① STATE", "② LEARNING", "③ SONGS", "REAL LIFE")
SECTION_OF = {2: 0, 3: 1, 4: 2, 5: 2, 6: 2, 7: 3, 8: 4}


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
    text(slide, .68, .70, 12, 1.22, "Harmony", 72, WHITE, True)
    text(slide, .72, 1.98, 11.9, .62, "My heart is racing. My watch knows it. My music has no idea.", 31, GREEN, True)
    for index, (name, fill) in enumerate(MOMENTS):
        x = .72 + index * 3.00
        rect(slide, x, 3.00, 2.80, .82, fill)
        text(slide, x, 3.00, 2.80, .82, name, 22, WHITE, True, PP_ALIGN.CENTER)
    text(slide, .72, 4.02, 11.9, .42, "The right music helps. Nobody wants to search for it in that moment.", 19, MUTED)
    card(slide, .72, 4.85, 3.60, 1.20, "Apple Watch", "Heart rate, steps, sleep", BLUE)
    arrow(slide, 4.35, 5.23)
    card(slide, 4.83, 4.85, 3.60, 1.20, "iPhone", "Reads you, plays, learns")
    arrow(slide, 8.46, 5.23)
    card(slide, 8.94, 4.85, 3.60, 1.20, "Your Spotify library", "Songs you already love", BLUE)


def node(slide, x, y, width, title, detail, ink=GREEN, height=1.05):
    rect(slide, x, y, width, height)
    text(slide, x + .14, y + .10, width - .24, .32, title, 16, ink, True)
    text(slide, x + .14, y + .47, width - .24, height - .54, detail, 13, WHITE if ink == GREEN else MUTED)


def architecture(slide):
    """The logic of the app: what runs on the iPhone, what stays outside, how feedback comes back."""
    rect(slide, 2.55, 1.30, 7.90, 4.85, BG, GREEN)
    text(slide, 2.78, 1.40, 2.4, .28, "ON YOUR IPHONE", 13, GREEN, True)
    left, middle, right, width = 2.75, 5.375, 8.00, 2.25
    node(slide, middle, 1.80, width, "③ Song scores", "Energy + positivity\nfor every song")
    arrow(slide, middle + width / 2 - .21, 2.93, "↓")
    node(slide, left, 3.40, width, "① Your energy", "Estimated vs\nyour own usual")
    arrow(slide, 4.98, 3.735)
    node(slide, middle, 3.40, width, "Queue engine", "Start → goal,\na song per step")
    arrow(slide, 7.60, 3.735)
    node(slide, right, 3.40, width, "Player", "Plays it,\nsays why")
    node(slide, left, 4.95, 4.875, "② Personal learning", "Tunes the estimate and the queue to you")
    arrow(slide, left + width / 2 - .21, 4.50, "↑")
    arrow(slide, middle + width / 2 - .21, 4.50, "↑")
    node(slide, right, 4.95, width, "Your feedback", "Check-ins, skips,\nlikes, did it fit?", AMBER)
    arrow(slide, right + width / 2 - .21, 4.50, "↓", AMBER)
    arrow(slide, 7.60, 5.27, "←", AMBER)

    node(slide, .55, 3.40, 1.62, "Apple Watch", "Heart rate,\nsteps, sleep", BLUE)
    arrow(slide, 2.24, 3.735, "→", BLUE)
    node(slide, 10.85, 3.40, 1.83, "Spotify", "Your library\n+ playback", BLUE)
    arrow(slide, 10.34, 3.735, "↔", BLUE)
    node(slide, 10.85, 1.80, 1.83, "Cloud scorer", "A language\nmodel", BLUE)
    line(slide, middle + width, 2.325, 10.85, 2.325, BLUE, 1.4)
    text(slide, 7.85, 1.94, 2.5, .30, "titles + artists only", 13, MUTED)

    text(slide, .65, 6.30, 8.6, .42, "Privacy-first: health data and answers never leave the phone.", 17, GREEN, True)
    text(slide, 9.30, 6.30, 3.38, .42, "0.34 s from tap to queue", 17, WHITE, True, PP_ALIGN.RIGHT)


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
        ("Your baseline", "Vs your last 14 days", GREEN),
        ("17 features", "HR, steps, sleep, time", GREEN),
        ("Explainable AI", "Core ML, on the phone", GREEN),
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
    text(slide, 2.44, 6.12, 1.53, .29, "Coin flip", 14, MUTED, align=PP_ALIGN.CENTER)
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
    card(slide, 9.94, 4.50, 2.70, 1.25, "Also tested", "Boosted trees, MLPs,\nensembles: no gain", AMBER)


def result(slide, x, y, width, number, label):
    rect(slide, x, y, width, 1.25)
    rect(slide, x, y, .045, 1.25, GREEN)
    text(slide, x + .22, y + .10, width - .40, .58, number, 28, GREEN, True)
    text(slide, x + .22, y + .70, width - .40, .40, label, 15, MUTED)


def personal_layer(slide):
    card(slide, .65, 1.30, 3.55, 1.20, "Shared model", "Trained on 282 people,\nnever modified", BLUE)
    text(slide, 4.22, 1.55, .62, .70, "+", 36, WHITE, True, PP_ALIGN.CENTER)
    card(slide, 4.86, 1.30, 3.55, 1.20, "Your offset b", "Learned from your\ncheck-ins")
    text(slide, 8.43, 1.55, .62, .70, "=", 36, WHITE, True, PP_ALIGN.CENTER)
    card(slide, 9.07, 1.30, 3.58, 1.20, "Your estimate", "Energy and stress,\ntuned to you")
    text(slide, .65, 2.68, 12.0, .34,
         "Your estimate = sigmoid(shared score + b)  ·  b = maximum a posteriori under a Gaussian prior, "
         "recent answers weigh more", 14, MUTED)

    for index, (title, detail) in enumerate((
        ("Bayesian prior", "Day 1 = the shared model;\neach answer moves b a little"),
        ("Online, on the phone", "Recent answers weigh more;\nno server, no retraining"),
        ("Knows its uncertainty", "Speaks only when\nit is confident"),
    )):
        card(slide, .65 + index * 4.08, 3.25, 3.85, 1.30, title, detail)

    result(slide, .65, 4.90, 5.90, "0.776 → 0.828", "AUROC: all estimates → its 60% most confident")
    result(slide, 6.75, 4.90, 5.90, "0.560 → 0.775", "AUROC on stress: shared model → your own answers")


def replay(slide):
    text(slide, .70, 1.25, 11.7, .35, "EmoPhone replayed in time order · AUROC", 20, WHITE, True)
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
    text(slide, 7.85, 5.62, 1.00, .26, "Coin flip", 13, MUTED, align=PP_ALIGN.RIGHT)

    for label, ink, values, weight in REPLAY:
        points = [(x, y_at(value)) for x, value in zip(positions, values, strict=True) if value is not None]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            line(slide, x1, y1, x2, y2, ink, weight)
        for x, y in points:
            marker(slide, x, y, ink, size=.17 if label == "2 answers/day" else .12)

    text(slide, 4.00, y_at(.736) + .11, .73, .29, "0.736", 16, GREEN, True)
    text(slide, 5.49, y_at(.820) + .15, .78, .29, "0.820", 16, GREEN, True)
    card(slide, 9.12, 2.29, 3.50, 1.70, "0.797 overall", "Two answers a day,\nover the whole period")
    card(slide, 9.12, 4.22, 3.50, 1.67, "Strict test", "Each answer predicted\nfrom earlier ones only", BLUE)


# The energy each song of a 5-song Stress queue aims at, from 0.85 down to 0.15, for each of the
# three ways (QueueTargets.swift: S1, S2, S3), with the mean reward in the pilot (report Table X).
WAYS = (
    ("Gradual", (.85, .85, .617, .383, .15), "0.60"),
    ("Half-way at once", (.85, .50, .383, .267, .15), "0.77"),
    ("Stay longer", (.85, .85, .85, .50, .15), "0.89"),
)


def bandit(slide):
    for index, (name, plan, reward) in enumerate(WAYS):
        x, top = .65 + index * 4.08, 1.30
        best = index == len(WAYS) - 1
        rect(slide, x, top, 3.85, 2.95)
        text(slide, x + .25, top + .14, 3.4, .38, name, 20, GREEN if best else WHITE, True)
        line(slide, x + .45, top + 2.05, x + 3.45, top + 2.05, PANEL2)
        points = [(x + .45 + song * .75, top + 2.05 - value * 1.25) for song, value in enumerate(plan)]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            line(slide, x1, y1, x2, y2, GREEN if best else BLUE, 2.4)
        for px, py in points:
            marker(slide, px, py, GREEN if best else BLUE, size=.16)
        text(slide, x + .25, top + 2.25, 1.20, .52, reward, 26, GREEN if best else MUTED, True)
        text(slide, x + 1.35, top + 2.25, 2.30, .52, "mean reward\nin the pilot", 13, MUTED)
    text(slide, .65, 4.35, 12.0, .30, "Energy plan of a 5-song Stress queue, song by song", 14, MUTED)

    rect(slide, .65, 4.85, 12.0, 1.40)
    rect(slide, .65, 4.85, .045, 1.40, GREEN)
    text(slide, .90, 4.97, 11.5, .40, "Contextual bandit · Thompson sampling", 21, GREEN, True)
    for index, (title, detail) in enumerate((("Context", "where you start, how you feel"),
                                             ("Reward", "did it fit? skips, likes"),
                                             ("Exploration", "each way keeps at least 15%"))):
        x = .90 + index * 3.95
        text(slide, x, 5.52, 3.8, .30, title, 16, WHITE, True)
        text(slide, x, 5.84, 3.8, .30, detail, 15, MUTED)


def songs(slide):
    columns, width = (.65, 3.76, 6.87, 9.98), 2.66
    node(slide, columns[0], 1.30, width, "Your Spotify library", "Your liked songs,\nimported", BLUE, 1.10)
    node(slide, columns[1], 1.30, width, "MuSe lookup", "90,000 songs scored\nfrom listener tags", GREEN, 1.10)
    node(slide, columns[2], 1.30, width, "1 song in 9 found", "Its score is used\nas it is", GREEN, 1.10)
    rect(slide, columns[3], 1.30, width, 3.05)
    text(slide, columns[3] + .14, 2.20, width - .24, .40, "Every song scored", 18, GREEN, True)
    text(slide, columns[3] + .14, 2.68, width - .24, .80, "Energy and positivity\nfor the whole library,\nready for the queue",
         14, WHITE)
    for x in (3.325, 6.435, 9.545):
        arrow(slide, x, 1.67)
    arrow(slide, columns[1] + width / 2 - .21, 2.47, "↓")
    text(slide, columns[1] + width / 2 + .25, 2.50, 2.3, .30, "the other 8 in 9", 14, MUTED)

    text(slide, columns[0], 2.95, width - .10, 1.40, "Two AI estimates,\naveraged", 19, WHITE, True)
    node(slide, columns[1], 2.95, width, "Semantic neighbours",
         "On the phone: sentence\nembeddings → closest\nMuSe songs", GREEN, 1.40)
    text(slide, 6.435, 3.40, .42, .50, "+", 28, WHITE, True, PP_ALIGN.CENTER)
    node(slide, columns[2], 2.95, width, "Language model",
         "In the cloud: title +\nartist, 3 same-artist\nsongs as examples", BLUE, 1.40)
    arrow(slide, 9.545, 3.47)

    arrow(slide, columns[3] + width / 2 - .21, 4.40, "↓")
    node(slide, .65, 4.85, 11.99, "Queue engine",
         "The closest song to each step of the plan  ·  likes pull a song forward, skips push it back  ·  "
         "2 skips in a row → re-plan", GREEN, 1.15)
    text(slide, .65, 6.30, 12.0, .42, "Only song titles and artists ever leave the phone.", 17, GREEN, True)


def pilot(slide):
    text(slide, .65, 1.28, 7.3, .36, "Cyprien · 10 days · his own Apple Watch and Spotify", 18, WHITE, True)
    text(slide, .65, 1.72, 7.3, .32, "Each of his check-ins predicted before he gave it · AUROC", 15, MUTED)
    x0, scale = 3.50, 4.00
    for index, (label, value, ink) in enumerate((("Shared model", .58, MUTED),
                                                 ("With the personal layer", .76, GREEN))):
        y = 2.40 + index * .85
        text(slide, .65, y, 2.75, .57, label, 16, ink, index == 1)
        rect(slide, x0, y + .06, value * scale, .45, ink)
        text(slide, x0 + value * scale + .12, y + .04, .90, .50, f"{value:.2f}", 22, ink, True)
    axis = 4.02
    line(slide, x0, axis, x0 + scale, axis, MUTED)
    for tick, label in ((0, "0"), (.5, "0.5 · coin flip"), (1, "1")):
        x = x0 + tick * scale
        line(slide, x, axis, x, axis + .06, MUTED)
        text(slide, x - .80, axis + .10, 1.60, .26, label, 13, MUTED, align=PP_ALIGN.CENTER)
    line(slide, x0 + .5 * scale, 2.30, x0 + .5 * scale, axis, MUTED, 1, dashed=True)

    text(slide, .65, 4.65, 7.3, .80, "+0.18 AUROC", 44, GREEN, True)
    text(slide, .65, 5.48, 7.3, .40, "learned in ten days of real life, on the phone", 18, WHITE)

    for index, (number, label) in enumerate((("21", "queues, on all\n10 days"),
                                             ("33 of 41", "check-ins\nanswered"),
                                             ("71%", "of queues\n“fit the moment”"),
                                             ("4 in 5", "songs kept past\nthe first 30 s"))):
        y = 1.30 + index * 1.17
        rect(slide, 8.30, y, 4.35, .98)
        text(slide, 8.48, y, 1.95, .98, number, 28, GREEN, True)
        text(slide, 10.45, y, 2.15, .98, label, 15, MUTED)


def stat(slide, x, y, number, unit, label, width=2.90):
    rect(slide, x, y, width, 1.75)
    rect(slide, x, y, .045, 1.75, GREEN)
    shape = slide.shapes.add_textbox(Inches(x + .22), Inches(y + .14), Inches(width - .36), Inches(.62))
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    for value, size in ((number, 32), (unit, 18)):
        run = frame.paragraphs[0].add_run()
        run.text = value
        run.font.name = "Aptos"
        run.font.size = Pt(size)
        run.font.bold = True
        run.font.color.rgb = color(GREEN)
    text(slide, x + .22, y + .86, width - .40, .72, label, 15, MUTED)


def conclusion(slide):
    for index, (number, unit, label) in enumerate((
        ("+0.18", " AUROC", "learned in ten days\nof real life"),
        ("0.82", " AUROC", "after one week,\nEmoPhone replay"),
        ("71", "%", "of queues fit\nthe moment"),
        ("0.34", " s", "from the tap to\nthe queue, on the iPhone"),
    )):
        stat(slide, .70 + index * 3.00, .80, number, unit, label)
    text(slide, .73, 3.05, 11.9, 1.15, "Harmony.", 66, WHITE, True)
    text(slide, .73, 4.30, 11.9, .75, "Your own music, at the right moment.", 38, GREEN, True)
    text(slide, .73, 5.20, 11.9, .60, "And everything it learns about you stays on your phone.", 26, WHITE)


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
    renderers = (opening, architecture, state_model, personal_layer, replay, bandit, songs, pilot, conclusion)
    sources = (
        "CSE 406 Software Engineering · ITE351 · Team G02 · Hanyang University",
        "Sources  •  Report §V-A, architecture  /  Submission C §V-A  /  latency on an iPhone 16, ml/make_figures.py",
        "Sources  •  Report §VII-B  /  project blog, Fig. 5 and Table IV  /  StateEstimator  /  FeatureBuilder",
        "Sources  •  Report §VII-E (M2, M7)  /  project blog §III-F  /  PersonalLayer  /  QueueStart",
        "Sources  •  Report §VII-C  /  project blog, Fig. 7 and Table VI",
        "Sources  •  Report §VII-H and Table X  /  project blog §III-F  /  QueueBandit  /  QueueTargets",
        "Sources  •  Report §VI and §VII-D  /  project blog, MuSe coverage  /  SongScorer  /  MuseNeighbours",
        "Sources  •  Report §VII-H and Table X  /  pilot protocol  /  ml/pilot_analysis.py",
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
