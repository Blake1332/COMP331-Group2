# python graph.py
# ffmpeg -y -i cache/frames/frame_%04d.png cache/errors.mp4


from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from error import inject, reset
from vars import FIELDS, SYMBOLS


DAYS = 365
SEED = 42
FRAMES_DIR = Path("cache/frames")

ERROR_TO_ID = {
    "zero": 1,
    "missing": 2,
    "outlier": 3,
    "noise": 4,
    "scaling": 5,
}

COLORS = [
    "#101418",  # No error
    "#ff4d4f",  # Zero
    "#ff9f43",  # Missing
    "#54a0ff",  # Outlier
    "#2ecc71",  # Noise
    "#a66cff",  # Scaling
]


def parse_errors(error_string):
    #Convert inject() error descriptions into error types and fields so we can color them
    if not error_string:
        return []

    errors = []
    current_type = None
    current_fields = []

    for part in error_string.split(","):
        parts = part.strip().split(":", 2)

        if len(parts) == 3:
            if current_type:
                errors.append((current_type, current_fields))

            # Burst errors have burst
            current_type = parts[1] if parts[0] == "burst" else parts[0]
            current_fields = [parts[2].strip()]

        elif current_type:
            current_fields.append(part.strip())

    if current_type:
        errors.append((current_type, current_fields))

    return errors


def build_grid():
    reset(seed=SEED)

    field_count = len(FIELDS)
    grid = np.zeros((DAYS, len(SYMBOLS) * field_count), dtype=int)
    for day in range(DAYS):
        for symbol_index, symbol in enumerate(SYMBOLS):

            row = {
                "symbol": symbol,
                "open": 100.0,
                "dayHigh": 110.0,
                "dayLow": 90.0,
                "currentPrice": 105.0,
                "volume": 1_000_000,
            }

            for error_type, fields in parse_errors(inject(row)):
                error_id = ERROR_TO_ID.get(error_type)

                if error_id is None:
                    continue

                for field in fields:
                    if field not in FIELDS:
                        continue

                    column = symbol_index * field_count + FIELDS.index(field)
                    grid[day, column] = error_id

    return grid

def save_frames(grid):
    # save each frame to later add together with ffmpeg
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)

    colormap = ListedColormap(COLORS)
    display = np.zeros_like(grid)

    fig, ax = plt.subplots(
        figsize=(max(10, len(SYMBOLS) * 2.2), 8),
        facecolor=COLORS[0],
    )

    image = ax.imshow(
        display,
        cmap=colormap,
        vmin=0,
        vmax=5,
        aspect="auto",
        interpolation="nearest",
    )

    ax.set_axis_off()
    ax.set_position([0, 0, 1, 1])

    for day in range(DAYS):
        display[day] = grid[day]
        image.set_data(display)

        frame_path = FRAMES_DIR / f"frame_{day:04d}.png"
        fig.savefig(frame_path, dpi=150, pad_inches=0)

    plt.close(fig)

    print(f"Saved {DAYS} frames to: {FRAMES_DIR}")


if __name__ == "__main__":
    grid = build_grid()
    save_frames(grid)
