"""Offline compositor for Last Train. All light transport up to grade() is linear HDR.
Run from the root with regular Python, after the Cycles passes.
"""

from pathlib import Path
import sys
import argparse
import time
from math import floor, tau, sin, cos, exp, sqrt
from subprocess import Popen, PIPE

import numpy as np
import cv2
import blink
import breath
from timetable import LIFT, FRAMES, FPS, active

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "docs" / "bridge2"
PUBLIC = ROOT / "public" / "city"
sys.path.insert(0, str(ROOT / "docs" / "render-python"))
import OpenEXR  # noqa: E402
from numba import njit, prange, set_num_threads  # noqa: E402

set_num_threads(6)
cv2.setNumThreads(5)
HORIZON = 0.404 - LIFT * 0.019 * 16 / 9
ZCAM = 10 + LIFT
FOV = 0.85


def load(label):
    file = OpenEXR.File(str(CACHE / (label + ".exr")))
    passes = file.channels()
    rgba = passes["ViewLayer.Combined"].pixels.astype(np.float32)
    return rgba, passes["ViewLayer.Depth.Z"].pixels.copy()


def clouds(w, h, rng):
    # Several octaves of stretched value noise and domain warp for rolling stratus.
    def layer(i):
        small = rng.standard_normal((4 * 2**i, 5 * 2**i), dtype="f")
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)

    y, x = np.mgrid[:h, :w].astype("f")
    swirl = layer(0) + 0.7 * layer(1) + 0.26 * layer(2) + 0.18 * layer(3)
    detail = sum(layer(i) * 0.635 ** (i - 2) for i in range(2, 10))
    folded = cv2.remap(
        detail,
        x + swirl * w * 0.028,
        y + swirl * h * 0.015,
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT_101,
    )
    return 0.33 * swirl + 0.74 * folded


@njit(cache=True, inline="always")
def smooth(x):
    a = min(1.0, max(0.0, x))
    return a * a * (3 - 2 * a)


@njit(cache=True, inline="always")
def reflected_light(rgb, u, v, depth, plate):
    """Roll off the fixed strip-light reflections before halation.

    The railway deck appears in both passes. Limit its correction in world
    space so that windows and headlamps stay bright as they cross the patch.
    """
    power = 0.213 * rgb[0] + 0.715 * rgb[1] + 0.072 * rgb[2]
    knee = 0.18
    if power <= knee:
        return 1.0
    if plate and 0.73 < u < 0.85 and 0.155 < v < 0.49:
        # Two glints from the glass return and the wet sill around the corner.
        side = smooth((u - 0.73) / 0.028) * smooth((0.85 - u) / 0.035)
        glass = smooth((v - 0.155) / 0.055) * smooth((0.319 - v) / 0.045)
        sill = smooth((v - 0.353) / 0.042) * smooth((0.49 - v) / 0.044)
        weight = side * (glass + sill)
        shoulder = 0.09
    elif 0.4 < u < 0.7 and 0.49 < v < 0.87:
        height = ZCAM - depth * (v - HORIZON) * 9 / (16 * FOV)
        weight = smooth((height - 5.03) / 0.12) * smooth((5.98 - height) / 0.16)
        weight *= smooth((depth - 19) / 4) * smooth((40 - depth) / 5)
        weight *= smooth((u - 0.4) / 0.055) * smooth((0.7 - u) / 0.084)
        shoulder = 0.24
    else:
        return 1.0
    excess = power - knee
    return 1 - weight * excess * (1 - (1 + excess / shoulder) ** -0.65) / power


