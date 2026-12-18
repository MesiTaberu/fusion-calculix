"""Local verification specimens (N, mm, s, tonne)."""

import numpy as np


def springs(name, start, pairs, dof, stiffness):
    return [
        f"*ELEMENT,TYPE=SPRING2,ELSET={name}",
        *(f"{start+i},{a},{b}" for i, (a, b) in enumerate(pairs)),
        f"*SPRING,ELSET={name}",
        f"{dof},{dof}",
        f"{float(stiffness)}",
    ]


def solid(name, e, density):
    return [
        f"*MATERIAL,NAME={name}",
        "*ELASTIC",
        f"{float(e)},0.3",
        "*DENSITY",
        str(density),
        f"*SOLID SECTION,ELSET={name},MATERIAL={name}",
    ]


def coupon(mu=0, gap=0, preload=200, nonlinear=True, contact=True):
    """A 100 mm² patch. Distributed fastener stiffness, no bond."""
    if not contact and mu:
        raise ValueError("friction requires surface contact")
    lines = ["*NODE,NSET=ALLN"]
    for z in [0, 16, 16 + gap, 22 + gap]:
        for x, y in [(0, 0), (10, 0), (10, 10), (0, 10)]:
            lines.append(f"{len(lines)},{x},{y},{z}")
    lines += [
        "*ELEMENT,TYPE=C3D8,ELSET=WOOD",
        "1,1,2,3,4,5,6,7,8",
        "*ELEMENT,TYPE=C3D8,ELSET=STEEL",
        "2,9,10,11,12,13,14,15,16",
    ]
    lines += solid("WOOD", 9070, 5.95e-10) + solid("STEEL", 205000, 7.85e-9)
    pairs = [(i, i + 4) for i in range(5, 9)]
    lines += springs("SX", 3, pairs, 1, 250) + springs("SZ", 7, pairs, 3, 500)
    if not contact:
        # Positive U(wood) - U(steel) closes the joint.
        lines = lines[:-3] + [
            "*SPRING,ELSET=SZ,NONLINEAR",
            "3,3",
            "-500.,-1.",
            f"{500*gap},{float(gap)}",
            f"{500*gap+1000},{gap+1}",
        ]
    if contact:
        lines += [
            "*SURFACE,NAME=LOW",
            "1,S2",
            "*SURFACE,NAME=HIGH",
            "2,S1",
            "*SURFACE INTERACTION,NAME=PAIR",
            "*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR",
            "20.",
        ]
        if mu:
            lines += ["*FRICTION", f"{mu},2."]
        lines += ["*CONTACT PAIR,INTERACTION=PAIR,TYPE=SURFACE TO SURFACE", "HIGH,LOW"]
    lines += ["*BOUNDARY", "ALLN,2,2", *(f"{i},1,3" for i in range(1, 5))]
    for step in range(4):
        lines += [
            "*STEP" + (",NLGEOM" if nonlinear else ""),
            "*STATIC",
            "0.5,1.,0.000001,1." if contact else "0.37,1.,0.000001,1.",
            "*CLOAD,OP=NEW",
        ]
        for i in range(13, 17):
            lines += [f"{i},3,{-preload/4}", f"{i},1,{10. if step==2 else 0.}"]
        if step == 1:
            lines += [
                "*DLOAD",
                "WOOD,GRAV,9810.,0.,0.,-1.",
                "STEEL,GRAV,9810.,0.,0.,-1.",
            ]
        lines += [
            "*NODE PRINT,NSET=ALLN,FREQUENCY=100000",
            "U,RF",
            "*NODE FILE",
            "U",
            "*END STEP",
        ]
    return "\n".join(lines) + "\n"


