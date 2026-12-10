"""Every key we ship must be readable at a glance (CH 12-10: "filled and partly STILL not obviously different").

Each status mark is checked two ways:
- contrast: at least 3:1 against the page background (WCAG non-text contrast).
- distinct: any two states told apart by color alone must differ by at least 25 in CIE76 Delta E.
  A state may share a color family only if its shape differs, and the test says which shape (outline vs fill).
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROOM = (ROOT / "room" / "index.html").read_text(encoding="utf-8")
BG = "#0c2c1f"


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def contrast(a, b):
    la, lb = (0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(bb) for r, g, bb in (rgb(a), rgb(b)))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def lab(h):
    r, g, b = (_lin(c) for c in rgb(h))
    x, y, z = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, \
        (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def delta_e(a, b):
    return sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** 0.5


def var(name, page=ROOM):
    m = re.search(rf"--{name}:\s*(#[0-9a-fA-F]{{3,6}})", page)
    assert m, f"--{name} is not set"
    return m.group(1)


def check_key(states, bg=BG, min_contrast=3.0, min_de=25.0):
    """states: {label: (color, shape)}. Same shape means color alone must tell them apart."""
    problems = []
    for label, (col, _) in states.items():
        c = contrast(col, bg)
        if c < min_contrast:
            problems.append(f"{label} {col} is {c:.1f}:1 on {bg}, needs {min_contrast}:1")
    items = list(states.items())
    for i, (a, (ca, sa)) in enumerate(items):
        for b, (cb, sb) in items[i + 1:]:
            if sa == sb and delta_e(ca, cb) < min_de:
                problems.append(f"{a} and {b} are both {sa} and only {delta_e(ca, cb):.0f} apart in color, need {min_de}")
    return problems


def test_seat_marks_are_four_different_colors_and_shapes():
    states = {"filled": (var("st-f"), "solid circle"), "partly": (var("st-p"), "half circle"),
              "being built": (var("st-b"), "diamond"), "help wanted": (var("st-e"), "dashed ring")}
    assert not check_key(states)
    # the three solid marks must also differ by color, not just shape
    solid = {k: (v[0], "solid") for k, v in states.items() if k != "help wanted"}
    assert not check_key(solid)
    # help wanted is a hollow ring: it must not share a color with the solid "filled" mark it could be mistaken for
    assert delta_e(var("st-e"), var("st-f")) >= 25
    assert re.search(r"i\.d-e\{border:2\.5px dashed var\(--st-e\);background:none\}", ROOM), "help wanted must stay a hollow dashed ring"
    assert re.search(r"i\.d-p\{border:2px solid var\(--st-p\);background:linear-gradient", ROOM), "partly must stay a half-filled ring"


def test_the_checker_catches_a_bad_key():
    # the old marks: filled and partly both mint, told apart only by a thin fill difference
    assert check_key({"filled": ("#c4eed6", "dot"), "partly": ("#c4eed6", "dot")})
    assert check_key({"faint": ("#1d4a36", "dot")})


def blend(col, op, bg=BG):
    a, b = rgb(col), rgb(bg)
    return "#" + "".join(f"{round(op * x + (1 - op) * y):02x}" for x, y in zip(a, b))


def test_run_timeline_marks_tell_passed_failed_stopped_and_running_apart():
    m = re.search(r'col = c === "p" \? "(#\w+)" : c === "f" \? "(#\w+)" : c === "r" \? "(#\w+)" : c === "c" \? "(#\w+)"', ROOM)
    assert m, "the timeline's color per run state moved; update this test on purpose"
    op = float(re.search(r'const op = c === "p" \? ([\d.]+)', ROOM).group(1))
    p, f, r, c = m.groups()
    # skipped / canceled is drawn dotted (its own shape), so only the four solid states need different colors
    assert 'stroke-dasharray="2 2"' in ROOM
    assert not check_key({"passed": (blend(p, op), "tick"), "failed": (f, "tick"), "running": (r, "tick"),
                          "a check stopped a PR": (c, "tick")})


def test_speed_chart_lines_are_three_different_colors():
    page = (ROOT / "speed" / "index.html").read_text(encoding="utf-8")
    col = dict(re.findall(r'(\w+): "(#\w+)"', re.search(r"const COL = \{([^}]*)\}", page).group(1)))
    assert not check_key({"C": (col["c"], "line"), "Trawl": (col["trawl"], "line"), "Python": (col["python"], "line")})
    assert "seconds, log scale" in page and "beside its own line" in page