@njit(cache=True, parallel=True)
def light_field(rgba, z, cloud, left=0, top=0):
    h, w = cloud.shape
    rows, cols = z.shape
    out = np.empty((rows, cols, 3), np.float32)
    moisture = np.zeros((rows, cols), np.float32)
    for i in prange(rows):
        v = (top + i + 0.5) / h
        for j in range(cols):
            u = (left + j + 0.5) / w
            a = rgba[i, j, 3]
            d = min(410.0, z[i, j])
            gas = cloud[top + i, left + j]
            # Distance through a humid ground layer, lit by the city and the river.
            density = 0.0068 + 0.0023 * min(1.0, max(0.0, v / 0.39))
            mist = 1.0 - exp(-density * max(0.0, d - 17.0))
            high = exp(-19 * (v - 0.325) ** 2 - 17 * (u - 0.56) ** 2)
            lamps = exp(-153 * (v - 0.37) ** 2 - 60 * (u - 0.54) ** 2)
            fog = (0.19 + 0.89 * high + 0.59 * lamps) * (1 + 0.065 * gas)
            optical = 1 - mist * 0.91
            sky = (0.46 + 2.35 * v) * (0.64 + 0.36 * high) * exp(0.29 * gas)
            # Out of focus low clouds behind the bluish glow of the rooftops.
            gain = reflected_light(rgba[i, j], u, v, d, True)
            for k in range(3):
                c = rgba[i, j, k] * gain
                # Bright skyline windows can penetrate the mist.
                f = (
                    c * (optical + 0.33 * mist * min(c, 1.0))
                    + a * mist * (0.02, 0.089, 0.147)[k] * fog
                )
                if v < 0.486:
                    f += (1 - a) * (0.015, 0.092, 0.127)[k] * sky
                out[i, j, k] = f
            if v > 0.486:
                moisture[i, j] = 1 - a
    return out, moisture


@njit(cache=True, parallel=True)
def rolling(dst, rgba, z, weight, water):
    # Pre-multiplied glass, rain and fast moving edges come from the same shutter.
    h, w, _ = dst.shape
    rh, rw, _ = rgba.shape
    for i in prange(rh):
        y = i + h - rh
        for j in range(rw):
            a = rgba[i, j, 3]
            if a < 0.0001:
                continue
            x = j + w - rw
            water[y, x] *= 1 - a * weight
            d = z[i, j]
            # Depth is point-sampled, unlike the colour pass.
            if d > 500:
                d = 26
            mist = 1.0 - exp(-0.009 * max(0.0, d - 17))
            gain = reflected_light(rgba[i, j], (x + 0.5) / w, (y + 0.5) / h, d, False)
            for k in range(3):
                c = rgba[i, j, k] * gain
                amber = min(1.0, max(0.0, rgba[i, j, 0] - rgba[i, j, 2]) * 5)
                val = (
                    c * (1 - mist * 0.9 + min(0.42, mist * 1.9) * amber)
                    + a * mist * (0.019, 0.089, 0.158)[k]
                )
                dst[y, x, k] += weight * (val - a * dst[y, x, k])


@njit(cache=True, inline="always")
def noise(n, x, y):
    i, j = floor(x), floor(y)
    u, v = x - i, y - j
    i, j = i & 255, j & 255
    a, b = (i + 1) & 255, (j + 1) & 255
    return (n[j, i] * (1 - u) + n[j, a] * u) * (1 - v) + (
        n[b, i] * (1 - u) + n[b, a] * u
    ) * v


@njit(cache=True, inline="always")
def sample(img, x, y, k):
    i, j = int(x), int(y)
    u, v = x - i, y - j
    return (img[j, i, k] * (1 - u) + img[j, i + 1, k] * u) * (1 - v) + (
        img[j + 1, i, k] * (1 - u) + img[j + 1, i + 1, k] * u
    ) * v


