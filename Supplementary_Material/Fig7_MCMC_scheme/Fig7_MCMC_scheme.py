"""Figure 7: modeling of the hourly grid connection status (scheme without data)"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrow, FancyArrowPatch, Rectangle

BLUE, GREY, LIGHT_GREY = "#3B5B7F", "#7A7A7A", "#9A9A9A"
PROB = r"$prob^{EV,plug\text{-}in}_{r,u,t}$"

# layout (mm)
WIDTH, HEIGHT = 180, 98
LEFT, RIGHT = 0.5, 179.5
GAP = 11
BOX_W = (RIGHT - LEFT - 2 * GAP) / 3
BOX_X = [LEFT + i * (BOX_W + GAP) for i in range(3)]
Y_BAR, H_BAR = 0.5, 12
Y_MCMC, H_MCMC, H_HEADER = 18, 23.5, 5
Y_BOX, H_BOX = 47, 33
Y_TIME = 93
STATE_W, STATE_H = 30, 5.5
Y_CONNECTED, Y_DISCONNECTED = Y_BOX + 16.5, Y_BOX + 3.5

plt.rcParams.update({
    "font.family": ["Arial", "DejaVu Sans"], "font.size": 7,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic", "figure.dpi": 150,
})


def block_arrow(ax, x, y, dx, dy, color, width=0.7, head=3.2, head_length=1.6):
    ax.add_patch(FancyArrow(x, y, dx, dy, width=width, head_width=head, head_length=head_length,
                            length_includes_head=True, facecolor=color, edgecolor="none"))


def thin_arrow(ax, start, end, rad=0.0):
    ax.add_patch(FancyArrowPatch(start, end, connectionstyle=f"arc3,rad={rad}", arrowstyle="-|>", mutation_scale=6,
                                 linewidth=0.8, color=BLUE, shrinkA=0, shrinkB=0))


def frame(ax, x, y, w, h):
    ax.add_patch(Rectangle((x, y), w, h, facecolor="white", edgecolor=BLUE, linewidth=1.0))


def box(ax, x, title, time):
    """Box with the two states (time=None: initial distribution)"""
    sup = "0" if time is None else time
    middle = x + BOX_W / 2
    frame(ax, x, Y_BOX, BOX_W, H_BOX)
    ax.text(middle, Y_BOX + H_BOX - 1.8, f"{title}\nin $t_{{{sup}}}$", ha="center", va="top", fontweight="bold",
            linespacing=1.35)
    x_state = middle - STATE_W / 2
    for y, name, symbol in ((Y_CONNECTED, "Connected", "1" if time is None else "11"),
                            (Y_DISCONNECTED, "Disconnected", "0" if time is None else "00")):
        ax.add_patch(Rectangle((x_state, y), STATE_W, STATE_H, facecolor=BLUE, edgecolor="none"))
        ax.text(middle, y + STATE_H / 2, name, ha="center", va="center", color="white", fontweight="bold")
        ax.text(x + 4.3, y + STATE_H / 2, rf"$p_{{{symbol}}}^{{t_{{{sup}}}}}$", ha="center", va="center", fontsize=7.5)
        if time is not None:                 # loop: the EV stays in the state
            thin_arrow(ax, (x_state - 0.4, y + 0.88 * STATE_H), (x_state - 0.4, y + 0.12 * STATE_H), rad=1.1)
    if time is not None:                     # change of the state: one arrow per direction
        top, bottom = Y_CONNECTED - 0.6, Y_DISCONNECTED + STATE_H + 0.6
        thin_arrow(ax, (middle - 1.6, top), (middle - 1.6, bottom))
        thin_arrow(ax, (middle + 1.6, bottom), (middle + 1.6, top))
        y_symbol = (top + bottom) / 2
        ax.text(middle - 3.4, y_symbol, rf"$p_{{10}}^{{t_{{{sup}}}}}$", ha="right", va="center", fontsize=7.5)
        ax.text(middle + 3.4, y_symbol, rf"$p_{{01}}^{{t_{{{sup}}}}}$", ha="left", va="center", fontsize=7.5)


fig = plt.figure(figsize=(WIDTH / 25.4, HEIGHT / 25.4))
ax = fig.add_axes((0, 0, 1, 1), xlim=(0, WIDTH), ylim=(0, HEIGHT))
ax.set_axis_off()

# timeline
block_arrow(ax, LEFT, Y_TIME, RIGHT - LEFT, 0, BLUE, width=5.5, head=9, head_length=6)
ax.text(WIDTH / 2, Y_TIME, "Discrete timeline (hourly states, 0:00 to 23:00)", ha="center", va="center",
        fontsize=7.5, color="white", fontweight="bold")

# initial distribution and transition matrices
for x, title, time in zip(BOX_X, ("Initial distribution", "Transition matrix", "Transition matrix"), (None, "n", "23")):
    box(ax, x, title, time)
    middle = x + BOX_W / 2
    block_arrow(ax, middle, Y_BOX + H_BOX, 0, 3.4, BLUE)
    ax.text(middle, Y_BOX + H_BOX + 4.2, f"$t_{{{time or 0}}}$", ha="center", va="bottom", fontsize=8)
    block_arrow(ax, middle, Y_BOX - 0.9, 0, -(Y_BOX - 0.9 - (Y_MCMC + H_MCMC) - 0.5), LIGHT_GREY)
for x in BOX_X[:2]:
    for y in (Y_BOX + H_BOX + 5.4, Y_BOX + H_BOX / 2):
        ax.text(x + BOX_W + GAP / 2, y, "…", ha="center", va="center", fontsize=11)

# simulation
frame(ax, LEFT, Y_MCMC, RIGHT - LEFT, H_MCMC)
ax.add_patch(Rectangle((LEFT, Y_MCMC + H_MCMC - H_HEADER), RIGHT - LEFT, H_HEADER, facecolor=BLUE, edgecolor="none"))
ax.text(LEFT + 2.5, Y_MCMC + H_MCMC - H_HEADER / 2, "MCMC simulation and scaling to E2M2s input", ha="left",
        va="center", fontsize=7.5, color="white", fontweight="bold")
steps = [
    "1) Estimate the initial distribution $p^{t_0}$ and the hourly transition matrices $P^{t}$ from the survey, "
    "separately for weekdays and weekends",
    "2) Simulate daily connection trajectories $s_i(t)$ (0 = disconnected, 1 = connected) for a large set of EVs "
    "using $p^{t_0}$ and $P^{t}$",
    f"3) Aggregate: share of connected EVs per hour = plug-in probability {PROB}",
]
for i, step in enumerate(steps):
    ax.text(LEFT + 2.5, Y_MCMC + H_MCMC - H_HEADER - 4.2 - i * 5.3, step, ha="left", va="baseline")
block_arrow(ax, WIDTH / 2, Y_MCMC - 0.9, 0, -(Y_MCMC - 0.9 - (Y_BAR + H_BAR) - 0.5), LIGHT_GREY)

# input and output
ax.add_patch(Rectangle((LEFT, Y_BAR), RIGHT - LEFT, H_BAR, facecolor=GREY, edgecolor="none"))
ax.text(WIDTH / 2, Y_BAR + 7.6, "Input (survey, $n$ = 260): hourly plug-in status (0/1) on a typical weekday and weekend day",
        ha="center", va="baseline", color="white")
ax.text(WIDTH / 2, Y_BAR + 3, "Output: empirical $p^{t_0}$, time-specific $P^{t}$, and hourly plug-in probability "
        f"profiles {PROB} for E2M2s", ha="center", va="baseline", color="white")

plt.show()
