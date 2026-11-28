"""Regenerate the README figure from this repository's versioned CSV tables (Matplotlib)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
GREEN, BLUE, ORANGE, GRAY, INK = "#137064", "#376a83", "#b1562c", "#99a9ad", "#16383f"


def rows(filename):
    with (ROOT / "data" / filename).open(newline="") as source:
        return list(csv.DictReader(source))


def axes_style(axis):
    axis.spines[:].set_visible(False)
    axis.tick_params(length=0, colors=INK, labelsize=10, pad=5)
    axis.set_axisbelow(True)
    axis.grid(axis="x", color="#dce6e5", linewidth=0.7)


def finish(fig, output):
    fig.savefig(ROOT / "figures" / output, dpi=155, facecolor="white", metadata={"Software": "Matplotlib"})
    plt.close(fig)

full = {r["method"]: int(r["archive_bytes"]) for r in rows("enwik9.csv")}
pairs = [("bzip2-9", "plain_bz2", "sem_bz2"), ("Brotli-11", "raw_brotli11", "sem_brotli11"),
         ("XZ-9 extreme", "raw_xz9e", "sem_xz9e")]
saved = [(full[direct] - full[split]) / 1e6 for _, direct, split in pairs]
transfer = rows("transfer.csv")
peppol = [r for r in rows("sector_controls.csv") if r["family"] == "peppol"]
def relative(subset, split):
    return 100 * (sum(int(r[split]) for r in subset) / sum(int(r["raw_xz_bytes"]) for r in subset) - 1)
changes = [relative([r for r in transfer if r["family"].startswith("shared-mime")], "f018_bytes"),
           relative([r for r in transfer if r["family"].startswith("iso-codes")], "f018_bytes"),
           relative(peppol, "six_xz_bytes")]
fig, (left, right) = plt.subplots(1, 2, figsize=(10.8, 3.45))
fig.subplots_adjust(left=.122, right=.967, top=.66, bottom=.22, wspace=.53)
fig.text(.025,.915,"One XML transform, three compression backends",size=19,weight="bold",color=INK)
fig.text(.025,.80,"Complete archives on the original corpus and on external files.",size=11,color=INK)
for ax in (left,right):
    axes_style(ax)
left.set_title("enwik9 · 1 billion input bytes",loc="left",size=11,weight="bold",color=INK)
left.barh(range(3),saved,height=.49,color=GREEN)
left.set_yticks(range(3),[p[0] for p in pairs])
left.invert_yaxis()
left.set_xlim(0,4.05)
for i,num in enumerate(saved):
    left.text(num+.06,i,f"{num:.3f}",va="center",color=INK,fontsize=10)
left.set_xlabel("Savings in decimal MB",color=INK)
right.set_title("Other XML · same XZ settings",loc="left",size=11,weight="bold",color=INK)
right.barh(range(3),changes,height=.49,color=[GREEN if n<0 else ORANGE for n in changes])
right.set_yticks(range(3),["MIME file","7 ISO tables","10 Peppol files"])
right.invert_yaxis()
right.set_xlim(-20,32)
right.axvline(0,color=INK,linewidth=1)
for i,num in enumerate(changes):
    right.text(num+(.7 if num>0 else -.7),i,f"{num:+.1f}%",va="center",ha="left" if num>0 else "right",color=INK,fontsize=9)
right.set_xlabel("Size change vs direct XZ (%)",color=INK)
finish(fig,"xml-transfer.png")