@njit(cache=True, parallel=True)
def waterline(dst, water, z, n, t):
    """Intersect the tide with masonry, posts and abutments before the train pass.

    The plate includes the footings below zero. Its alpha alone would put
    the water at their bottom. Cycles Z here measures depth along camera Y.
    """
    h, w = z.shape
    for i in prange(int(h * 0.486) + 1, h):
        pitch = ((i + 0.5) / h - HORIZON) * 9 / (16 * FOV)
        for j in range(w):
            alpha = 1 - water[i, j]
            depth = z[i, j]
            if alpha < 0.0001 or depth > 500:
                continue
            elevation = ZCAM - depth * pitch
            if elevation > 0.46:
                continue
            if elevation < -0.36:
                water[i, j] = 1.0
                dst[i, j, 0] = dst[i, j, 1] = dst[i, j, 2] = 0.0
                continue

            # Evaluate the water height at the wall. The ripple moves around a
            # corner continuously even when the two faces differ in depth.
            x = ((j + 0.5) / w - 0.5) * depth / FOV
            y = depth
            low = noise(n, 1.4 * x, 3 * y + 3 * sin(t))
            swell = 0.023 * sin(4.5 * x + 13 * y + 19 * t + low)
            sway = 0.015 * cos(9.7 * x - 17.2 * y - 28 * t)
            rebound = noise(n, 5.4 * x + sin(3 * t), 6.7 * y + 1.5 * cos(7 * t))
            ripple = sin(27 * x + 36 * y - 41 * t + 2.2 * rebound)
            delta = elevation - (swell + sway + 0.013 * rebound + 0.007 * ripple)
            footprint = depth / (FOV * w)
            exposed = smooth(0.5 + delta / (1.7 * footprint))

            # A tide stain stays put above the moving wave. Only broken pieces
            # of the curved meniscus catch the blue sky along a sheltered edge.
            stone = noise(n, 8.3 * x + elevation, 7.8 * y + 13 * elevation)
            grain = noise(n, 32 * x - 7 * elevation, 33 * y + 31 * elevation)
            reach = 0.166 + 0.038 * stone + 0.017 * grain
            stain = smooth((reach - elevation) / 0.125)
            worn = 1 - stain * min(0.53, max(0.18, 0.36 + 0.07 * grain))
            hollow = exp(-10.8 * abs(delta))
            contact = exp(-(((delta + 0.009) / (0.013 + 0.38 * footprint)) ** 2))
            breakage = smooth(0.4 + 0.39 * rebound + 0.28 * ripple + 0.12 * grain)
            glint = contact * breakage
            wash = max(0.0, 0.28 + 0.35 * rebound + 0.14 * grain) * hollow * exposed
            edge_light = alpha * (glint + 0.28 * wash)
            for k in range(3):
                dst[i, j, k] *= exposed * worn * (1 - 0.23 * hollow)
                dst[i, j, k] += edge_light * (0.026, 0.061, 0.072)[k]
            # Occlude the sky at the very foot of the wall. Leave the existing
            # transparent fraction alone on the silhouettes of narrow posts.
            shadow = 1 - 0.87 * hollow * smooth((delta + 0.35) / 0.15)
            water[i, j] += alpha * (1 - exposed) * shadow


