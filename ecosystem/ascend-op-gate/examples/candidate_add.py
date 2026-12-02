import numpy as np

CHUNK = 1024


def run(inputs):
    x, y = inputs["x"], inputs["y"]
    out = np.empty_like(x)
    for start in range(0, x.size, CHUNK):
        stop = min(start + CHUNK, x.size)
        out[start:stop] = x[start:stop] + y[start:stop]
    return out
