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


def base(deck, item):
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color(BG)
    if item["n"] not in (1, len(SLIDES)):
        text(slide, .65, .47, 12, .70, item["title"], 34, WHITE, True)
    if item["n"] in SECTION_OF:
        tracker(slide, SECTION_OF[item["n"]])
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
    text(slide, .68, 1.30, 12, 1.22, "Harmony", 72, WHITE, True)
    text(slide, .72, 2.60, 11.9, .62, "My heart is racing. My watch knows it. My music has no idea.", 31, GREEN, True)
    for index, (name, fill) in enumerate(MOMENTS):
        x = .72 + index * 3.00
        rect(slide, x, 3.90, 2.80, .90, fill)
        text(slide, x, 3.90, 2.80, .90, name, 22, WHITE, True, PP_ALIGN.CENTER)


def node(slide, x, y, width, title, detail, ink=GREEN, height=.90):
    rect(slide, x, y, width, height)
    text(slide, x + .14, y + .10, width - .24, .32, title, 16, ink, True)
    text(slide, x + .14, y + .47, width - .24, height - .54, detail, 13, WHITE if ink == GREEN else MUTED)


def architecture(slide):
    """The logic of the app: what runs on the iPhone, what stays outside, how feedback comes back."""
    rect(slide, 2.55, 1.45, 7.90, 4.50, BG, GREEN)
    text(slide, 2.78, 1.55, 2.4, .28, "ON YOUR IPHONE", 13, GREEN, True)
    left, middle, right, width = 2.75, 5.375, 8.00, 2.25
    node(slide, middle, 1.95, width, "③ Song scores", "energy + positivity")
    arrow(slide, middle + width / 2 - .21, 2.94, "↓")
    node(slide, left, 3.40, width, "① Your energy", "vs your normal")
    arrow(slide, 4.98, 3.66)
    node(slide, middle, 3.40, width, "Queue engine", "a song per step")
    arrow(slide, 7.60, 3.66)
    node(slide, right, 3.40, width, "Player", "plays, explains why")
    node(slide, left, 4.85, 4.875, "② Personal learning", "learns you, tunes the rest")
    arrow(slide, left + width / 2 - .21, 4.42, "↑")
    arrow(slide, middle + width / 2 - .21, 4.42, "↑")
    node(slide, right, 4.85, width, "Your feedback", "answers, skips, likes", AMBER)
    arrow(slide, right + width / 2 - .21, 4.42, "↓", AMBER)
    arrow(slide, 7.60, 5.11, "←", AMBER)

    node(slide, .40, 3.40, 1.80, "Apple Watch", "heart, steps, sleep", BLUE)
    arrow(slide, 2.24, 3.66, "→", BLUE)
    node(slide, 10.85, 3.40, 1.83, "Spotify", "library, playback", BLUE)
    arrow(slide, 10.34, 3.66, "↔", BLUE)
    node(slide, 10.85, 1.95, 1.83, "Cloud", "language model", BLUE)
    line(slide, middle + width, 2.40, 10.85, 2.40, BLUE, 1.4)
    text(slide, 7.85, 2.04, 2.5, .30, "titles + artists only", 13, MUTED)

    text(slide, .65, 6.35, 12.0, .45, "Privacy-first: your health data never leaves the phone.", 20, GREEN, True)


def marker(slide, x, y, ink, shape_kind=MSO_SHAPE.OVAL, size=.13):
    shape = slide.shapes.add_shape(shape_kind, Inches(x - size / 2), Inches(y - size / 2),
                                   Inches(size), Inches(size))
    shape.fill.solid()
    shape.fill.fore_color.rgb = color(ink)
    shape.line.fill.background()


