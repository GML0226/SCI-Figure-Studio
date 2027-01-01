"""Behavioral regressions for legend naming, preview and persisted style links."""
from __future__ import annotations

from pathlib import Path
from matplotlib.figure import Figure
from matplotlib.colors import to_rgba
from matplotlib.patches import Rectangle
import numpy as np

from core import Document, identity, apply_properties, apply_batch
from legends import (discover_series, create_legend, source_index, hatch_color, manual_candidates,
                     candidate_for, all_legends)


def run_legend_checks(app, out):
    out = Path(out)
    results = []

    def fresh():
        fig = Figure(figsize=(7,3.8))
        axes = fig.subplots(1,2)
        for ax in axes:
            ax.bar([0,1],[58,82],width=.28,color="#73A8DF",edgecolor="#303030")
            ax.bar([.3,1.3],[72,88],width=.28,color="#E8C14D",edgecolor="#303030",hatch="//")
            ax.set_ylim(40,95)
        return Document([fig],["Linked legends"])

    doc = fresh(); fig=doc.figure
    assert len(discover_series(fig))==4 and len(discover_series(fig,merge_unlabelled=True))==2
    groups=discover_series(fig,merge_unlabelled=True)
    specs=[{"name":name,"sources":g.ids} for name,g in zip(["Control","Proposed"],groups)]
    geometry=[(p.get_x(),p.get_y(),p.get_width(),p.get_height()) for ax in fig.axes for p in ax.patches]
    doc.change(lambda:create_legend(fig,specs,columns=2,title="Methods"))
    legend=fig.legends[0]; lk=identity(legend)
    assert legend._ncols==2 and len(legend.get_texts())==2
    assert len(legend._sfs_bindings[0]["sources"])==4
    assert doc.undo() and not doc.figure.legends
    assert doc.redo() and len(doc.figure.legends)==1
    fig=doc.figure; legend=doc.lookup(lk)
    results.append("unlabelled bar containers can be named and linked across panels; one-step generation undo/redo")

    original=doc.capture()
    handle=legend.legend_handles[1]
    doc.change(lambda:apply_properties(handle,fig,{"facecolor":"#AA3377","hatch":"xx","hatch_color":"#125522","linewidth":2.1}))
    source_ids=legend._sfs_bindings[1]["sources"]
    index=source_index(fig)
    assert all(np.allclose(index[k].get_facecolor(),to_rgba("#AA3377")) and index[k].get_hatch()=="xx" for k in source_ids)
    assert all(np.allclose(hatch_color(index[k]),to_rgba("#125522")) and index[k].get_linewidth()==2.1 for k in source_ids)
    assert all(np.allclose(index[k].get_facecolor(),to_rgba("#73A8DF")) for k in legend._sfs_bindings[0]["sources"])
    assert geometry==[(p.get_x(),p.get_y(),p.get_width(),p.get_height()) for ax in fig.axes for p in ax.patches]
    assert doc.undo(); fig=doc.figure; legend=doc.lookup(lk)
    assert legend.legend_handles[1].get_hatch()=="//"
    assert doc.redo(); fig=doc.figure; legend=doc.lookup(lk)
    assert all(source_index(fig)[k].get_hatch()=="xx" for k in legend._sfs_bindings[1]["sources"])
    results.append("legend fill, hatch, independent hatch color and linewidth sync to all linked bars without geometry changes; undo/redo")

    first=source_index(fig)[legend._sfs_bindings[0]["sources"][0]]
    doc.change(lambda:apply_properties(first,fig,{"facecolor":"#228855","hatch":".."}))
    assert np.allclose(legend.legend_handles[0].get_facecolor(),to_rgba("#228855"))
    assert all(source_index(fig)[k].get_hatch()==".." for k in legend._sfs_bindings[0]["sources"])
    results.append("editing one data bar updates the linked series and legend, without touching unrelated methods")

    handle_id=identity(legend.legend_handles[0]); text_id=identity(legend.get_texts()[0])
    doc.change(lambda:apply_properties(legend,fig,{"title":"Renamed methods","ncols":1,"labels":"Baseline\nOur method"}))
    legend=doc.lookup(lk)
    assert identity(legend.legend_handles[0])==handle_id and identity(legend.get_texts()[0])==text_id
    assert np.allclose(legend.legend_handles[0].get_facecolor(),to_rgba("#228855"))
    assert legend.legend_handles[1].get_hatch()=="xx" and np.allclose(hatch_color(legend.legend_handles[1]),to_rgba("#125522"))
    apply_properties(legend.legend_handles[0],fig,{"facecolor":"#3322AA"})
    assert all(np.allclose(source_index(fig)[k].get_facecolor(),to_rgba("#3322AA")) for k in legend._sfs_bindings[0]["sources"])
    assert all(c.get_label()=="Baseline" for ax in fig.axes for c in ax.containers if c.patches[0] in [source_index(fig)[k] for k in legend._sfs_bindings[0]["sources"]])
    results.append("legend rebuild preserves proxy identities, custom style and links; entry renaming updates series")

    apply_properties(legend.get_texts()[0],fig,{"text":"Reference","color":"#998877","font_size":10})
    assert legend.get_texts()[0].get_text()=="Reference"
    assert all(np.allclose(source_index(fig)[k].get_facecolor(),to_rgba("#3322AA")) for k in legend._sfs_bindings[0]["sources"])
    before_geometry=[(p.get_x(),p.get_y(),p.get_width(),p.get_height()) for ax in fig.axes for p in ax.patches]
    apply_properties(source_index(fig)[legend._sfs_bindings[0]["sources"][0]],fig,{"width":.22})
    assert legend.legend_handles[0].get_width()!=.22
    results.append("legend text names sync, while text formatting and data geometry remain independent")

    doc.save(out/"linked_legend.sfig"); restored=Document.open(out/"linked_legend.sfig")
    rl=restored.lookup(lk); rf=restored.figure
    apply_properties(rl.legend_handles[1],rf,{"facecolor":"#114477"})
    assert all(np.allclose(source_index(rf)[k].get_facecolor(),to_rgba("#114477")) for k in rl._sfs_bindings[1]["sources"])
    restored.export(out/"linked_legend.svg",dpi=120)
    restored.export(out/"linked_legend.png",dpi=120)
    svg=(out/"linked_legend.svg").read_text(encoding="utf-8")
    assert "legend_preview_selection" not in svg and "selection_overlay" not in svg and "#114477" in svg and "#125522" in svg
    results.append("linked styles survive project round-trip and clean vector/raster exports")

    fig=Figure(); ax=fig.subplots()
    line=ax.plot([0,1],[2,3],label="Trace",marker="o")[0]
    scatter=ax.scatter([0,1],[3,4],label="Points",color="#22AA55",s=18)
    native=ax.legend(title="Original")
    ndoc=Document([fig]); native=ax.get_legend()
    apply_properties(native.legend_handles[0],fig,{"color":"#CC2233","linestyle":"--","marker":"s","markersize":8})
    assert line.get_color()=="#CC2233" and line.get_linestyle()=="--" and line.get_marker()=="s" and line.get_markersize()==8
    apply_properties(line,fig,{"color":"#2244AA"})
    assert native.legend_handles[0].get_color()=="#2244AA"
    apply_properties(native.legend_handles[1],fig,{"facecolor":"#8855AA","size":54})
    assert np.allclose(scatter.get_facecolors()[0],to_rgba("#8855AA")) and scatter.get_sizes()[0]==54
    apply_properties(scatter,fig,{"size":32,"edgecolor":"#112233"})
    assert native.legend_handles[1].get_sizes()[0]==32
    results.append("existing labelled native line/scatter legends adopt bindings and sync both directions")

    d=fresh(); f=d.figure; p=f.axes[0].patches[0]
    apply_properties(p,f,{"label":"Named in inspector"})
    group=discover_series(f,f.axes[0])[0]
    assert group.name=="Named in inspector" and len(group.sources)==2
    assert f.axes[0].containers[0].get_label()=="Named in inspector"
    assert f.axes[0].get_legend_handles_labels()[1]==["Named in inspector"]
    results.append("series name is editable on an unlabelled bar and renames its actual container")

    fig=Figure(figsize=(6,3.2)); ax=fig.add_axes([.12,.2,.8,.5])
    ax.bar([0,1],[2,3],color="#73A8DF",edgecolor="#303030")
    patch=Rectangle((.15,.84),.04,.05,transform=fig.transFigure,facecolor="#73A8DF",edgecolor="#303030")
    fig.add_artist(patch); text=fig.text(.20,.865,"Recovered method",va="center")
    legacy=Document([fig]); candidates=manual_candidates(fig)
    group=discover_series(fig,ax)[0]; candidate=candidate_for(group,candidates)
    assert candidate and candidate["name"]=="Recovered method"
    assert patch.get_visible() and text.get_visible()
    legacy.change(lambda:create_legend(fig,[{"name":candidate["name"],"sources":group.ids}],hide_ids=candidate["ids"]))
    assert not patch.get_visible() and not text.get_visible()
    legacy.undo(); assert legacy.lookup(identity(patch)).get_visible()
    results.append("handmade swatch names are explicit candidates; replacement hides only matched objects and is reversible")

    app.doc=fresh(); app.refresh_all()
    from legend_dialog import LegendDialog
    before=app.doc.capture(); past=len(app.doc.past)
    dialog=LegendDialog(app,modal=False); app.root.update_idletasks()
    for row in dialog.rows: row["enabled"].set(False)
    dialog.schedule_preview()
    assert str(dialog.generate_button["state"])=="disabled"
    for row in dialog.rows: row["enabled"].set(True)
    dialog.preview()
    assert dialog.preview_figure is not app.doc.figure and not app.doc.figure.legends
    assert len(app.doc.past)==past and not app.doc.dirty
    dialog.cancel()
    dialog=LegendDialog(app,modal=False)
    dialog.scope.set("整张图共享"); dialog.merge.set(True); dialog.rebuild_rows()
    assert len(dialog.groups)==2
    dialog.rows[0]["name"].set("Control"); dialog.rows[1]["name"].set("Proposed")
    dialog.columns.set("2"); dialog.commit()
    assert dialog.result and len(app.doc.past)==past+1 and len(app.doc.figure.legends)==1
    app.undo(); assert not app.doc.figure.legends
    app.redo(); assert len(app.doc.figure.legends)==1
    results.append("native naming dialog previews without document mutations; cancel, generate, undo and redo use real GUI handlers")

    fig=app.doc.figure; legend=fig.legends[0]
    handle=legend.legend_handles[1]; key=identity(handle)
    app.choose([key]); app.fields=[("hatch","str",lambda:"xx",handle.get_hatch() or ""),
                                   ("facecolor","color",lambda:"#CC8833","#E8C14D")]
    app.apply()
    legend=app.doc.figure.legends[0]
    assert all(source_index(app.doc.figure)[k].get_hatch()=="xx" for k in legend._sfs_bindings[1]["sources"])
    app.undo(); legend=app.doc.figure.legends[0]
    assert legend.legend_handles[1].get_hatch()=="//"
    app.redo(); legend=app.doc.figure.legends[0]
    apply_batch([legend.legend_handles[0],legend.legend_handles[1]],app.doc.figure,{"edgecolor":"#113355","linewidth":1.7})
    assert all(p.get_linewidth()==1.7 for ax in app.doc.figure.axes for p in ax.patches)
    app.doc.save(out/"gui_linked_legend.sfig")
    results.append("GUI inspector and batch edits sync series and legends as one undoable operation")

    f=app.doc.figure; before_count=len(app.doc.past); before_dirty=app.doc.dirty
    try:
        app.doc.change(lambda:create_legend(f,[{"name":"","sources":[identity(f.axes[0].patches[0])]}]))
        raise AssertionError("blank name accepted")
    except ValueError: pass
    assert len(app.doc.past)==before_count and app.doc.dirty==before_dirty
    f=app.doc.figure; l=f.legends[0]
    dead_id=l._sfs_bindings[0]["sources"][0]
    source_index(f)[dead_id].remove()
    apply_properties(l.legend_handles[0],f,{"facecolor":"#22AA77"})
    assert all(np.allclose(source_index(f)[k].get_facecolor(),to_rgba("#22AA77")) for k in l._sfs_bindings[0]["sources"] if k in source_index(f))
    results.append("invalid generation rolls back without history/dirty changes; removed data does not break remaining linked styles")
    return results
