"""Assembly jig: end holders that fit over the ends of the 4 cells and keep them at the case's exact spacing
while the series links are soldered or spot-welded. Print TWO (one per end).

Same shape as the common cell holders: 4 merged pockets open on one side, a lip on the other that the cell
ends rest on, and a full-length slot through the lip (open through both end walls) that exposes the tabs and
the links. The slot also runs up through the webs between the pockets (stopping at the end walls, so it stays
one piece): the links cross there, and this way the holders still pull straight off the ends afterwards.

  jig_end_holder.stl   lip side on the bed (pockets open upward), no supports
Run: python cad/jig.py -> cad/out/jig_end_holder.stl (+ .step), cad/out/jig.png
"""
import os
import cadquery as cq
import case as C

JIG_H = 20.0                                   # overall height (along the cells)
LIP_T = 2.0                                    # lip the cell ends rest on
POCKET_D = C.CELL_D + 0.4                      # 0.2 mm per side: snug, so the spacing is accurate
WALL = 2.4
TAB_ACROSS = 8.0                               # tab width across the row (the tabs are 20 x 8 x 2)
SLOT_W = TAB_ACROSS + 4.0                      # tabs + 12 AWG links pass with 2 mm a side
ENTRY_CHAMFER = 0.8                            # lead-in round the top of each pocket
X_END = C.cell_x[-1] + POCKET_D / 2 + WALL
OUT_L, OUT_W = 2 * X_END, POCKET_D + 2 * WALL


def make_holder():
    """Print orientation: lip on the bed at z = 0, pockets open at z = JIG_H. Cells along Z, row along X."""
    body = cq.Workplane("XY").sketch().rect(OUT_L, OUT_W).vertices().fillet(WALL + 1.0).finalize().extrude(JIG_H)
    body = body.faces("<Z").edges().chamfer(0.6)                       # bed edge: no elephant's foot
    for x in C.cell_x:
        pocket = cq.Workplane("XY").circle(POCKET_D / 2).extrude(JIG_H).translate((x, 0, LIP_T))
        entry = cq.Workplane("XY").add(cq.Solid.makeCone(POCKET_D / 2, POCKET_D / 2 + ENTRY_CHAMFER, ENTRY_CHAMFER,
                                                         cq.Vector(x, 0, JIG_H - ENTRY_CHAMFER), cq.Vector(0, 0, 1)))
        body = body.cut(pocket).cut(entry)
    # slot through the lip AND up through the webs between the pockets (where the links cross), stopping at the
    # end walls so the holder stays one piece: links and tabs pass through it when it pulls off the pack
    slot = cq.Workplane("XY").box(2 * (X_END - WALL), SLOT_W, JIG_H + 1, centered=(True, True, False)).translate((0, 0, -0.5))
    return body.cut(slot).clean()


def cusp_min():
    """Narrowest point of the cusps between neighbouring pockets: at the slot edge (the slot removes the
    centre-line web, so no thin web is left)."""
    r, y = POCKET_D / 2, SLOT_W / 2
    return C.PITCH - 2 * (r * r - y * y) ** 0.5


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    for f in ("jig_cradle", "jig_cap"):                                # earlier two-piece version, replaced
        for ext in (".stl", ".step"):
            p = os.path.join(out, f + ext)
            if os.path.exists(p):
                os.remove(p)
    h = make_holder()
    cells = [cq.Workplane("XY").circle(C.CELL_D / 2).extrude(60).translate((x, 0, LIP_T)) for x in C.cell_x]
    tabs = [cq.Workplane("XY").box(C.TAB_W, TAB_ACROSS, C.TAB_T, centered=(True, True, False)).translate((x, 0, LIP_T - C.TAB_T))
            for x in C.cell_x]
    links = [cq.Workplane("YZ").center(0, LIP_T - C.TAB_T - 2.25).circle(2.25).extrude(C.cell_x[i + 1] - C.cell_x[i])
             .translate((C.cell_x[i], 0, 0)) for i in range(3)]
    vol = lambda a, b: a.intersect(b).val().Volume()
    # pulling the holder off: sweep its solid along -Z past the tabs + links (they must all lie in the slot)
    swept = h.union(h.translate((0, 0, -10))).union(h.translate((0, 0, -5)))
    print(f"holder {OUT_L:.1f} x {OUT_W:.1f} x {JIG_H:.0f} mm; pockets {POCKET_D:.1f} mm for {C.CELL_D} mm cells at pitch "
          f"{C.PITCH} (the case's); {JIG_H - LIP_T:.0f} mm of each cell inside; cusps between pockets {cusp_min():.1f} mm at "
          f"their thinnest (slot edge), no web on the centre line; slot {SLOT_W:.0f} mm, lip {(POCKET_D - SLOT_W) / 2:.1f} mm each side under the cell ends")
    print(f"interference cells vs holder {sum(vol(c, h) for c in cells):.3f}, tabs {sum(vol(t, h) for t in tabs):.3f}, "
          f"links {sum(vol(l, h) for l in links):.3f} mm^3; holder pulled 10 mm off the end vs tabs+links "
          f"{sum(vol(t, swept) for t in tabs + links):.3f} mm^3 (0 = comes off after soldering)")
    cq.exporters.export(h, os.path.join(out, "jig_end_holder.stl"), tolerance=0.05, angularTolerance=0.1)
    cq.exporters.export(h, os.path.join(out, "jig_end_holder.step"))
    bb = h.val().BoundingBox()
    print(f"jig_end_holder {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm  valid={h.val().isValid()}  solids={len(h.solids().vals())}")

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import render as R
    fig = plt.figure(figsize=(16, 6), dpi=110)
    for k, (el, az, ttl, shapes) in enumerate((
            (35, -60, "pocket side (print with this side UP)", [(h, "#3d7fd6")]),
            (-35, -60, "lip side with the slot", [(h, "#3d7fd6")]),
            (25, -50, "on the cells: tabs + links exposed in the slot",
             [(h.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, 60)), "#3d7fd6")]
             + [(c.translate((0, 0, -LIP_T)).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, 60 - LIP_T)), "#5b8cc0") for c in cells]))):
        ax = fig.add_subplot(1, 3, k + 1, projection="3d")
        for s, col in shapes:
            R.draw(ax, s, col)
        lim = ((-80, 80), (-40, 40), (-5, 25)) if k < 2 else ((-80, 80), (-40, 40), (-5, 65))
        R.finish(ax, lim, elev=el, azim=az); ax.set_title(ttl)
    plt.suptitle(f"cell end holder ×2: {OUT_L:.1f} × {OUT_W:.1f} × {JIG_H:.0f} mm, pitch {C.PITCH} mm (same as the case)")
    plt.tight_layout(); plt.savefig(os.path.join(out, "jig.png"))