def bars(slide, rows, x0, scale, top, step, axis):
    """Horizontal AUROC bars on a 0–1 scale, random guessing dashed at 0.5."""
    for index, (label, value, ink) in enumerate(rows):
        y = top + index * step
        text(slide, .65, y, x0 - .85, .55, label, 17, ink, ink == GREEN)
        rect(slide, x0, y + .05, value * scale, .45, ink)
        text(slide, x0 + value * scale + .12, y + .02, .90, .50, f"{value:.2f}", 22, ink, True)
    line(slide, x0, axis, x0 + scale, axis, MUTED)
    for tick, label in ((0, "0"), (.5, "0.5 · random"), (1, "1 · perfect")):
        x = x0 + tick * scale
        line(slide, x, axis, x, axis + .06, MUTED)
        text(slide, x - .80, axis + .10, 1.60, .28, label, 14, MUTED, align=PP_ALIGN.CENTER)
    line(slide, x0 + .5 * scale, top - .12, x0 + .5 * scale, axis, MUTED, 1, dashed=True)


def state_model(slide):
    text(slide, .65, 1.45, 12.0, .40, "AUROC on people the model never saw · trained on 282 students", 19, WHITE, True)
    bars(slide, (("Time of day only", .534, MUTED), ("+ your watch", .597, GREEN), ("Best published", .58, BLUE)),
         3.60, 7.00, 2.40, .85, 5.05)


def personal_layer(slide):
    """Shared model against learning from you, after a week of answers, for energy and stress."""
    for x, label, ink in ((.65, "Shared model", MUTED), (3.30, "Learning from you", GREEN)):
        rect(slide, x, 1.55, .22, .22, ink)
        text(slide, x + .35, 1.45, 2.6, .40, label, 17, ink, ink == GREEN)
    text(slide, 6.40, 1.45, 6.25, .40, "AUROC after a week of answers", 17, MUTED, align=PP_ALIGN.RIGHT)
    x0, scale, axis = 2.60, 8.00, 5.30
    for group, (name, shared, personal) in enumerate((("Energy", .516, .820), ("Stress", .560, .775))):
        top = 2.25 + group * 1.45
        text(slide, .65, top, 1.80, 1.05, name, 22, WHITE, True)
        for row, (value, ink) in enumerate(((shared, MUTED), (personal, GREEN))):
            y = top + row * .55
            rect(slide, x0, y + .04, value * scale, .42, ink)
            text(slide, x0 + value * scale + .12, y, .90, .50, f"{value:.2f}", 20, ink, True)
    line(slide, x0, axis, x0 + scale, axis, MUTED)
    for tick, label in ((0, "0"), (.5, "0.5 · random"), (1, "1 · perfect")):
        x = x0 + tick * scale
        line(slide, x, axis, x, axis + .06, MUTED)
        text(slide, x - .80, axis + .10, 1.60, .28, label, 14, MUTED, align=PP_ALIGN.CENTER)
    line(slide, x0 + .5 * scale, 2.15, x0 + .5 * scale, axis, MUTED, 1, dashed=True)


def result(slide, x, y, width, number, label):
    rect(slide, x, y, width, 1.35)
    rect(slide, x, y, .045, 1.35, GREEN)
    text(slide, x + .25, y + .14, width - .45, .62, number, 32, GREEN, True)
    text(slide, x + .25, y + .80, width - .45, .40, label, 17, MUTED)


# EmoPhone replayed in time order, pooled AUROC by days of use (project blog, Table VI).
REPLAY = (
    ("Shared model", MUTED, (0.511, 0.534, 0.516, 0.507), 2.0),
    ("Harmony, 2 answers a day", GREEN, (0.511, 0.736, 0.820, 0.810), 3.6),
)


