"""
Shared chart style for all EDA notebooks, so every figure looks the same
(same colors, fonts, thin marks, light grid).

Two themes:
  default -> figures for the paper, saved to outputs/figures/
  slides  -> TikTok-palette figures for the presentation, saved to outputs/figures_slides/
Choose the slides theme by setting the environment variable EDA_THEME=slides before running a notebook.
"""

import os
from pathlib import Path

import matplotlib.pyplot as plt

THEME = os.environ.get("EDA_THEME", "default")

if THEME == "slides":
    # TikTok-derived palette, checked with the palette validator on a white surface:
    # all pairs pass lightness band, chroma floor, colour-blind separation (worst dE 14.9)
    # and 3:1 contrast. Teal = TikTok cyan darkened to stay readable on white.
    # Charts use at most three series, so only three validated slots are defined.
    BLUE = "#0FA3B1"                                       # single-series charts
    CATEGORICAL = ["#0FA3B1", "#FE2C55", "#6A5AE0"]        # teal, TikTok red, indigo
    SEQ = ["#5FC2CC", "#2FAAB6", "#0E8F9B", "#085C64"]     # one hue, light -> dark; light end 2.08:1 vs white
    NEUTRAL = "#E3E3E6"                                    # background shading
    INK = "#161823"                                        # text only, never a data colour
    INK_2 = "#55565E"
    GRID = "#E6E6EA"
    SURFACE = "#FFFFFF"
    FONT = "TikTok Sans"   # same typeface as the slides; bundled in assets/fonts (SIL Open Font License)
    FIG_DIR = "figures_slides"
    SHOW_TITLES = False    # the slide title carries the takeaway, so charts do not repeat it
else:
    # Colors (validated reference palette). One hue for single-series charts;
    # categorical slots are used in this fixed order when a chart needs several series.
    BLUE = "#2a78d6"
    CATEGORICAL = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100",
                   "#e87ba4", "#008300", "#6250d6", "#e34948"]
    SEQ = ["#eef4fc", "#86b6ef", "#2a78d6", "#104281"]
    NEUTRAL = "#d9d8d3"
    INK = "#0b0b0b"        # primary text
    INK_2 = "#52514e"      # secondary text (axis labels, notes)
    GRID = "#e4e3df"
    SURFACE = "#fcfcfb"
    FONT = "Segoe UI"      # compact sans-serif; falls back to the matplotlib default if not installed
    FIG_DIR = "figures"
    SHOW_TITLES = False    # in the paper the numbered caption is the figure title (APA 7), so the image carries none


def chart_title(ax, text, **kw):
    """Chart title; omitted in the slides theme (the slide title states the takeaway)."""
    if SHOW_TITLES:
        ax.set_title(text, **kw)


def chart_suptitle(fig, text, **kw):
    """Figure-level title; omitted in the slides theme."""
    if SHOW_TITLES:
        fig.suptitle(text, **kw)


def month_labels(labels):
    """'Nov 2025', 'Dec 2025', 'Jan 2026' -> 'Nov\\n2025', 'Dec', 'Jan\\n2026':
    the year is shown only on the first month and on January, so ticks do not crowd."""
    out = []
    for k, lab in enumerate(labels):
        mon, year = str(lab).split(" ")
        out.append(f"{mon}\n{year}" if k == 0 or mon == "Jan" else mon)
    return out


def _luminance(rgb):
    """WCAG relative luminance of an (r, g, b) tuple in 0-1."""
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb[:3]]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def text_on(rgb):
    """Pick white or INK for a label on a coloured cell, whichever has the higher contrast."""
    from matplotlib.colors import to_rgb
    bg = _luminance(rgb)
    ink = _luminance(to_rgb(INK))
    contrast_white = 1.05 / (bg + 0.05)
    contrast_ink = (max(bg, ink) + 0.05) / (min(bg, ink) + 0.05)
    return "white" if contrast_white > contrast_ink else INK


# Figures are drawn at their printed width so that text prints at its true size
# (APA 7: figure text 8-14 pt). Requested figure sizes are rescaled to this width;
# the height gets 20% extra room because the text is now relatively larger.
TARGET_WIDTH_IN = 7.5 if THEME == "slides" else 6.5    # slides: wide 16:9 layouts; paper: printed width
HEIGHT_ROOM = 1.05 if THEME == "slides" else 1.2


def _fit(figsize):
    w, h = figsize
    s = TARGET_WIDTH_IN / w
    return (TARGET_WIDTH_IN, round(h * s * HEIGHT_ROOM, 2))


def _install_sizing() -> None:
    """Rescale figsize in plt.subplots / plt.figure and wrap long figure captions (idempotent)."""
    import matplotlib.figure as mfig
    if getattr(plt, "_balik_sized", False):
        return
    orig_subplots, orig_figure, orig_text = plt.subplots, plt.figure, mfig.Figure.text

    def subplots(*args, **kw):
        if kw.get("figsize"):
            kw["figsize"] = _fit(kw["figsize"])
        return orig_subplots(*args, **kw)

    def figure(*args, **kw):
        if kw.get("figsize"):
            kw["figsize"] = _fit(kw["figsize"])
        return orig_figure(*args, **kw)

    def text(self, x, y, s, *args, **kw):
        kw.setdefault("wrap", True)          # captions wrap at the figure edge instead of widening it
        return orig_text(self, x, y, s, *args, **kw)

    plt.subplots, plt.figure, mfig.Figure.text = subplots, figure, text
    plt._balik_sized = True


def apply_style() -> None:
    """Call once at the top of each notebook."""
    _install_sizing()
    plt.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK_2,
        "axes.titlecolor": INK,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,   # grid lines behind the bars, not on top
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "font.size": 11,
        "figure.dpi": 110,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    })
    if FONT:
        from matplotlib import font_manager
        fonts_dir = Path(__file__).resolve().parents[1] / "assets" / "fonts"
        for ttf in fonts_dir.glob("*/*.ttf"):                 # project fonts (static instances only)
            if "Variable" not in ttf.name:
                font_manager.fontManager.addfont(str(ttf))
        if any(f.name == FONT for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.family"] = FONT


def _place_captions(fig) -> None:
    """Move figure captions (fig.text placed below the plot, y < 0) to sit just under
    everything else in the figure, so they never collide with axis labels."""
    caps = [t for t in fig.texts if t.get_position()[1] < 0 and t.get_visible()]
    if not caps:
        return
    renderer = fig.canvas.get_renderer()
    for t in caps:
        t.set_visible(False)
    bottom_in = fig.get_tightbbox(renderer).y0          # lowest point of axes, labels, legends (inches)
    for t in caps:
        t.set_visible(True)
    y_in = bottom_in - 0.08
    for t in sorted(caps, key=lambda t: -t.get_position()[1]):
        t.set_va("top")
        t.set_y(y_in / fig.get_figheight())
        y_in -= t.get_window_extent(renderer).height / fig.dpi + 0.04


def save_fig(fig, name: str, root: Path) -> Path:
    """Save a figure to outputs/<figures or figures_slides>/<name>.png."""
    _place_captions(fig)
    path = root / "outputs" / FIG_DIR / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    return path
