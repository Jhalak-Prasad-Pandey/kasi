"""The charts of the README as SVG files, in a light and a dark version. No plotting library."""

from __future__ import annotations

from dataclasses import dataclass

FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', Helvetica, Arial, sans-serif"
WIDTH = 1000


@dataclass(frozen=True)
class Theme:
    name: str
    surface: str
    ink: str
    quiet: str
    rule: str
    bar: str
    neutral: str


LIGHT = Theme("light", "#ffffff", "#1f2328", "#59636e", "#d1d9e0", "#257de0", "#8c959f")
DARK = Theme("dark", "#0d1117", "#f0f6fc", "#9198a1", "#3d444d", "#338ced", "#6e7681")

# The touchstone looks the same in both themes. Red means wrong in every chart.
SLAB = "#23282b"
CHALK = "#f1f3f2"
GOLDS = ("#e3b23c", "#efc250", "#cf9f33", "#e8b944")
WRONG = "#f0654f"


def _text(x: float, y: float, content: str, colour: str, size: int = 15, **style: str) -> str:
    extra = "".join(f' {name.replace("_", "-")}="{value}"' for name, value in style.items())
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{colour}"{extra}>{content}</text>'


def _swatch(x: float, y: float, width: int, height: int, colour: str) -> str:
    return f'<rect x="{x:g}" y="{y:g}" width="{width}" height="{height}" rx="2" fill="{colour}"/>'


def _svg(height: int, title: str, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'font-family="{FONT}" role="img" aria-label="{title}">\n' + "\n".join(body) + "\n</svg>\n"
    )


def _grain(i: int) -> int:
    """A fixed scramble of whole numbers, so that every stone always looks the same."""
    h = (i * 0x9E3779B1) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 0x85EBCA77) & 0xFFFFFFFF
    return h ^ (h >> 13)


@dataclass(frozen=True)
class Stone:
    """One touchstone: the answers of one AI, the surest first, and how many Kasi accepts."""

    title: str
    note: str
    right: list[bool]
    accepted: int | None


