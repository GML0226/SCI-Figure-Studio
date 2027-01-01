"""Generic demo: no bar labels, plus a handmade legend to adopt explicitly."""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

fig, axes = plt.subplots(1, 2, figsize=(7, 3.5))
colors = ["#78AADD", "#E7BE4B", "#B98AD1", "#DC5138"]
hatches = ["", "/", "\\", "xx"]
names = ["Baseline", "Quarter", "Half", "Proposed"]
for j, ax in enumerate(axes):
    for i, (color, hatch) in enumerate(zip(colors, hatches)):
        # Deliberately omit label: the editor can discover each BarContainer.
        ax.bar([i*.16, 1+i*.16], [55+i*6-j*2, 70+i*4-j], width=.15,
               color=color, edgecolor="#303030", hatch=hatch)
    ax.set_xticks([.24, 1.24], ["Dataset A", "Dataset B"])
    ax.set_ylim(40, 95)
    ax.set_title(["Metric A (%)", "Metric B (%)"][j])
fig.subplots_adjust(top=.73, bottom=.19, wspace=.3)
for i, (color, hatch, name) in enumerate(zip(colors, hatches, names)):
    x = .12 + (i//2)*.46
    y = .92 - (i%2)*.085
    fig.add_artist(Rectangle((x, y-.025), .04, .05, transform=fig.transFigure,
                            facecolor=color, edgecolor="#303030", hatch=hatch))
    fig.text(x+.055, y, name, va="center", fontsize=9)
plt.show()