def screw(mode, divisions=16, dz=0.25):
    """Single steel screw rooted in distributed equivalent wood supports."""
    if mode not in ("J2", "J3", "J4"):
        raise ValueError(mode)
    beam = mode == "J2"
    nd, el, support = [], [], []
    prev = None
    for z in np.linspace(0, 22, round(22 / dz) + 1):
        center = len(nd) + 1
        nd.append((0.0, 0.0, z))
        if beam:
            ring = [center]
            if prev:
                el.append([prev[0], center])
        else:
            ring = []
            for i in range(divisions):
                theta = 2 * np.pi * i / divisions
                radius = 2.5 + max(0, z - 19.5)
                if mode == "J4" and z < 16:
                    phase = (z / 2.3 - i / divisions) % 1
                    radius = 1.575 + 0.925 * (1 - abs(2 * phase - 1))
                ring.append(len(nd) + 1)
                nd.append((radius * np.cos(theta), radius * np.sin(theta), z))
            if prev:
                for i in range(divisions):
                    a, b, c = last, *sorted((prev[i], prev[i - 1]))
                    j, k, l = center, *sorted((ring[i], ring[i - 1]))
                    el.extend([[a, b, c, l], [a, b, l, k], [a, j, k, l]])
        if z <= 16:
            support.extend(ring)
        prev = ring
        last = center
    if not beam:
        tets = np.array(el)
        verts = np.array(nd)[tets - 1]
        det = np.linalg.det(verts[:, 1:] - verts[:, :1])
        if min(abs(det)) < 1.0e-9:
            raise ValueError("collapsed tetrahedron")
        tets[det < 0] = tets[det < 0][:, [1, 0, 2, 3]]
        el = tets.tolist()
    pairs = [(i, len(nd) + k + 1) for k, i in enumerate(support)]
    nd.extend([nd[i - 1] for i in support])
    et = "B31" if beam else "C3D4"
    lines = [
        "*NODE",
        *(f"{i},{x:.8f},{y:.8f},{z:.8f}" for i, (x, y, z) in enumerate(nd, 1)),
        f"*ELEMENT,TYPE={et},ELSET=S",
        *(",".join(map(str, [i, *row])) for i, row in enumerate(el, 1)),
        "*MATERIAL,NAME=METAL",
        "*ELASTIC",
        "205000.,0.3",
    ]
    if beam:
        lines += [
            "*BEAM SECTION,ELSET=S,MATERIAL=METAL,SECTION=RECT",
            "4.43113463,4.43113463",
            "1.,0.,0.",
        ]
    else:
        lines += ["*SOLID SECTION,ELSET=S,MATERIAL=METAL"]
    for i, k in enumerate([1000, 1000, 2000]):
        lines += springs(
            "S" + str(i), len(el) + 1 + i * len(pairs), pairs, i + 1, k / len(pairs)
        )
    lines += [
        "*NSET,NSET=BASE,GENERATE",
        f"{pairs[0][1]},{pairs[-1][1]},1",
        "*NSET,NSET=HEAD",
        *(str(i) for i in ring),
        "*BOUNDARY",
        "BASE,1,3",
    ]
    if beam:
        lines += ["1,6,6"]
    lines += [
        "*STEP",
        "*STATIC",
        "*CLOAD",
        f"HEAD,1,{40/len(ring)}",
        f"HEAD,3,{60/len(ring)}",
        "*NODE PRINT,NSET=HEAD",
        "U",
        "*NODE PRINT,NSET=BASE",
        "RF",
        "*NODE FILE",
        "U",
        "*END STEP",
    ]
    return "\n".join(lines) + "\n", np.array([nd[i - 1] for i in support]), len(el)


def clearances(angle, radius, t, length, stations, tol=0.2):
    """Worst-side ligament estimates under independent +/-tol hole location errors."""
    half = np.radians(angle / 2)
    tangent = radius / np.tan(half)
    return dict(
        angle_deg=angle,
        t_mm=t,
        leg_mm=length,
        R_mm=radius,
        same_leg_head_clear_mm=min(np.diff(stations)) - 10 - 2 * tol,
        opposed_head_envelope_mm=2 * (min(stations) - tol) * np.sin(half) - 10,
        bend_ligament_mm=min(stations) - tangent - 5 - tol,
        end_ligament_mm=length - max(stations) - 5 - tol,
        width_ligament_mm=15 - 5 - tol,
        radial_fit_mm=(5.5 - 5) / 2 - tol,
        steel_below_sink_mm=t - 2.25,
        wood_below_pilot_mm=30 - t - 16,
        wood_below_25mm_flush_screw_mm=30 - 25,
    )


def bracket(path, angle, radius, t, length, stations):
    """Local OCC detail. Origin = virtual inner vertex, width along z."""
    import gmsh

    a = np.radians(angle)
    s, c = np.sin(a), np.cos(a)
    tangent = radius / np.tan(a / 2)
    axes = [
        (np.array([1.0, 0.0]), np.array([0.0, -1.0])),
        (np.array([c, s]), np.array([-s, c])),
    ]
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("joint")
        occ = gmsh.model.occ

        def point(p):
            return occ.addPoint(*p, 0)

        center = point([tangent, radius])
        nodes = []
        for u, v in axes:
            nodes.append(
                [
                    point(x * u + y * v)
                    for x, y in [(tangent, 0), (length, 0), (length, t), (tangent, t)]
                ]
            )
        left, right = nodes
        edges = [occ.addLine(i, j) for i, j in zip(left, left[1:])]
        edges.append(occ.addCircleArc(left[-1], center, right[-1]))
        edges.extend(
            occ.addLine(j, i) for i, j in reversed(list(zip(right, right[1:])))
        )
        edges.append(occ.addCircleArc(right[0], center, left[0]))
        tag = occ.addPlaneSurface([occ.addCurveLoop(edges)])
        plate = [x for x in occ.extrude([(2, tag)], 0, 0, 30) if x[0] == 3]
        wood = []
        for u, v in axes:
            frame = [
                point(x * u + y * v)
                for x, y in [(tangent, t), (length, t), (length, 30), (tangent, 30)]
            ]
            loop = occ.addCurveLoop(
                [occ.addLine(i, j) for i, j in zip(frame, frame[1:] + frame[:1])]
            )
            face = occ.addPlaneSurface([loop])
            block = [x for x in occ.extrude([(2, face)], 0, 0, 30) if x[0] == 3]
            for x in stations:
                p = x * u
                bore = occ.addCylinder(*(p - v), 15, *((t + 2) * v), 0, 2.75)
                cone = occ.addCone(*p, 15, *(2.25 * v), 0, 5, 2.75)
                pilot = occ.addCylinder(*(p + t * v), 15, *(16 * v), 0, 1.6)
                for tool in [bore, cone]:
                    plate = occ.cut(plate, [(3, tool)])[0]
                block = occ.cut(block, [(3, pilot)])[0]
            wood.extend(block)
        occ.synchronize()
        if len(plate) != 1 or len(wood) != 2:
            raise ValueError("invalid OCC solids")
        volume = occ.getMass(*plate[0])
        gmsh.write(str(path))
        return volume
    finally:
        gmsh.finalize()