@njit(cache=True, parallel=True)
def river(dst, amount, z, n, mirror, rough, motion, t):
    # Intersect the primary ray with z=0. Shift the sample on the virtual
    # camera film by the local wave slope, twice for the reflected ray.
    h, w = amount.shape
    mh, mw, _ = mirror.shape
    for i in prange(int(h * 0.485), h):
        v = (i + 0.5) / h
        depth = ZCAM * (16 / 9) * FOV / (v - HORIZON)
        near = 26 / depth
        haze = 1 - exp(-0.0067 * max(0.0, depth - 39))
        for j in range(w):
            a = amount[i, j]
            if a < 0.0001:
                continue
            u = (j + 0.5) / w
            x = (u - 0.5) * depth / FOV
            y = depth
            # Slow current under capillary waves. Traveling fields curve back
            # to their initial offsets after one full loop.
            m = noise(n, 1.4 * x, 3 * y + 3 * sin(t))
            swell = 0.75 * sin(4.5 * x + 13 * y + 19 * t + m) + 0.49 * cos(
                9.7 * x - 17.2 * y - 28 * t
            )
            q = noise(n, 2 * x + 2 * cos(t), 5.5 * y + 2 * sin(t))
            chop = noise(
                n,
                3.8 * x + 1.3 * sin(6 * t) + q * 0.5,
                16 * y + 3 * cos(4 * t) + 0.64 * swell,
            )
            fine = noise(n, 9 * x + 1.72 * cos(12 * t), 32 * y + 1.78 * sin(13 * t))
            normal = 0.38 * swell + 0.29 * q + 0.64 * chop + 0.39 * fine
            cross = noise(n, 4 * x + 3 * sin(3 * t), 17 * y + 3 * cos(5 * t))
            dx = (0.006 * cross + 0.003 * q + 0.002 * swell) * (0.43 + 0.61 * near)
            dy = (0.068 * normal + 0.011 * m) * (0.49 + 0.53 * near)
            # A drop hits an offset cell of the canal, sending a ring of
            # shorter ripples across the moving long wave.
            cx = floor(x * 1.6)
            cy = floor(y * 1.6)
            seed = n[cy & 255, cx & 255]
            # t is an angle. Each patch sees a whole number of impacts per loop.
            phase = (t * (29 + round(5 * sin(seed * 71))) / tau + seed) % 1
            r = sqrt(
                (x * 1.6 - cx - 0.5 - 0.1 * sin(seed * 98)) ** 2
                + (y * 1.6 - cy - 0.5 - 0.1 * cos(seed * 94)) ** 2
            )
            dist = r - phase * 0.385
            if abs(dist) < 0.13:
                kick = 0.059 * smooth(phase * 12) * (1 - phase)
                dy += kick * cos(92 * dist) * exp(-540 * dist * dist)
            # At the foot of a wall the reflected ray has little distance to
            # travel. Keep those reflections close to their real footprint.
            travel = smooth((z[i, j] / depth - 1) * ZCAM / 0.34)
            dx *= 0.18 + 0.82 * travel
            dy *= 0.12 + 0.88 * travel
            mx = min(mw - 1.01, max(0.0, (0.5 + (u - 0.5) * 25 / 30.6 + dx) * mw - 0.5))
            my = min(
                mh - 1.01,
                max(
                    0.0,
                    (0.5 + 0.29 * 16 / 9 - (v - HORIZON) * 25 / 30.6 + dy) * mh - 0.5,
                ),
            )
            fresnel = min(
                0.74, max(0.13, 0.135 + 0.69 * (1 - 11.2 / depth) ** 4 + 0.086 * normal)
            )
            flicker = 0.8 + 0.24 * normal
            # Long broken specular trails under the bridge lights.
            for k in range(3):
                reflection = sample(mirror, mx, my, k)
                reflection += sample(rough, mx, my, k) * (0.44 + 0.31 * travel)
                c = (0.0011, 0.0108, 0.016)[k] * flicker + reflection * fresnel * (
                    1.34,
                    1.53,
                    1.15,
                )[k]
                # Light reflected from the moving window band and scattered
                # by short facets which are too steep to see the mirror image.
                c += (
                    motion[int(min(w - 1, max(0, j + w * (dx + 0.018)))), k]
                    * max(0.0, normal + 0.38) ** 2
                    * 0.33
                )
                dst[i, j, k] += a * (c * (1 - haze) + haze * (0.012, 0.051, 0.077)[k])


