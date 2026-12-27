"""Helmet insignia in the 896-unit portrait relief rig."""

import numpy as np

from tools.studio.relief import inside


def galspan(s, cx, cy, width, height, tilt=0):
    """Project the GalSpan crown and two separate swept horns onto a shell.

    The disc has a short foot between the horns. The lower inside edges of
    the horns turn back toward it, leaving a sliver of bare metal.
    """
    x = (s.x - cx) / width
    y = (s.y - cy - tilt * (s.x - cx)) / height
    u = np.abs(x)
    # Local coordinates run from -1 to 1 across the whole mark.
    scale = min(width, height)
    cap = .61 - np.hypot(u, (y + .115) * .83)
    foot = inside(u, y, [(-.1, .36), (.14, .36), (.19, .74), (-.1, .74)])
    disc = np.maximum(cap, foot) * scale
    outer = 1 - np.hypot(u, (y - .16) / .82)
    inner = np.hypot(u, (y + .14) / 1.07) - .67
    horn = np.minimum.reduce((outer, inner, u - .15 - .31 * (y - .55),
                              y + .43 - .27 * (u - .7))) * scale
    s.inlay(np.maximum(horn, disc) + 2.2, (.22, .25, .24), .5, .41)
    s.inlay(s.lift(horn, -2.5, 2), (.004, .008, .007), .14, .54)
    s.inlay(s.lift(disc, 2.5, 2), (.012, .063, .105), .16, .53)


def bora_bars(s, outline, seam, paint):
    """Split the painted field at the shell seam, retaining its unpainted gap."""
    s.inlay(np.minimum(s.shape(outline), s.path(seam) - 3.5), paint, .08, .42)


def shoulder(s):
    """Orange fork wrapping over the left shoulder pad."""
    s.inlay([(56, 793), (103, 778), (123, 775), (147, 790), (146, 811),
             (129, 816), (111, 799), (66, 806)], (.83, .122, .009), .06, .52, fray=2)


def collar_mark(s, cx, cy):
    """The open chevron and short inner stroke on the shared steel neck seal."""
    x, y = s.x - cx, s.y - cy
    arch = inside(x, y, [(-34, 14), (1, -19), (28, 18), (12, 17), (-1, -2), (-19, 15)])
    tick = inside(x, y, [(-10, 14), (0, 4), (6, 16)])
    s.inlay(np.maximum(arch, tick), (.84, .79, .65), .28, .4)
