"""Build one challenge part on one kernel and print its measurements as JSON.

usage: python run.py <occt|usdbrep|smlibpy> <case>
"""
import json
import math
import sys
import time
import traceback

from kernels import ADAPTERS, _rot_matrix

R, C, RF = 20.0, 4.0, 12.0          # groove: sphere R, half-width c, floor radius rf
PL, PZ = 8.0, 12.0                  # pocket: half-length between arc centres, floor height
ROT_AXIS, ROT_ANG = (1.0, 2.0, 0.5), 37.0


def near(a, b, tol):
    return abs(a - b) <= tol


def groove_part(K, k=1.0, rot=None):
    sph = K.sphere(R * k)
    ring = K.cut(K.cyl_x(25 * k, -C * k, C * k), K.cyl_x(RF * k, -(C + 1) * k, (C + 1) * k))
    if rot:
        ring = K.rotate(ring, *rot)
    return K.cut(sph, ring)


def groove_edges(K, body, kind, side=0, k=1.0, rot=None):
    """kind 'rim' (wall meets sphere) or 'floor' (wall meets floor); side -1 / +1 / 0 = both."""
    Mt = None
    if rot:
        M = _rot_matrix(*rot)
        Mt = [[M[j][i] for j in range(3)] for i in range(3)]
    rho_t = math.sqrt(R * R - C * C) if kind == "rim" else RF
    tol = 1e-4 * k * 20
    out = []
    for e, pts in K.edge_samples(body):
        ok = True
        for p in pts:
            if Mt:
                p = tuple(sum(Mt[i][j] * p[j] for j in range(3)) for i in range(3))
            x, rho = p[0], math.hypot(p[1], p[2])
            if not (near(abs(x), C * k, tol) and near(rho, rho_t * k, tol)):
                ok = False
                break
            if side and x * side < 0:
                ok = False
                break
        if ok:
            out.append(e)
    return out


def pocket_part(K, sphere_rot=None):
    sph = K.sphere(R)
    if sphere_rot:
        sph = K.rotate(sph, *sphere_rot)
    return K.cut(sph, K.stadium(C, PL, PZ, R + 1))


def pocket_edges(K, body, kind):
    out = []
    for e, pts in K.edge_samples(body):
        ok = True
        for x, y, z in pts:
            d = math.hypot(x, max(abs(y) - PL, 0.0))
            if not near(d, C, 2e-3):
                ok = False
                break
            if kind == "floor" and not near(z, PZ, 2e-3):
                ok = False
                break
            if kind == "rim" and not (near(math.sqrt(x * x + y * y + z * z), R, 2e-3) and z > PZ + 1e-3):
                ok = False
                break
        if ok:
            out.append(e)
    return out


def case(K, name):
    """Return (body, notes)."""
    notes = {}
    if name.startswith("G") or name.startswith("W"):
        k = 0.01 if name.startswith("W") else 1.0
        rot = (ROT_AXIS, ROT_ANG) if name.startswith(("G6", "W2")) else None
        b = groove_part(K, k, rot)
        if name == "G1_groove":
            return b, notes
        if name in ("G2_groove_floor_fillets", "G7_groove_floor_fillet_r_eq_c", "G8_groove_floor_fillet_r_c_minus"):
            r = {"G2": 1.5, "G7": 4.0, "G8": 3.999}[name[:2]]
            es = groove_edges(K, b, "floor", 0, k, rot)
            notes["edges_selected"] = len(es)
            return K.fillet(b, es, r * k), notes
        if name == "G3_groove_rim_fillets":
            es = groove_edges(K, b, "rim", 0, k, rot)
            notes["edges_selected"] = len(es)
            return K.fillet(b, es, 2 * k), notes
        if name == "G4_groove_rim_chamfers":
            es = groove_edges(K, b, "rim", 0, k, rot)
            notes["edges_selected"] = len(es)
            return K.chamfer(b, es, 1.5 * k), notes
        if name in ("G5_groove_mixed", "G6_groove_mixed_rotated", "W1_watch_scale_G5", "W2_watch_scale_G6"):
            es = groove_edges(K, b, "floor", 0, k, rot)
            notes["floor_edges"] = len(es)
            b = K.fillet(b, es, 1.5 * k)
            es = groove_edges(K, b, "rim", -1, k, rot)
            notes["left_rim_edges"] = len(es)
            b = K.fillet(b, es, 2 * k)
            es = groove_edges(K, b, "rim", +1, k, rot)
            notes["right_rim_edges"] = len(es)
            return K.chamfer(b, es, 1.5 * k), notes
    if name.startswith("P"):
        srot = ((1.0, 0.0, 0.0), 90.0) if name == "P5_pocket_fillets_sphere_turned" else None
        b = pocket_part(K, srot)
        if name == "P0_pocket":
            return b, notes
        if name == "P3_pocket_ball_end_r_eq_c":
            es = pocket_edges(K, b, "floor")
            notes["floor_edges"] = len(es)
            return K.fillet(b, es, C), notes
        es = pocket_edges(K, b, "floor")
        notes["floor_edges"] = len(es)
        b = K.fillet(b, es, 1.5)
        es = pocket_edges(K, b, "rim")
        notes["rim_edges"] = len(es)
        if name == "P2_pocket_floor_fillet_rim_chamfer":
            return K.chamfer(b, es, 1.0), notes
        b = K.fillet(b, es, 1.0)
        if name == "P4_pocket_fillets_shelled":
            return K.shell_closed(b, 1.5), notes
        return b, notes   # P1 and P5
    if name.startswith("B"):
        b = K.box(40, 30, 20)
        es = [e for e, _ in K.edge_samples(b)]
        b = K.fillet(b, es, 3.0)
        if name == "B2_box_all_edges_r3_hollow_t1.5":
            b = K.shell_closed(b, 1.5)
        return b, notes
    if name == "T1_plate_tangent_hole":
        return K.cut(K.box(100, 60, 5), K.cyl_z(20, -3, 3, x=30.0, y=0.0)), notes
    raise KeyError(name)


CASES = ["G1_groove", "G2_groove_floor_fillets", "G3_groove_rim_fillets", "G4_groove_rim_chamfers",
         "G5_groove_mixed", "G6_groove_mixed_rotated", "G7_groove_floor_fillet_r_eq_c",
         "G8_groove_floor_fillet_r_c_minus", "W1_watch_scale_G5", "B1_box_all_edges_r3",
         "B2_box_all_edges_r3_hollow_t1.5", "T1_plate_tangent_hole", "P0_pocket",
         "P1_pocket_fillets", "P2_pocket_floor_fillet_rim_chamfer", "P3_pocket_ball_end_r_eq_c",
         "P4_pocket_fillets_shelled", "P5_pocket_fillets_sphere_turned", "W2_watch_scale_G6"]

if __name__ == "__main__":
    kname, cname = sys.argv[1], sys.argv[2]
    res = {"kernel": kname, "case": cname}
    t = time.time()
    try:
        K = ADAPTERS[kname]()
        body, notes = case(K, cname)
        res["build_s"] = round(time.time() - t, 3)
        res.update(notes)
        res.update(K.measure(body))
        res["status"] = "built"
    except Exception as ex:
        res["status"] = "failed"
        res["error"] = f"{type(ex).__name__}: {ex}"[:400]
        res["trace_tail"] = traceback.format_exc().splitlines()[-3:]
    res["total_s"] = round(time.time() - t, 3)
    print("JSON:" + json.dumps(res, default=str))