@njit(cache=True, parallel=True)
def glass(dst, lights, t):
    """Grazing reflection in the lower panes. The curve compresses the passing windows."""
    h, w, _ = dst.shape
    for y in prange(int(h * 0.44)):
        v = y / h
        if v < 0.2:
            for x in range(int(w * 0.43), int(0.77 * w)):
                red = dst[y, x, 0]
                if red > dst[y, x, 1] * 2 and red > 0.3:
                    u = x / w
                    pulse = 0.5 + 0.5 * cos(tau * (10 * t + floor(u * 74) * 0.37))
                    intensity = (0.26 + 0.73 * pulse**6) * (
                        0.11 if abs(u - 0.692) < 0.005 else 1.0
                    )
                    for k in range(3):
                        dst[y, x, k] *= intensity
        if v < 0.302:
            continue
        for x in range(int(w * 0.766), w):
            u = x / w
            lower = 0.431 - 0.03 * (u - 0.77) / 0.23
            if v >= lower:
                continue
            fac = exp(-(((v - lower + 0.022) / 0.025) ** 2))
            gloss = max(0.0, 1 - 6.2 * dst[y, x, 0]) * 0.25 + 0.016
            dx = u - 0.76
            # Two warm plumes curl away from the espresso cup.
            if 0.86 < u < 0.891 and 0.342 < v < 0.387:
                height = (0.387 - v) * 23
                for m in range(2):
                    plume = (
                        0.8757
                        + 0.0015 * m
                        - 0.003 * height
                        + 0.0018 * height * sin(9 * height - 7 * t * tau + m * 2)
                    )
                    diff = (u - plume) / (0.0007 + 0.0024 * height)
                    alpha = (
                        (1 - height) ** 2
                        * exp(-diff * diff)
                        * (0.47 + 0.32 * sin(11 * height - 7 * t * tau + m))
                    )
                    for k in range(3):
                        dst[y, x, k] += alpha * (0.102, 0.088, 0.07)[k]
            col = int(w * (0.414 + dx * 0.84 + dx * dx * 6.66))
            for k in range(3):
                dst[y, x, k] += lights[min(col, w - 1), k] * fac * gloss


@njit(cache=True, parallel=True)
def antialias(image, water, soft, offset):
    # Filter the specular plane only. Preserve sharp rain and stone silhouettes.
    h, w, _ = image.shape
    for y in prange(offset, h):
        for x in range(w):
            if water[y, x] > 0.001:
                mix = smooth(water[y, x] * 2.5)
                for k in range(3):
                    image[y, x, k] = round(
                        image[y, x, k] * (1 - mix) + soft[y - offset, x, k] * mix
                    )


def blur_down(data, size):
    mini = cv2.resize(
        data,
        (max(1, int(data.shape[1] / size)), max(1, int(data.shape[0] / size))),
        interpolation=cv2.INTER_AREA,
    )
    return cv2.GaussianBlur(mini, (0, 0), 2.1)


