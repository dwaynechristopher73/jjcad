"""Exact reference values for the challenge parts, never taken from a kernel.

Groove family: a sphere of radius R with a groove all the way round the x axis
(|x| <= c, floor cylinder radius rf).  Everything is a solid of revolution about
x, so volume and area follow from the 2-D profile in the (x, rho) half-plane by
Pappus/Green: V = 2*pi*Int(rho dA) = 2*pi*Loop(-rho^2/2 dx),
A = 2*pi*Loop(rho ds), x_bar = Loop(-x rho^2/2 dx) / Loop(-rho^2/2 dx).
Each boundary piece is a line or a circular arc, integrated by mpmath to 30 digits.

Box family: closed forms for a box with every edge rounded, and its hollow.
"""
import json
import mpmath as mp

mp.mp.dps = 30


def _line(p, q):
    return ("L", p, q)


def _arc(c, r, a0, a1):
    return ("A", c, r, a0, a1)


def _seg_integrals(seg):
    if seg[0] == "L":
        (x0, y0), (x1, y1) = seg[1], seg[2]
        f = lambda t: (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        dx = lambda t: (x1 - x0)
        ds = lambda t: mp.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2)
        a, b = 0, 1
    else:
        (cx, cy), r, a, b = seg[1], seg[2], seg[3], seg[4]
        f = lambda t: (cx + r * mp.cos(t), cy + r * mp.sin(t))
        dx = lambda t: -r * mp.sin(t)
        ds = lambda t: r if b >= a else -r  # signed so that the quad over [a,b] stays positive
    i_rho = mp.quad(lambda t: -f(t)[1] ** 2 / 2 * dx(t), [a, b])
    i_xrho = mp.quad(lambda t: -f(t)[0] * f(t)[1] ** 2 / 2 * dx(t), [a, b])
    l_rho = mp.quad(lambda t: f(t)[1] * ds(t), [a, b])
    return i_rho, i_xrho, l_rho


def groove_profile(R, c, rf, left_rim=None, right_rim=None, left_floor=None, right_floor=None):
    """Boundary of the profile, counter-clockwise, as lines and arcs.

    rim spec: None | ("fillet", r) | ("chamfer_chord", d) | ("chamfer_arc", d) | ("chamfer_ball", r)
    floor spec: None | ("fillet", r)
    """
    R, c, rf = mp.mpf(R), mp.mpf(c), mp.mpf(rf)
    rho0 = mp.sqrt(R ** 2 - c ** 2)
    phi0 = mp.atan2(rho0, c)  # angle of the right rim corner on the sphere
    segs = []

    # ---- right rim (wall x = c, material x >= c) ----
    def rim(spec):
        """Return (sphere angle where the sphere arc stops, list of segments to the wall, wall point)."""
        if spec is None:
            return phi0, [], (c, rho0)
        kind, v = spec[0], mp.mpf(spec[1])
        if kind == "fillet" or kind == "chamfer_ball":
            r = v
            xc, rc = c + r, mp.sqrt((R - r) ** 2 - (c + r) ** 2)
            ts = (xc * R / (R - r), rc * R / (R - r))
            phis = mp.atan2(ts[1], ts[0])
            tw = (c, rc)
            if kind == "fillet":
                a0 = mp.atan2(rc, xc)
                return phis, [_arc((xc, rc), r, a0, mp.pi)], tw
            return phis, [_line(ts, tw)], tw
        if kind == "chamfer_chord":
            dphi = 2 * mp.asin(v / (2 * R))
        elif kind == "chamfer_arc":
            dphi = v / R
        else:
            raise ValueError(kind)
        ps_ang = phi0 - dphi
        ps = (R * mp.cos(ps_ang), R * mp.sin(ps_ang))
        pw = (c, rho0 - v)
        return ps_ang, [_line(ps, pw)], pw

    phi_r, rim_r, wall_top_r = rim(right_rim)
    segs.append(_arc((0, 0), R, 0, phi_r))
    segs += rim_r
    # right wall down
    if right_floor:
        r = mp.mpf(right_floor[1])
        segs.append(_line(wall_top_r, (c, rf + r)))
        segs.append(_arc((c - r, rf + r), r, 0, -mp.pi / 2))
        floor_r = (c - r, rf)
    else:
        segs.append(_line(wall_top_r, (c, rf)))
        floor_r = (c, rf)
    # floor
    if left_floor:
        r = mp.mpf(left_floor[1])
        floor_l = (-c + r, rf)
        segs.append(_line(floor_r, floor_l))
        segs.append(_arc((-c + r, rf + r), r, -mp.pi / 2, -mp.pi))
        wall_bot_l = (-c, rf + r)
    else:
        floor_l = (-c, rf)
        segs.append(_line(floor_r, floor_l))
        wall_bot_l = (-c, rf)
    # left rim by mirror of the right construction
    phi_l, rim_l, wall_top_l = rim(left_rim)
    wall_top_l = (-wall_top_l[0], wall_top_l[1])
    segs.append(_line(wall_bot_l, wall_top_l))
    for s in reversed(rim_l):
        if s[0] == "L":
            (x0, y0), (x1, y1) = s[1], s[2]
            segs.append(_line((-x1, y1), (-x0, y0)))
        else:
            (cx, cy), r, a0, a1 = s[1], s[2], s[3], s[4]
            segs.append(_arc((-cx, cy), r, mp.pi - a1, mp.pi - a0))
    segs.append(_arc((0, 0), R, mp.pi - phi_l, mp.pi))
    return segs