def _stone(stone: Stone, y: float, theme: Theme) -> list[str]:
    height, side = 118, 16
    top, line, bottom = y + 12, y + 12 + 60, y + height - 10
    step = (WIDTH - 2 * side) / len(stone.right)
    strokes: dict[tuple[str, bool], list[str]] = {}
    for i, right in enumerate(stone.right):
        grain = _grain(i)
        rough = (grain % 100) / 100
        x = side + (i + 0.5) * step
        faded = stone.accepted is not None and i >= stone.accepted
        colour = GOLDS[grain // 128 % 4] if right else WRONG
        start = top + 6 * rough if right else line + 3
        length = line - 3 - start if right else (bottom - line - 3) * (0.9 + 0.1 * rough)
        strokes.setdefault((colour, faded), []).append(f"M{x:.1f} {start:.1f}v{length:.1f}")
    parts = [
        f'<path fill="{SLAB}" stroke="{theme.rule}" stroke-opacity=".6" d="M16 {y:g}H978q22 0 22 17'
        f"V{y + height - 24:g}q0 24-19 24H26Q0 {y + height:g} 0 {y + height - 16:g}V{y + 21:g}"
        f'Q0 {y:g} 16 {y:g}Z"/>',
        f'<path stroke="{CHALK}" stroke-opacity=".3" d="M{side} {line:g}H{WIDTH - side}"/>',
    ]
    for (colour, faded), paths in sorted(strokes.items()):
        opacity = ' stroke-opacity=".3"' if faded else ""
        parts.append(
            f'<path stroke="{colour}" stroke-width="{max(1.2, step):.2f}"{opacity} '
            f'd="{"".join(paths)}"/>'
        )
    if stone.accepted is not None:
        x = side + stone.accepted * step
        parts.append(f'<path stroke="{CHALK}" stroke-width="2.5" d="M{x:.1f} {y:g}v{height}"/>')
    return parts


def _heading(title: str, subtitle: list[str], theme: Theme) -> list[str]:
    lines = [_text(0, 56 + 25 * i, line, theme.quiet, 19) for i, line in enumerate(subtitle)]
    return [_text(0, 26, title, theme.ink, 25, font_weight="600"), *lines]


def stones(title: str, subtitle: str, rows: list[Stone], theme: Theme) -> str:
    body = _heading(title, [subtitle], theme)
    legend = [
        (0, GOLDS[0], "a right answer, above the line"),
        (330, WRONG, "a wrong one, below the line"),
    ]
    for x, colour, label in legend:
        body.append(_swatch(x, 77, 6, 18, colour))
        body.append(_text(x + 16, 92, label, theme.ink, 19))
    y = 112.0
    for row in rows:
        body.append(_text(0, y + 22, row.title, theme.ink, 20, font_weight="600"))
        body.append(_text(WIDTH, y + 22, row.note, theme.quiet, 20, text_anchor="end"))
        body += _stone(row, y + 36, theme)
        y += 36 + 118 + 18
    return _svg(round(y - 10), title, body)


@dataclass(frozen=True)
class Gap:
    """What an AI expects of itself in one language, and the truth with its 95% range."""

    name: str
    expected: float
    real: float
    low: float
    high: float


def gaps(
    title: str,
    subtitle: str,
    legend: tuple[str, str],
    columns: tuple[str, str],
    groups: dict[str, list[Gap]],
    theme: Theme,
) -> str:
    """A grey dot for each expectation, a red one for the truth, and both numbers beside them."""
    left, right, longest = 250, 235, 0.65
    row, between = 36, 20
    scale = (WIDTH - left - right) / longest
    edge = (WIDTH - 118, WIDTH)  # where the two columns of numbers end
    body = [
        *_heading(title, [subtitle], theme),
        f'<circle cx="8" cy="85" r="8" fill="{theme.neutral}"/>',
        _text(24, 92, legend[0], theme.ink, 19),
        f'<rect x="438" y="80" width="42" height="10" rx="5" fill="{WRONG}" fill-opacity=".35"/>',
        f'<circle cx="459" cy="85" r="8" fill="{WRONG}"/>',
        _text(490, 92, legend[1], theme.ink, 19),
    ]
    marks = []
    y = 138.0
    top = y + 6
    for x, name in zip(edge, columns, strict=True):
        marks.append(_text(x, y, name, theme.quiet, 18, text_anchor="end"))
    for group, rows in groups.items():
        marks.append(_text(0, y, group, theme.ink, 20, font_weight="600"))
        y += 6
        for gap in rows:
            y += row
            middle = y - 7
            expected, real = left + gap.expected * scale, left + gap.real * scale
            low, high = left + gap.low * scale, left + gap.high * scale
            marks += [
                _text(18, y, gap.name, theme.ink, 20),
                f'<path stroke="{theme.neutral}" stroke-width="2.5" '
                f'd="M{expected:.1f} {middle:g}H{real:.1f}"/>',
                f'<rect x="{low:.1f}" y="{middle - 5:g}" width="{high - low:.1f}" height="10" '
                f'rx="5" fill="{WRONG}" fill-opacity=".35"/>',
                f'<circle cx="{expected:.1f}" cy="{middle:g}" r="8" fill="{theme.neutral}" '
                f'stroke="{theme.surface}" stroke-width="2"/>',
                f'<circle cx="{real:.1f}" cy="{middle:g}" r="8" fill="{WRONG}" '
                f'stroke="{theme.surface}" stroke-width="2"/>',
                _text(edge[0], y, f"{100 * gap.expected:.1f}%", theme.quiet, 20, text_anchor="end"),
                _text(
                    edge[1],
                    y,
                    f"{100 * gap.real:.1f}%",
                    theme.ink,
                    20,
                    text_anchor="end",
                    font_weight="600",
                ),
            ]
        y += row + between
    bottom = y - row - between + 14
    for tick in range(0, round(100 * longest) + 1, 10):
        x = left + tick / 100 * scale
        body.append(f'<path stroke="{theme.rule}" d="M{x:.1f} {top:g}V{bottom:g}"/>')
        body.append(_text(x, bottom + 22, f"{tick}%", theme.quiet, 17, text_anchor="middle"))
    return _svg(round(bottom + 32), title, body + marks)


def histogram(
    title: str, subtitle: list[str], errors: list[float], limit: float, theme: Theme
) -> str:
    """How the true error rates of many certificates compare with the promise."""
    left, bottom_space = 20, 54
    bins, bins_below_limit = 32, 24  # so that the limit falls between two bins
    widest = limit * bins / bins_below_limit
    counts = [0] * bins
    for error in errors:
        counts[min(bins - 1, int(error / limit * bins_below_limit))] += 1
    body = _heading(title, subtitle, theme)
    top = 56 + 25 * len(subtitle) + 20
    height = 170
    base = top + height
    slot = (WIDTH - 2 * left) / bins
    for i, count in enumerate(counts):
        if count:
            tall = max(3.0, height * count / max(counts))
            colour = WRONG if i >= bins_below_limit else theme.bar
            r = min(4.0, tall)
            body.append(
                f'<path fill="{colour}" d="M{left + i * slot + 1:.1f} {base}v{-(tall - r):.1f}'
                f"q0 {-r:g} {r:g} {-r:g}h{slot - 2 - 2 * r:.1f}q{r:g} 0 {r:g} {r:g}"
                f'v{tall - r:.1f}Z"/>'
            )
    body.append(f'<path stroke="{theme.rule}" d="M0 {base + 0.5}H{WIDTH}"/>')
    for tick in range(0, int(100 * widest) + 1):
        x = left + tick / 100 / widest * (WIDTH - 2 * left)
        body.append(_text(x, base + 23, f"{tick}%", theme.quiet, 17, text_anchor="middle"))
    x = left + limit / widest * (WIDTH - 2 * left)
    body.append(
        f'<path stroke="{theme.ink}" stroke-width="1.5" stroke-dasharray="6 4" '
        f'd="M{x:.1f} {top - 8}V{base}"/>'
    )
    body.append(_text(x + 10, top + 8, f"promised: below {100 * limit:.0f}%", theme.ink, 19))
    body.append(
        _text(
            WIDTH,
            base + 48,
            "true error rate of the accepted answers",
            theme.quiet,
            17,
            text_anchor="end",
        )
    )
    return _svg(base + bottom_space, title, body)