def lens(color):
    # Multiscale halation. Keep room lights and the train stripe colored.
    h, w, _ = color.shape
    peak = cv2.resize(color, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    peak = np.maximum(0, peak - 0.24)
    np.minimum(peak, 10.3, out=peak)
    glow = cv2.GaussianBlur(peak, (0, 0), 1.4) * 0.078
    for radius, weight in [(2.4, 0.091), (6, 0.079), (15, 0.062), (29, 0.034)]:
        layer = blur_down(peak, radius * w / 2160)
        cv2.addWeighted(
            glow, 1, cv2.resize(layer, (w // 2, h // 2)), weight, 0, dst=glow
        )
    flare = cv2.GaussianBlur(np.maximum(peak - 2, 0), (0, 0), w * 0.008, sigmaY=1.16)
    cv2.addWeighted(glow, 1, flare, 0.036, 0, dst=glow)
    return cv2.resize(glow, (w, h))


@njit(cache=True, parallel=True)
def grade(color, glow, streaks, dither):
    h, w, _ = color.shape
    image = np.empty((h, w, 3), np.uint8)
    for y in prange(h):
        v = (y + 0.5) / h
        for x in range(w):
            u = (x + 0.5) / w
            vignette = 1 - 0.53 * (u - 0.63) ** 2 - 0.58 * (v - 0.43) ** 2
            # Slanting rain backlit by the windows, barely visible in shadow.
            rain = (
                streaks[y, x] * (0.36 + min(1.3, glow[y, x, 0] * 5)) * (0.53 + u * 0.53)
            )
            for k in range(3):
                z = color[y, x, k] + glow[y, x, k] + rain * (0.56, 0.84, 1.0)[k]
                z = max(z, 0) * vignette * (0.845, 0.869, 0.835)[k]
                # Filmic toe and highlight roll-off.
                curve = (z * (1.9 * z + 0.059)) / (z * (1.93 * z + 0.858) + 0.153)
                tone = 255 * sqrt(curve) + dither[y, x] + (1.0, 5.0, 8.0)[k]
                image[y, x, 2 - k] = min(255, max(0, tone))
    return image


class Canal:
    def __init__(self):
        rng = np.random.default_rng(202612)
        plate, z = load("canal")
        h, w = z.shape
        self.w = w
        self.h = h
        cloud = clouds(w, h, rng)
        self.base, self.water = light_field(plate, z, cloud)
        self.window, self.breaths = self.window_poses(cloud, breath)
        self.eyes, self.lids = self.window_poses(cloud, blink)
        # Z is point sampled. Fill the missing subpixel depths where the
        # antialiased edge has a fractional opaque contribution.
        edge = (z > 500) & (plate[:, :, 3] > 0)
        z[edge] = cv2.erode(z, np.ones((3, 3), np.uint8))[edge]
        self.depth = z
        self.n = rng.standard_normal((256, 256), dtype="f")
        self.dither = rng.normal(0.5, 0.82, (h, w)).astype("f")
        m, _ = load("reflection")
        self.mirror = np.ascontiguousarray(
            m[:, :, :3] + (1 - m[:, :, 3:]) * np.float32([0.016, 0.083, 0.15])
        )
        self.rough = cv2.GaussianBlur(self.mirror, (0, 0), 3.7, sigmaY=25)
        self.drops = []
        for scale, count in [(0.48, 4200), (1.05, 1230), (2.3, 210)]:
            # Speeds are integral numbers of transits for seamless rain.
            speed = rng.integers(round(scale * 13), round(scale * 23), count)
            self.drops.append(
                (
                    rng.random(count),
                    rng.random(count),
                    speed,
                    scale,
                    rng.uniform(0.012, 0.059, count) * scale**0.76,
                )
            )

    def window_poses(self, cloud, animation):
        left, top, right, bottom = animation.crop(self.w)
        window = np.s_[top:bottom, left:right]
        # Feather the two passes independently to keep the rest of the
        # window free of indirect lighting noise.
        y, x = np.mgrid[top:bottom, left:right].astype("f") * (2560 / self.w)
        if animation is blink:
            # Mask each lens separately to keep the bridge and brow still.
            side = np.maximum(abs(x - 2314) - 6, abs(y - 445) - 3)
            front = np.maximum(abs(x - 2339) - 7, abs(y - 443) - 3)
            fade = np.clip(1 - np.minimum(side, front) / 3, 0, 1)
        else:
            # Stop the shoulder pass before the sleeve meets the chair.
            fade = np.clip(
                np.minimum.reduce(
                    [(x - 2321) / 22, (2418 - x) / 12, (y - 460) / 19, (558 - y) / 28]
                ),
                0,
                1,
            )
        matte = (fade**2 * (3 - 2 * fade))[:, :, None]
        poses = []
        for i in range(animation.POSES):
            rgba, depth = load(f"{animation.__name__}{i:02d}")
            field, _ = light_field(rgba, depth, cloud, left, top)
            if i == 0:
                # Only add the change in incident light. The first pose
                # stays pixel-identical to the original (full-frame) plate.
                rest = field
            poses.append((field - rest) * matte)
        return window, poses

    def rain(self, t):
        w, h = self.w, self.h
        rain = np.zeros((h, w), "f")
        for x, y, speed, scale, opacity in self.drops:
            y1 = (y + speed * t) % 1
            x1 = (x - y1 * 0.062) % 1
            drops = np.zeros_like(rain)
            drops[np.int32(y1 * h), np.int32(x1 * w)] = opacity
            length = round(h * 0.011 * scale)
            # Kinetic blur over the exposure interval.
            kernel = np.zeros((length, 7), "f")
            for i in range(length):
                u = 3 - (i - length * 0.5) * 0.11
                j = int(u)
                strength = sin((i + 0.5) * 3.14159 / length)
                kernel[i, j] = strength * (1 - u + j)
                kernel[i, j + 1] = strength * (u - j)
            rain += cv2.filter2D(drops, -1, kernel)
        return cv2.GaussianBlur(rain, (5, 5), 0.64)

    def frame(self, frame, poster=False):
        t = frame / FRAMES
        dst = self.base.copy()
        exposure = breath.phase(t) * breath.POSES
        i = int(exposure)
        a = exposure - i
        dst[self.window] += (1 - a) * self.breaths[i] + a * self.breaths[
            (i + 1) % breath.POSES
        ]
        shut = blink.closure(frame)
        if shut:
            exposure = shut * (blink.POSES - 1)
            i = min(int(exposure), blink.POSES - 2)
            a = exposure - i
            dst[self.eyes] += (1 - a) * self.lids[i] + a * self.lids[i + 1]
        water = self.water.copy()
        waterline(dst, water, self.depth, self.n, tau * t)
        train_light = np.zeros((self.w, 3), "f")
        if active(frame):
            # The poster is exposed at the same instant, with the shutter closed.
            cars, z = load("still0000" if poster else "express%04d" % frame)
            weight = min(
                1.0,
                max(
                    0.0,
                    min(
                        active((frame + i) % FRAMES) + (abs(i) / 12.0)
                        for i in range(-12, 13)
                    ),
                ),
            )
            rolling(dst, cars, z, weight, water)
            band = np.maximum(
                cars[int(self.h * 0.105) : int(self.h * 0.385), :, :3] - 0.24, 0
            )
            spec = np.minimum(band, 2.0).mean(axis=0)
            train_light[-spec.shape[0] :] = spec * weight
            train_light = cv2.blur(train_light, (1, 17))
        glass(dst, train_light, t)
        river(
            dst,
            water,
            self.depth,
            self.n,
            self.mirror,
            self.rough,
            train_light,
            tau * t,
        )
        display = grade(dst, lens(dst), self.rain(t), self.dither)
        offset = int(self.h * 0.48)
        antialias(
            display, water, cv2.GaussianBlur(display[offset:], (7, 7), 0.97), offset
        )
        return display


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("frames", nargs="*", type=int)
    args.add_argument("--film", action="store_true")
    args.add_argument("--follow", action="store_true")
    args.add_argument("--poster", action="store_true")
    args.add_argument("--count", type=int, default=FRAMES)
    config = args.parse_args()
    start = time.monotonic()
    stage = Canal()
    if config.film:
        cmd = [
            "ffmpeg"
            if not Path("C:/ffmpeg/bin/ffmpeg.exe").exists()
            else "C:/ffmpeg/bin/ffmpeg.exe",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "bgr24",
            "-s",
            f"{stage.w}x{stage.h}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-vcodec",
            "libx264",
            "-threads",
            "6",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-crf",
            "12",
            "-movflags",
            "+faststart",
            str(CACHE / "edit.mp4"),
        ]
        proc = Popen(cmd, stdin=PIPE)
        for i in range(config.count):
            if config.follow and active(i):
                file = CACHE / ("express%04d.exr" % i)
                while not file.exists() or time.time() - file.stat().st_mtime < 1.5:
                    time.sleep(0.8)
            proc.stdin.write(stage.frame(i).tobytes())
            if i % 20 == 0:
                print(i, round(time.monotonic() - start, 1), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Encoding failed")
    else:
        for i in config.frames or [0]:
            frame = stage.frame(i, poster=config.poster and i == 0)
            cv2.imwrite(
                str(CACHE / f"grade{i}.jpg"), frame, [cv2.IMWRITE_JPEG_QUALITY, 96]
            )
            if config.poster and i == 0:
                cv2.imwrite(
                    str(PUBLIC / "canal.webp"), frame, [cv2.IMWRITE_WEBP_QUALITY, 92]
                )
            print(i, round(time.monotonic() - start, 2))
