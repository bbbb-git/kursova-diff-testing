import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

ROOT = Path(__file__).resolve().parent.parent
ANALYSIS = ROOT / "results" / "analysis"
OUT_DIR = ROOT / "results" / "figures"

SERIES = ["#257de0", "#f47230", "#00b894"]
HATCH_INK = ["#1757ac", "#b84f17", "#007a62"]
HATCHES = ["", "///", "\\\\\\"]
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
SET_NAMES = {"manual": "Ручні тест-кейси (EP/BVA)",
             "jsontestsuite": "JSONTestSuite",
             "mutated": "Мутаційний фазинг"}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": TEXT,
    "xtick.color": TEXT,
    "ytick.color": TEXT,
    "hatch.linewidth": 1.2,
})


def read(name):
    with (ANALYSIS / f"{name}.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def pct(value):
    return float(value.rstrip("%"))


def ua(value):
    return f"{value:.1f}".replace(".", ",") + " %"


def style(ax, axis="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def bars(ax, positions, values, slot, horizontal=False, **kw):
    draw = ax.barh if horizontal else ax.bar
    return draw(positions, values, color=SERIES[slot], edgecolor=HATCH_INK[slot],
                hatch=HATCHES[slot], linewidth=0, **kw)


def label(ax, container, fmt):
    ax.bar_label(container, labels=[fmt(v) for v in container.datavalues],
                 padding=3, color=TEXT, fontsize=10)


def save(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(OUT_DIR / f"{name}.png", dpi=200)
    plt.close(fig)
    print(f"  {name}.png")


def by_expected():
    rows = read("3_by_expected")
    cats = ["ACCEPT", "REJECT", "IMPL"]
    names = {"ACCEPT": "Вимагає прийняти\n(ACCEPT)", "REJECT": "Вимагає відхилити\n(REJECT)",
             "IMPL": "На розсуд реалізації\n(IMPL)"}
    fig, ax = plt.subplots(figsize=(8, 4.5))
    width = 0.38
    for i, s in enumerate(["manual", "jsontestsuite"]):
        vals = [pct(r["percent"]) for c in cats for r in rows if r["set"] == s and r["expected"] == c]
        b = bars(ax, [x + (i - 0.5) * width for x in range(3)], vals, i, width=width * 0.94,
                 label=SET_NAMES[s])
        label(ax, b, ua)
    ax.set_xticks(range(3), [names[c] for c in cats])
    ax.set_ylabel("Входи з розбіжністю, %")
    ax.set_ylim(0, 100)
    style(ax)
    ax.legend(frameon=False, loc="upper left")
    save(fig, "fig_by_expected")


def sources():
    rows = read("1_sources")
    names = [SET_NAMES[r["set"]].replace(" (", "\n(") for r in rows]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2))
    b = bars(a1, range(3), [pct(r["percent"]) for r in rows], 0, width=0.6)
    label(a1, b, ua)
    a1.set_ylabel("Входи з розбіжністю, %")
    b = bars(a2, range(3), [int(r["patterns"]) for r in rows], 0, width=0.6)
    label(a2, b, lambda v: f"{v:.0f}")
    a2.set_ylabel("Кількість різних типів розбіжностей")
    for ax in (a1, a2):
        ax.set_xticks(range(3), names, fontsize=9.5)
        ax.margins(y=0.15)
        style(ax)
    save(fig, "fig_sources")


def categories():
    rows = read("8_categories")[::-1]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    b = bars(ax, range(len(rows)), [int(r["inputs"]) for r in rows], 0, horizontal=True, height=0.6)
    ax.bar_label(b, labels=[f'{r["inputs"]} ({ua(pct(r["percent"]))})' for r in rows],
                 padding=3, color=TEXT, fontsize=10)
    ax.set_yticks(range(len(rows)), [r["category"].capitalize() for r in rows])
    ax.set_xlabel("Кількість входів з розбіжністю")
    ax.margins(x=0.18)
    style(ax, "x")
    save(fig, "fig_categories")


def stacked(rows, value_names, xlabel, name, legend_loc, height=4.2):
    rows = rows[::-1]
    fig, ax = plt.subplots(figsize=(9, height))
    left = [0] * len(rows)
    for i, s in enumerate(["manual", "jsontestsuite", "mutated"]):
        vals = [int(r[s]) for r in rows]
        bars(ax, range(len(rows)), vals, i, horizontal=True, height=0.62, left=left,
             label=SET_NAMES[s])
        left = [a + v for a, v in zip(left, vals)]
    for y, total in enumerate(left):
        ax.text(total + max(left) * 0.01, y, str(total), va="center", color=TEXT, fontsize=10)
    ax.set_yticks(range(len(rows)), [value_names(r) for r in rows])
    ax.set_xlabel(xlabel)
    ax.margins(x=0.08)
    style(ax, "x")
    ax.legend(frameon=False, loc=legend_loc)
    save(fig, name)


def conformance():
    rows = read("5_conformance")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    width = 0.38
    for i, (col, name) in enumerate([("manual_accepts_invalid", SET_NAMES["manual"]),
                                     ("jts_accepts_invalid", "JSONTestSuite (файли n_)")]):
        b = bars(ax, [x + (i - 0.5) * width for x in range(len(rows))],
                 [int(r[col]) for r in rows], i, width=width * 0.94, label=name)
        label(ax, b, lambda v: f"{v:.0f}")
    ax.set_xticks(range(len(rows)), [r["parser"] for r in rows])
    ax.set_ylabel("Прийнято входів, що порушують граматику")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.margins(y=0.15)
    style(ax)
    ax.legend(frameon=False, loc="upper left")
    save(fig, "fig_conformance")


def main():
    print(f"Графіки збережено в {OUT_DIR}:")
    by_expected()
    sources()
    categories()
    stacked(read("7_causes")[:-1], lambda r: f'{r["cause"]}  {r["description"]}',
            "Кількість входів з розбіжністю", "fig_causes", "lower right", height=4.8)
    stacked(read("4_minority"), lambda r: r["parser"],
            "Скільки разів парсер опинявся в меншості", "fig_minority", "upper right")
    conformance()


if __name__ == "__main__":
    main()