def replay(slide):
    for x, (label, ink, _, weight) in zip((.73, 3.10), REPLAY, strict=True):
        line(slide, x, 1.61, x + .31, 1.61, ink, weight)
        marker(slide, x + .155, 1.61, ink)
        text(slide, x + .40, 1.45, 3.6, .32, label, 16, ink, ink == GREEN)

    positions = (1.83, 3.82, 5.80, 7.79)

    def y_at(value):
        return 5.64 - (value - .50) / .35 * 3.40

    for tick in (.50, .60, .70, .80):
        y = y_at(tick)
        line(slide, 1.45, y, 8.88, y, MUTED if tick == .50 else PANEL2)
        text(slide, .74, y - .15, .61, .30, f"{tick:.1f}", 15, MUTED, align=PP_ALIGN.RIGHT)
    for x, day in zip(positions, ("1–3", "4–7", "8–14", "15+"), strict=True):
        text(slide, x - .40, 5.86, .80, .32, day, 17, WHITE, align=PP_ALIGN.CENTER)
    text(slide, 3.79, 6.29, 2.02, .34, "Days of use", 15, MUTED, align=PP_ALIGN.CENTER)
    text(slide, 7.85, 5.72, 1.00, .26, "Random", 13, MUTED, align=PP_ALIGN.RIGHT)

    for label, ink, values, weight in REPLAY:
        points = [(x, y_at(value)) for x, value in zip(positions, values, strict=True)]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            line(slide, x1, y1, x2, y2, ink, weight)
        for x, y in points:
            marker(slide, x, y, ink, size=.17 if ink == GREEN else .12)
    text(slide, 4.00, y_at(.736) + .11, .73, .29, "0.74", 18, GREEN, True)
    text(slide, 5.55, y_at(.820) + .15, .78, .29, "0.82", 18, GREEN, True)

    rect(slide, 9.30, 2.60, 3.35, 2.10)
    rect(slide, 9.30, 2.60, .045, 2.10, GREEN)
    text(slide, 9.55, 2.80, 3.0, .70, "0.52 → 0.82", 30, GREEN, True)
    text(slide, 9.55, 3.60, 2.95, .85, "in one week,\nwith two answers a day", 17, MUTED)


# The energy each song of a 5-song Stress queue aims at, from 0.85 down to 0.15, for each of the
# three ways (QueueTargets.swift: S1, S2, S3), with the mean reward in the pilot (report Table X).
WAYS = (
    ("Gradual", (.85, .85, .617, .383, .15), "0.60", BLUE),
    ("Half-way at once", (.85, .50, .383, .267, .15), "0.77", AMBER),
    ("Stay longer", (.85, .85, .85, .50, .15), "0.89", GREEN),
)


def bandit(slide):
    text(slide, .65, 1.40, 12.0, .40, "Contextual bandit · Thompson sampling · three actions", 19, WHITE, True)

    def y_at(value):
        return 5.75 - value * 4.10

    left, step = 1.55, 1.35
    line(slide, left, y_at(.05), left + 4 * step, y_at(.05), PANEL2)
    text(slide, .45, y_at(.85) - .16, .90, .32, "Start", 15, MUTED, align=PP_ALIGN.RIGHT)
    text(slide, .45, y_at(.15) - .16, .90, .32, "Goal", 15, MUTED, align=PP_ALIGN.RIGHT)
    for song in range(5):
        text(slide, left + song * step - .40, y_at(.05) + .08, .80, .30, f"Song {song + 1}", 14, MUTED,
             align=PP_ALIGN.CENTER)
    for name, plan, reward, ink in WAYS:
        points = [(left + song * step, y_at(value)) for song, value in enumerate(plan)]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            line(slide, x1, y1, x2, y2, ink, 3)
        for px, py in points:
            marker(slide, px, py, ink, size=.17)

    text(slide, 7.75, 2.05, 4.9, .32, "Mean reward in the pilot", 15, MUTED)
    for index, (name, _, reward, ink) in enumerate(WAYS):
        y = 2.50 + index * .58
        line(slide, 7.75, y + .22, 8.15, y + .22, ink, 3)
        text(slide, 8.35, y, 3.0, .44, name, 18, WHITE, ink == GREEN)
        text(slide, 11.45, y, 1.20, .44, reward, 22, ink, True, PP_ALIGN.RIGHT)
    result(slide, 7.75, 4.45, 4.90, "−11% regret", "with context · 500 simulated queues")


def guess(slide, y, title, detail, ink):
    rect(slide, 4.55, y, 4.00, 1.40)
    text(slide, 4.75, y + .30, 3.60, .40, title, 20, ink, True)
    text(slide, 4.75, y + .78, 3.60, .34, detail, 16, MUTED)