def groove_values(R, c, rf, scale=1, **blends):
    segs = groove_profile(R, c, rf, **blends)
    i_rho = i_xrho = l_rho = mp.mpf(0)
    for s in segs:
        a, b, l = _seg_integrals(s)
        i_rho += a
        i_xrho += b
        l_rho += l
    s = mp.mpf(scale)
    return {
        "volume": float(2 * mp.pi * i_rho * s ** 3),
        "area": float(2 * mp.pi * l_rho * s ** 2),
        "cx": float(i_xrho / i_rho * s),
        "cy": 0.0,
        "cz": 0.0,
    }


def rounded_box(a, b, c, r):
    a, b, c, r = map(mp.mpf, (a, b, c, r))
    A, B, C = a - 2 * r, b - 2 * r, c - 2 * r
    v = A * B * C + 2 * r * (A * B + B * C + A * C) + mp.pi * r ** 2 * (A + B + C) + 4 * mp.pi * r ** 3 / 3
    s = 2 * (A * B + B * C + A * C) + 2 * mp.pi * r * (A + B + C) + 4 * mp.pi * r ** 2
    return v, s


def hollow_rounded_box(a, b, c, r, t):
    vo, so = rounded_box(a, b, c, r)
    vi, si = rounded_box(a - 2 * t, b - 2 * t, c - 2 * t, r - t)
    return {"volume": float(vo - vi), "area": float(so + si), "cx": 0.0, "cy": 0.0, "cz": 0.0}


def references():
    R, c, rf = 20, 4, 12
    out = {}
    out["G1_groove"] = groove_values(R, c, rf)
    out["G2_groove_floor_fillets"] = groove_values(R, c, rf, left_floor=("fillet", 1.5), right_floor=("fillet", 1.5))
    out["G3_groove_rim_fillets"] = groove_values(R, c, rf, left_rim=("fillet", 2), right_rim=("fillet", 2))
    for k in ("chamfer_chord", "chamfer_arc", "chamfer_ball"):
        v = 1.5
        out["G4_groove_rim_chamfers|" + k] = groove_values(R, c, rf, left_rim=(k, v), right_rim=(k, v))
    for k in ("chamfer_chord", "chamfer_arc", "chamfer_ball"):
        out["G5_groove_mixed|" + k] = groove_values(
            R, c, rf, left_rim=("fillet", 2), right_rim=(k, 1.5),
            left_floor=("fillet", 1.5), right_floor=("fillet", 1.5))
    # G6 = G5 with the groove turned against the sphere's seam and poles: same values
    for k in ("chamfer_chord", "chamfer_arc", "chamfer_ball"):
        out["G6_groove_mixed_rotated|" + k] = out["G5_groove_mixed|" + k]
    out["G7_groove_floor_fillet_r_eq_c"] = groove_values(R, c, rf, left_floor=("fillet", 4), right_floor=("fillet", 4))
    out["G8_groove_floor_fillet_r_c_minus"] = groove_values(R, c, rf, left_floor=("fillet", 3.999), right_floor=("fillet", 3.999))
    for k in ("chamfer_chord", "chamfer_arc", "chamfer_ball"):
        out["W1_watch_scale_G5|" + k] = groove_values(
            R, c, rf, scale=0.01, left_rim=("fillet", 2), right_rim=(k, 1.5),
            left_floor=("fillet", 1.5), right_floor=("fillet", 1.5))
    for k in ("chamfer_chord", "chamfer_arc", "chamfer_ball"):
        out["W2_watch_scale_G6|" + k] = out["W1_watch_scale_G5|" + k]
    v, s = rounded_box(40, 30, 20, 3)
    out["B1_box_all_edges_r3"] = {"volume": float(v), "area": float(s), "cx": 0.0, "cy": 0.0, "cz": 0.0}
    out["B2_box_all_edges_r3_hollow_t1.5"] = hollow_rounded_box(40, 30, 20, 3, 1.5)
    out["T1_plate_tangent_hole"] = {
        "volume": float(100 * 60 * 5 - mp.pi * 20 ** 2 * 5),
        "area": float(2 * (100 * 60 - mp.pi * 400) + 2 * (100 + 60) * 5 + 2 * mp.pi * 20 * 5),
        "cx": float(-(mp.pi * 400 * 5 * 30) / (100 * 60 * 5 - mp.pi * 400 * 5)), "cy": 0.0, "cz": 0.0, "bodies": 1}
    return out


if __name__ == "__main__":
    ref = references()
    # sanity: plain groove against its own closed form
    R, c, rf = 20, 4, 12
    v_closed = 4 * mp.pi * R ** 3 / 3 - mp.pi * (2 * c * (R ** 2 - rf ** 2) - 2 * mp.mpf(c) ** 3 / 3)
    assert abs(ref["G1_groove"]["volume"] - float(v_closed)) < 1e-9, (ref["G1_groove"]["volume"], float(v_closed))
    json.dump(ref, open("refs.json", "w"), indent=1)
    for k, v in ref.items():
        print(f"{k:45s} V={v['volume']:.9f} A={v['area']:.9f} cx={v['cx']}")
