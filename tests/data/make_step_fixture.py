"""Writes ``inch_box.step``: a 1 x 2 x 0.5 inch box as an AP214 STEP file
with INCH length units, produced by this script and not by OCCT, so the
reader is tested on a file from a foreign writer. Run it to regenerate the
fixture (``python tests/data/make_step_fixture.py``)."""

from __future__ import annotations

from pathlib import Path

SIZE = (1.0, 2.0, 0.5)  # inches


def build(size=SIZE) -> str:
    sx, sy, sz = size
    ents: list[str] = []

    def add(text: str) -> int:
        ents.append(text)
        return len(ents)

    # geometry helpers
    def point(x, y, z):
        return add(f"CARTESIAN_POINT('',({x:.6f},{y:.6f},{z:.6f}))")

    def direction(x, y, z):
        return add(f"DIRECTION('',({x:.1f},{y:.1f},{z:.1f}))")

    corners = [(x, y, z) for z in (0.0, sz) for y in (0.0, sy) for x in (0.0, sx)]
    # index: bit0 = x, bit1 = y, bit2 = z
    pts = [point(*c) for c in corners]
    vertices = [add(f"VERTEX_POINT('',#{p})") for p in pts]

    edge_defs = []
    for a in range(8):
        for bit in (1, 2, 4):
            b = a | bit
            if b != a and a < b and (a, b) not in edge_defs:
                edge_defs.append((a, b))
    edges: dict[tuple[int, int], int] = {}
    for a, b in edge_defs:
        ca, cb = corners[a], corners[b]
        d = tuple(cb[i] - ca[i] for i in range(3))
        length = sum(abs(c) for c in d)
        dir_id = direction(*(c / length for c in d))
        vec = add(f"VECTOR('',#{dir_id},{length:.6f})")
        line = add(f"LINE('',#{pts[a]},#{vec})")
        edges[(a, b)] = add(f"EDGE_CURVE('',#{vertices[a]},#{vertices[b]},#{line},.T.)")

    def oriented(a, b):
        if (a, b) in edges:
            return add(f"ORIENTED_EDGE('',*,*,#{edges[(a, b)]},.T.)")
        return add(f"ORIENTED_EDGE('',*,*,#{edges[(b, a)]},.F.)")

    # faces: corner loops counter-clockwise seen from outside, plane normal outward
    faces_spec = [
        ((0, 2, 3, 1), (0, 0, -1), (1, 0, 0)),  # bottom z=0
        ((4, 5, 7, 6), (0, 0, 1), (1, 0, 0)),  # top z=sz
        ((0, 1, 5, 4), (0, -1, 0), (1, 0, 0)),  # y=0
        ((2, 6, 7, 3), (0, 1, 0), (1, 0, 0)),  # y=sy
        ((0, 4, 6, 2), (-1, 0, 0), (0, 1, 0)),  # x=0
        ((1, 3, 7, 5), (1, 0, 0), (0, 1, 0)),  # x=sx
    ]
    face_ids = []
    for loop, normal, ref in faces_spec:
        oe = [oriented(loop[i], loop[(i + 1) % 4]) for i in range(4)]
        edge_loop = add("EDGE_LOOP('',(" + ",".join(f"#{e}" for e in oe) + "))")
        bound = add(f"FACE_OUTER_BOUND('',#{edge_loop},.T.)")
        origin = pts[loop[0]]
        axis = add(f"AXIS2_PLACEMENT_3D('',#{origin},#{direction(*normal)},#{direction(*ref)})")
        plane = add(f"PLANE('',#{axis})")
        face_ids.append(add(f"ADVANCED_FACE('',(#{bound}),#{plane},.T.)"))
    shell = add("CLOSED_SHELL('',(" + ",".join(f"#{f}" for f in face_ids) + "))")
    solid = add(f"MANIFOLD_SOLID_BREP('inch_box',#{shell})")

    origin = point(0, 0, 0)
    world = add(f"AXIS2_PLACEMENT_3D('',#{origin},#{direction(0, 0, 1)},#{direction(1, 0, 0)})")
    # units: inch = 25.4 mm
    mm = add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    inch_measure = add(f"LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(25.4),#{mm})")
    inch = add(f"(CONVERSION_BASED_UNIT('INCH',#{inch_measure})LENGTH_UNIT()NAMED_UNIT(#{add('DIMENSIONAL_EXPONENTS(1.,0.,0.,0.,0.,0.,0.)')}))")
    rad = add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    sr = add("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    uncertainty = add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),#{inch},'distance_accuracy_value','')")
    context = add(
        f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{uncertainty}))"
        f"GLOBAL_UNIT_ASSIGNED_CONTEXT((#{inch},#{rad},#{sr}))REPRESENTATION_CONTEXT('','3D'))"
    )
    shape_rep = add(f"ADVANCED_BREP_SHAPE_REPRESENTATION('inch_box',(#{world},#{solid}),#{context})")
    app = add("APPLICATION_CONTEXT('automotive design')")
    add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#{app})")
    pc = add(f"PRODUCT_CONTEXT('',#{app},'mechanical')")
    product = add(f"PRODUCT('inch_box','inch_box','',(#{pc}))")
    pdf_ctx = add(f"PRODUCT_DEFINITION_CONTEXT('part definition',#{app},'design')")
    pdf = add(f"PRODUCT_DEFINITION_FORMATION('','',#{product})")
    pd = add(f"PRODUCT_DEFINITION('design','',#{pdf},#{pdf_ctx})")
    pds = add(f"PRODUCT_DEFINITION_SHAPE('','',#{pd})")
    add(f"SHAPE_DEFINITION_REPRESENTATION(#{pds},#{shape_rep})")
    add(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part','',(#{product}))")

    header = (
        "ISO-10303-21;\nHEADER;\n"
        "FILE_DESCRIPTION(('JJ CAD test fixture: 1 x 2 x 0.5 inch box'),'2;1');\n"
        "FILE_NAME('inch_box.step','2026-10-11T00:00:00',('tests/data/make_step_fixture.py'),(''),'hand written','JJ CAD tests','');\n"
        "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\n"
        "ENDSEC;\nDATA;\n"
    )
    body = "".join(f"#{i}={text};\n" for i, text in enumerate(ents, start=1))
    return header + body + "ENDSEC;\nEND-ISO-10303-21;\n"


if __name__ == "__main__":
    target = Path(__file__).with_name("inch_box.step")
    target.write_text(build(), newline="\n")
    print(f"wrote {target}")
