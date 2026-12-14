"""One orbit of the motion-control rig, in metres and frames."""

FPS = 30
LENGTH = 22
FRAMES = FPS * LENGTH
LIFT = 1.36
START = 1.68


def station(frame):
    # Arc length in metres, including the out-of-shot part of the circuit.
    return START + 216 * frame / FRAMES


def active(frame):
    if frame > FRAMES // 2:
        frame -= FRAMES
    return -97 < station(frame) < 86
