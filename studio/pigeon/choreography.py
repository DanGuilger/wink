"""One take, 9.4 seconds: the wind brings a page, which folds, lands, winks and leaves.

Nothing appears from nowhere. The page starts behind the camera, where no window of
any shape can see it, and the pigeon is past the edge of the picture when it ends.
The clock reads 0 when the page is already in view, so the take starts before that.
"""

import math
from dataclasses import dataclass

from mathutils import Vector

from page import smooth

START, END = -1.0, 8.4
DURATION = END - START
ON_THE_ROOF = 1.05  # the page has slowed down and starts to fold
TAKE_OFF = 5.52


@dataclass(frozen=True)
class Cue:
    """Everything the model needs to know about one instant."""

    wing_open: float  # 0 folded on the back, 1 spread
    flap: float  # angle of the wing, in radians
    flap_speed: float  # -1 going down, 1 going up
    head_yaw: float
    head_tilt: float
    wink: float
    crouch: float
    legs: float  # 0 not there yet, 1 full size
    tuck: float  # legs pulled back in flight
    face: float  # beak and eyes growing in
    tail_fan: float
    foil: float  # neck turning from paper into iridescent film
    ink: float  # wing bars turning from print into solid ink
    position: Vector
    rotation: tuple[float, float, float]


def cue(t: float) -> Cue:
    wing_open = smooth(1.5, 2.2, t) * (1 - smooth(2.95, 3.35, t)) + smooth(5.25, 5.62, t)
    flap, flap_speed = _wing_beat(t)
    position, rotation = _path(t, flap_speed)
    return Cue(
        wing_open=wing_open,
        flap=flap,
        flap_speed=flap_speed,
        head_yaw=-0.20 * smooth(3.65, 3.95, t) * (1 - smooth(4.95, 5.2, t)),
        head_tilt=0.26 * smooth(3.95, 4.15, t) * (1 - smooth(4.95, 5.15, t)),
        wink=smooth(4.28, 4.38, t) * (1 - smooth(4.56, 4.70, t)),
        crouch=0.42 * smooth(2.98, 3.08, t) * (1 - smooth(3.1, 3.5, t))
        + 0.62 * smooth(5.2, 5.48, t) * (1 - smooth(5.5, 5.64, t)),
        legs=smooth(1.95, 2.5, t),
        tuck=0.45 * (1 - smooth(2.4, 2.9, t)) + smooth(5.72, 6.2, t),
        face=smooth(1.95, 2.35, t),
        tail_fan=1 + 1.5 * wing_open,
        foil=smooth(1.75, 2.75, t),
        ink=smooth(1.5, 2.2, t),
        position=position,
        rotation=rotation,
    )


def _wing_beat(t: float) -> tuple[float, float]:
    if t < 4:  # braking before the landing, 2.6 beats per second
        braking = smooth(2.0, 2.3, t) * (1 - smooth(2.9, 3.1, t))
        phase = (t - 2.05) * 2 * math.pi * 2.6
        return (
            0.25 + 0.62 * math.sin(phase) * braking + 0.2 * braking,
            -math.cos(phase) * braking,
        )
    flying = smooth(5.45, 5.65, t)  # taking off, 3.1 beats per second
    phase = (t - 5.62) * 2 * math.pi * 3.1
    flap = 0.95 * (1 - flying) + flying * (0.12 + 1.02 * math.cos(phase))
    return (flap, math.sin(phase) * flying)


def _path(t: float, flap_speed: float) -> tuple[Vector, tuple[float, float, float]]:
    if t > TAKE_OFF:
        u = t - TAKE_OFF
        position = Vector(
            (
                4.3 * u**1.7,
                -1.1 * u**1.8,
                1.9 * u**1.1 + 0.38 * u * u - 0.16 * flap_speed * min(1, u),
            )
        )
        roll = 0.22 * smooth(5.9, 6.8, t)
        pitch = -0.20 * smooth(5.45, 5.7, t) + 0.58 * smooth(5.75, 6.5, t)
        yaw = -0.22 * smooth(5.7, 6.9, t)
        return position, (roll, pitch, yaw)

    away = 1 - smooth(-0.6, 3.0, t)
    loose = 1 - smooth(1.2, 2.4, t)  # the page still belongs to the wind
    position = Vector(
        (
            -4.6 * away + 0.5 * math.sin(t * 1.7) * away,
            1.5 * away,
            4.4 * away**1.15 + 0.35 * math.sin(t * 2.3) * away,
        )
    )
    # Blown in over the reader's shoulder, fast at first and braking over the roof.
    behind = 1 - min(1, (t - START) / (ON_THE_ROOF - START))
    position += Vector((23.5, -24.5, 4.5)) * behind**2.4
    roll = 1.12 * (1 - smooth(1.1, 2.6, t)) + 0.10 * math.sin(t * 2.1) * loose
    braking = 0.34 * smooth(1.9, 2.5, t) * (1 - smooth(2.75, 3.05, t))
    pitch = -0.16 * math.sin(t * 1.6 + 0.4) * loose - braking
    yaw = -0.16 * (1 - smooth(1.0, 2.6, t))
    return position, (roll, pitch, yaw)
