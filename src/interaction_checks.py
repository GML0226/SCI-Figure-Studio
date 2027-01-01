"""Regression tests for selection, hatch clicks and group editing."""
from pathlib import Path
import numpy as np
from matplotlib.backend_bases import MouseEvent
from matplotlib.figure import Figure
from matplotlib.transforms import Bbox
from matplotlib.backends.backend_agg import FigureCanvasAgg

from core import (Document, identity, move_artist, visible_bounds, artist_bounds, marquee_keys,
                  selection_roots, move_selection, MIXED, batch_specs)


def run_interaction_checks(app, out):
    out = Path(out)
    results = []
    fig = Figure(figsize=(6.8, 3.8))
    ax = fig.add_axes([.12, .26, .80, .52])
    bars = list(ax.bar(range(4), [58, 69, 78, 85], width=.46,
                       color=["#73A8DF", "#E8C14D", "#B882D9", "#E44B32"],
                       edgecolor="#303030", linewidth=1.2))
    for bar, hatch in zip(bars, ["/", "\\", "..", "xx"]): bar.set_hatch(hatch)
    ax.set_ylim(50, 92)
    ax.set_xticks(range(4), ["A", "B", "C", "D"])
    ax.set_ylabel("Accuracy (%)")
    legend = ax.legend(bars[:2], ["Control", "Proposed"], title="Methods",
                       loc="lower left", bbox_to_anchor=(0, 1.03), ncols=2, fontsize=8)
    first = fig.text(.2, .07, "First note", fontsize=9, color="#112233")
    second = fig.text(.6, .07, "Second note", fontsize=15, color="#445566")
    app.doc = Document([fig], ["Hatch and selection regression"])
    app.box_mode.set(False); app.refresh_all()
    keys = [identity(b) for b in bars]

    # The former implementation collapsed width and multiplied height on 1px motion.
    for key in keys:
        patch = app.doc.lookup(key)
        before = artist_bounds(patch, fig).bounds
        geometry = (patch.get_x(), patch.get_y(), patch.get_width(), patch.get_height())
        for _ in range(40):
            move_artist(patch, fig, 1, -.5)
        after = artist_bounds(patch, fig).bounds
        assert np.allclose(after, np.array(before) + [40, -20, 0, 0], atol=1e-6)
        for _ in range(40): move_artist(patch, fig, -1, .5)
        assert np.allclose(artist_bounds(patch, fig).bounds, before, atol=1e-6)
        assert geometry == (patch.get_x(), patch.get_y(), patch.get_width(), patch.get_height())
    results.append("repeated 1px hatch-bar moves preserve dimensions and return exactly")
    app.canvas.draw()

    def event(kind, xy, key=None):
        return MouseEvent(kind, app.canvas, *xy, button=1, key=key)

    def send(kind, xy, key=None):
        app.canvas.callbacks.process(kind, event(kind, xy, key))

    # Actual Matplotlib callback wiring, not a replacement interaction implementation.
    for key in keys:
        patch = app.doc.lookup(key); box = visible_bounds(patch, fig)
        center = ((box.x0+box.x1)/2, (box.y0+box.y1)/2)
        before = artist_bounds(patch, fig).bounds
        history = len(app.doc.past)
        send("button_press_event", center)
        send("motion_notify_event", np.array(center)+[1, 1])
        send("button_release_event", np.array(center)+[1, 1])
        assert np.allclose(artist_bounds(app.doc.lookup(key), fig).bounds, before)
        assert app.doc.selected == [key] and len(app.doc.past) == history
    results.append("clicks on all hatch patterns with pointer jitter never mutate bars/history")

    bar = app.doc.lookup(keys[-1]); visible = visible_bounds(bar, fig)
    assert abs(visible.y0-ax.bbox.y0) < 1e-5
    assert artist_bounds(bar, fig).y0 < visible.y0
    app.choose([keys[-1]])
    widget = app.canvas._tkcanvas
    overlays = widget.find_withtag("selection_overlay")
    assert len(overlays) >= 6
    assert any(float(widget.itemcget(item, "width")) >= 2 for item in overlays)
    assert any(widget.itemcget(item, "fill") == "white" for item in overlays)
    results.append("bar highlight clips to visible plot and uses contrasting outline and handles")

    # Box encloses two bars, but must never select the enclosing axes/background.
    app.choose([]); app.box_mode.set(True)
    boxes = [visible_bounds(app.doc.lookup(key), fig) for key in keys[:2]]
    region = Bbox.union(boxes).padded(4)
    expected = set(keys[:2])
    assert set(marquee_keys(fig, region.extents)) == expected
    send("button_press_event", (region.x0, region.y0))
    send("motion_notify_event", (region.x1, region.y1))
    assert any(widget.itemcget(item, "stipple") == "gray25"
               for item in widget.find_withtag("selection_overlay") if widget.type(item) == "rectangle")
    send("button_release_event", (region.x1, region.y1))
    assert set(app.doc.selected) == expected and not app.doc.past
    results.append("marquee selects two complete visible bars without axes/background or undo step")

    text_keys = [identity(first), identity(second)]
    region = Bbox.union([visible_bounds(first, fig), visible_bounds(second, fig)]).padded(4)
    send("button_press_event", (region.x0, region.y0), "control")
    send("motion_notify_event", (region.x1, region.y1), "control")
    send("button_release_event", (region.x1, region.y1), "control")
    assert set(app.doc.selected) == expected | set(text_keys)
    group = list(app.doc.selected)
    send("button_press_event", (5, 5), "shift")
    send("motion_notify_event", (30, 30), "shift")
    app.cancel_drag()
    assert app.doc.selected == group and not app.doc.dirty
    results.append("Ctrl marquee adds text to bar selection; Esc cancels without changing selection")

    # Clicking an already-selected bar moves the entire mixed group in box mode.
    before = {key: artist_bounds(app.doc.lookup(key), fig).bounds for key in group}
    box = visible_bounds(app.doc.lookup(keys[0]), fig)
    center = ((box.x0+box.x1)/2, (box.y0+box.y1)/2)
    send("button_press_event", center)
    for step in [5, 9, 13]: send("motion_notify_event", np.array(center)+[step, 7])
    send("button_release_event", np.array(center)+[13, 7])
    assert len(app.doc.past) == 1
    for key in group:
        assert np.allclose(artist_bounds(app.doc.lookup(key), app.doc.figure).bounds,
                           np.array(before[key])+[13, 7, 0, 0], atol=1.2)
    app.undo()
    for key in group:
        assert np.allclose(artist_bounds(app.doc.lookup(key), app.doc.figure).bounds, before[key], atol=1.2)
    app.redo(); app.undo()
    results.append("mixed bar/text group drags together; entire gesture is one undo/redo step")

    app.choose(group)
    originals = {key: original for key, kind, getter, original in app.fields}
    assert originals["font_size"] is MIXED and originals["facecolor"] is MIXED
    updates = {"font_size":"9", "font_family":"Arial", "color":"#223366", "facecolor":"#EFC45B"}
    app.fields = [(key, kind, (lambda v=updates[key]:v) if key in updates else getter, original)
                  for key, kind, getter, original in app.fields]
    oldhistory = len(app.doc.past); app.apply()
    assert len(app.doc.past) == oldhistory+1
    for key in text_keys:
        text = app.doc.lookup(key)
        assert text.get_fontsize() == 9 and text.get_fontfamily()[0] == "Arial"
        assert text.get_color() == "#223366"
    for key in keys[:2]:
        assert np.allclose(app.doc.lookup(key).get_facecolor()[:3], [239/255,196/255,91/255])
    app.undo()
    assert [app.doc.lookup(k).get_fontsize() for k in text_keys] == [9,15]
    results.append("mixed group applies fonts to text and fills to bars; first existing value can unify all")

    fig = app.doc.figure; ax = fig.axes[0]; legend = ax.get_legend()
    lk = identity(legend); title_key = identity(legend.get_title())
    app.choose([lk, keys[0]])
    updates = {"font_size":"11", "color":"#334455"}
    app.fields = [(key, kind, (lambda v=updates[key]:v) if key in updates else getter, original)
                  for key, kind, getter, original in app.fields]
    app.apply()
    legend = app.doc.lookup(lk)
    assert all(t.get_fontsize()==11 for t in [legend.get_title(),*legend.get_texts()])
    assert all(t.get_color()=="#334455" for t in [legend.get_title(),*legend.get_texts()])
    app.undo()
    fig = app.doc.figure; ax=fig.axes[0]; bar=app.doc.lookup(keys[0])
    assert selection_roots(fig,[identity(ax),keys[0]]) == [identity(ax)]
    old=artist_bounds(bar,fig).bounds
    move_selection(fig,[identity(ax),keys[0]],10,5)
    app.canvas.draw()
    assert np.allclose(artist_bounds(bar,fig).bounds,np.array(old)+[10,5,0,0],atol=1e-5)
    assert selection_roots(fig,[lk,title_key])==[lk]
    results.append("batch styles include legend title/entries; parent-child selections never double-move")

    callbacks = len(fig._canvas_callbacks.callbacks.get("draw_event",{}))
    for _ in range(8): app.draw()
    assert len(fig._canvas_callbacks.callbacks.get("draw_event",{})) == callbacks
    results.append("canvas refresh disconnects old callbacks and keeps selection drawing bounded")

    app.choose([keys[0],keys[1]])
    project=out/"interaction_roundtrip.sfig"
    app.doc.save(project)
    restored=Document.open(project)
    assert set(restored.selected)==set(keys[:2])
    for key in keys[:2]:
        assert np.allclose(artist_bounds(restored.lookup(key),restored.figure).bounds,
                           artist_bounds(app.doc.lookup(key),fig).bounds,atol=1e-5)
    restored.export(out/"interaction_export.svg")
    restored.export(out/"interaction_export.png",dpi=160)
    assert "selection_overlay" not in (out/"interaction_export.svg").read_text(encoding="utf-8")
    results.append("group edits round-trip to project and clean exports without selection decorations")
    return results