def songs(slide):
    rect(slide, .65, 1.50, 3.30, 3.30)
    text(slide, .65, 2.05, 3.30, 1.00, "1 in 9", 54, GREEN, True, PP_ALIGN.CENTER)
    text(slide, .80, 3.20, 3.00, .90, "of your songs are in MuSe,\na public set of 90,000", 16, MUTED,
         align=PP_ALIGN.CENTER)
    arrow(slide, 4.06, 2.96)
    guess(slide, 1.50, "Semantic neighbours", "on the phone: closest MuSe songs", GREEN)
    text(slide, 6.34, 2.92, .42, .45, "+", 26, WHITE, True, PP_ALIGN.CENTER)
    guess(slide, 3.40, "Language model", "in the cloud: an educated guess", BLUE)
    text(slide, 4.55, 4.90, 4.00, .32, "for the other 8, averaged", 15, MUTED, align=PP_ALIGN.CENTER)
    arrow(slide, 8.66, 2.96)
    rect(slide, 9.25, 1.50, 3.40, 3.30)
    text(slide, 9.25, 2.45, 3.40, .55, "Every song", 26, WHITE, True, PP_ALIGN.CENTER)
    text(slide, 9.25, 3.10, 3.40, .50, "energy + positivity", 21, GREEN, True, PP_ALIGN.CENTER)
    text(slide, .65, 5.75, 12.0, .45, "Only song titles and artists leave the phone.", 20, GREEN, True)


def pilot(slide):
    text(slide, .65, 1.40, 7.3, .40, "Cyprien · 10 days · his own watch and Spotify", 20, WHITE, True)
    bars(slide, (("Shared model", .58, MUTED), ("Personal layer", .76, GREEN)), 3.10, 4.40, 2.30, .80, 3.85)
    text(slide, .65, 4.65, 7.3, .85, "+0.18 AUROC", 48, GREEN, True)
    text(slide, .65, 5.50, 7.3, .40, "in ten days, just by learning him", 19, WHITE)
    for index, (number, label) in enumerate((("21", "queues,\non all 10 days"),
                                             ("33 / 41", "questions\nanswered"),
                                             ("71%", "of queues\nfit the moment"))):
        y = 1.40 + index * 1.30
        rect(slide, 8.40, y, 4.25, 1.10)
        text(slide, 8.60, y, 1.85, 1.10, number, 30, GREEN, True)
        text(slide, 10.50, y, 2.10, 1.10, label, 16, MUTED)


def stat(slide, x, y, number, unit, label, width=3.85):
    rect(slide, x, y, width, 1.55)
    rect(slide, x, y, .045, 1.55, GREEN)
    shape = slide.shapes.add_textbox(Inches(x + .25), Inches(y + .16), Inches(width - .40), Inches(.65))
    frame = shape.text_frame
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.word_wrap = False
    for value, size in ((number, 34), (unit, 20)):
        run = frame.paragraphs[0].add_run()
        run.text = value
        run.font.name = "Aptos"
        run.font.size = Pt(size)
        run.font.bold = True
        run.font.color.rgb = color(GREEN)
    text(slide, x + .25, y + .92, width - .45, .40, label, 17, MUTED)


def conclusion(slide):
    for index, (number, unit, label) in enumerate((
        ("+0.18", " AUROC", "in ten days of real life"),
        ("71", "%", "of queues fit the moment"),
        ("0.34", " s", "from the tap to the queue"),
    )):
        stat(slide, .65 + index * 4.08, .85, number, unit, label)
    text(slide, .73, 3.05, 11.9, 1.15, "Harmony.", 66, WHITE, True)
    text(slide, .73, 4.30, 11.9, .75, "Your own music, at the right moment.", 38, GREEN, True)
    text(slide, .73, 5.20, 11.9, .60, "And what it learns about you stays on your phone.", 26, WHITE)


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
    for item, renderer in zip(SLIDES, renderers, strict=True):
        renderer(base(deck, item))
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
