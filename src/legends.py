"""Series discovery and persistent, bidirectional legend bindings (no GUI)."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.colors import to_rgba
from matplotlib.container import BarContainer
from matplotlib.legend import Legend
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle, Ellipse
from matplotlib.text import Text

SYNC_KEYS = {"facecolor", "edgecolor", "linewidth", "hatch", "hatch_color", "linestyle",
             "color", "marker", "markersize", "markerfacecolor", "markeredgecolor", "size", "alpha"}


def uid(artist):
    from core import identity
    return identity(artist)


def valid_label(value):
    return str(value) if value is not None and str(value).strip() and not str(value).startswith("_") else ""


def kind(artist):
    return "bar" if isinstance(artist, Patch) else "line" if isinstance(artist, Line2D) else "scatter"


def rgba(value):
    try: return tuple(round(float(v), 6) for v in to_rgba(value))
    except (ValueError, TypeError): return str(value)


def first(values, default="none"):
    return values[0] if len(values) else default


def hatch_color(artist):
    return getattr(artist, "_hatch_color", artist.get_edgecolor())


def set_hatch_color(artist, value):
    setter = getattr(artist, "set_hatchcolor", None)
    if setter: setter(value)
    else:
        artist._hatch_color = to_rgba(value)
        artist.stale = True


def style(artist):
    values = {"alpha": artist.get_alpha()}
    if isinstance(artist, Patch):
        values.update(facecolor=artist.get_facecolor(), edgecolor=artist.get_edgecolor(),
                      linewidth=artist.get_linewidth(), hatch=artist.get_hatch() or "",
                      hatch_color=hatch_color(artist), linestyle=artist.get_linestyle())
    elif isinstance(artist, Line2D):
        values.update(color=artist.get_color(), linewidth=artist.get_linewidth(), linestyle=artist.get_linestyle(),
                      marker=artist.get_marker(), markersize=artist.get_markersize(),
                      markerfacecolor=artist.get_markerfacecolor(), markeredgecolor=artist.get_markeredgecolor())
    elif isinstance(artist, PathCollection):
        values.update(facecolor=first(artist.get_facecolors()), edgecolor=first(artist.get_edgecolors()),
                      linewidth=float(first(artist.get_linewidths(), 1)), size=float(first(artist.get_sizes(), 20)),
                      hatch=artist.get_hatch() or "", hatch_color=hatch_color(artist))
    return values


def paint(artist, values):
    """Apply visual style only; never copy transforms, geometry, offsets or data."""
    supported = style(artist)
    for key, value in values.items():
        if key not in supported or key == "hatch_color": continue
        if key == "size": artist.set_sizes([value])
        else:
            setter = getattr(artist, "set_" + key, None)
            if setter: setter(copy.deepcopy(value))
    if "hatch_color" in values and "hatch_color" in supported: set_hatch_color(artist, values["hatch_color"])


def texture(value):
    value = value or ""
    if "x" in value or "/" in value and "\\" in value: return "cross"
    return "".join(sorted(set(value)))


def signature(artist):
    values = style(artist)
    keys = {"bar": ["facecolor", "edgecolor", "hatch"], "line": ["color", "linestyle", "marker"],
            "scatter": ["facecolor", "edgecolor", "hatch"]}[kind(artist)]
    return (kind(artist), *(texture(values.get(k)) if k == "hatch" else rgba(values[k]) if "color" in k else str(values[k]) for k in keys))


@dataclass
class Series:
    name: str
    sources: list
    axes: set = field(default_factory=set)
    named: bool = False

    @property
    def ids(self): return [uid(a) for a in self.sources]


def source_index(fig):
    return {uid(a): a for ax in fig.axes for a in [*ax.patches, *ax.lines, *ax.collections]
            if isinstance(a, (Patch, Line2D, PathCollection))}


def series_label(fig, artist):
    for legend in all_legends(fig):
        for handle,text in zip(legend.legend_handles,legend.get_texts()):
            if handle is artist: return text.get_text()
    name = valid_label(getattr(artist, "_sfs_series_name", ""))
    if name: return name
    for ax in fig.axes:
        for container in ax.containers:
            if isinstance(container, BarContainer) and any(artist is p for p in container.patches):
                return valid_label(artist.get_label()) or valid_label(container.get_label())
    return valid_label(artist.get_label())


def discover_series(fig, axes=None, merge_unlabelled=False):
    groups = []
    for ax in ([axes] if axes is not None else fig.axes):
        axis_id, seen = uid(ax), set()
        for container in ax.containers:
            if not isinstance(container, BarContainer): continue
            buckets = {}
            for patch in container.patches:
                if patch not in ax.patches or not patch.get_visible(): continue
                name = series_label(fig, patch)
                buckets.setdefault((name, signature(patch)), []).append(patch)
                seen.add(id(patch))
            for (name, _), patches in buckets.items(): groups.append(Series(name, patches, {axis_id}, bool(name)))
        for artist in [*ax.lines, *ax.collections, *ax.patches]:
            if id(artist) in seen or not artist.get_visible() or not isinstance(artist, (Line2D, PathCollection, Rectangle)): continue
            # Numeric colour scales are represented by colour bars, not a single series swatch.
            if isinstance(artist,PathCollection) and artist.get_array() is not None: continue
            # Exclude error-bar cap lines and stems owned by an ErrorbarContainer.
            if isinstance(artist, Line2D) and artist.get_label() == "_nolegend_": continue
            name = series_label(fig, artist)
            if isinstance(artist, Line2D) and not name and not artist.get_transform().contains_branch(ax.transData): continue
            groups.append(Series(name, [artist], {axis_id}, bool(name)))
    if axes is None:
        merged = []
        for group in groups:
            match = next((g for g in merged if not g.axes & group.axes and signature(g.sources[0]) == signature(group.sources[0])
                          and ((g.named and group.named and g.name == group.name) or
                               (merge_unlabelled and not g.named and not group.named))), None)
            if match:
                match.sources.extend(group.sources); match.axes.update(group.axes)
            else: merged.append(group)
        groups = merged
    for i, group in enumerate(groups):
        if not group.name: group.name = f"系列 {i + 1}"
    return groups


def all_legends(fig):
    return [*fig.legends, *(ax.get_legend() for ax in fig.axes if ax.get_legend() is not None)]


def entry_records(fig):
    for legend in all_legends(fig):
        links = getattr(legend, "_sfs_bindings", [])
        for i, link in enumerate(links):
            if i < len(legend.legend_handles) and i < len(legend.get_texts()):
                yield legend, i, link, legend.legend_handles[i], legend.get_texts()[i]


def ensure_bindings(fig):
    """Adopt existing native legends by unambiguous, explicit series names only."""
    for legend in all_legends(fig):
        if hasattr(legend, "_sfs_bindings"): continue
        groups = discover_series(fig, legend.axes)
        links = []
        for handle, text in zip(legend.legend_handles, legend.get_texts()):
            matches = [g for g in groups if g.named and g.name == text.get_text() and kind(g.sources[0]) == kind(handle)] if handle is not None else []
            sources = [a for g in matches for a in g.sources] if len(matches) == 1 else []
            links.append({"sources": [uid(a) for a in sources]})
        legend._sfs_bindings = links


def connected_entries(fig, artist):
    ensure_bindings(fig)
    records = list(entry_records(fig))
    key = uid(artist)
    seeds = [r for r in records if key in r[2]["sources"] or r[3] is artist or r[4] is artist]
    ids = {s for r in seeds for s in r[2]["sources"]}
    connected = list(seeds)
    changed = True
    while changed:
        changed = False
        for r in records:
            if any(r is entry for entry in connected) or not ids.intersection(r[2]["sources"]): continue
            connected.append(r); ids.update(r[2]["sources"]); changed = True
    return connected, ids


def name_sources(fig, ids, name):
    index = source_index(fig)
    for key in ids:
        artist = index.get(key)
        if artist is not None:
            artist._sfs_series_name = name
            if not isinstance(artist, Patch): artist.set_label(name)
    for ax in fig.axes:
        for container in ax.containers:
            if isinstance(container, BarContainer):
                live = {uid(p) for p in container.patches if p in ax.patches}
                if live and live.issubset(ids):
                    container.set_label(name)
                    for patch in container.patches:
                        if patch in ax.patches: patch.set_label("_nolegend_")
        contained = {id(p) for c in ax.containers if isinstance(c, BarContainer) for p in c.patches}
        for p in ax.patches:
            if uid(p) in ids and id(p) not in contained: p.set_label(name)


def sync_edit(fig, artist, values):
    entries, ids = connected_entries(fig, artist)
    if not ids:
        if "label" in values:
            group = next((g for g in discover_series(fig, artist.axes) if any(a is artist for a in g.sources)), None)
            if group: name_sources(fig, set(group.ids), values["label"])
        return
    if isinstance(artist, Text):
        if "text" in values:
            name_sources(fig, ids, values["text"])
            for _, _, _, _, text in entries: text.set_text(values["text"])
        return
    if "label" in values:
        name_sources(fig, ids, values["label"])
        for _, _, _, _, text in entries: text.set_text(values["label"])
    changed = SYNC_KEYS.intersection(values)
    if "edgecolor" in changed: changed.add("hatch_color")
    visual = {k: v for k, v in style(artist).items() if k in changed}
    if not visual: return
    index = source_index(fig)
    targets = [index[k] for k in ids if k in index] + [r[3] for r in entries if r[3] is not None]
    for target in {id(a): a for a in targets}.values(): paint(target, visual)


def inherit_bindings(old, new):
    if hasattr(old, "_sfs_bindings"): new._sfs_bindings = copy.deepcopy(old._sfs_bindings)
    if hasattr(old, "_sfs_generated"): new._sfs_generated = old._sfs_generated
    for old_items, new_items in [(old.legend_handles, new.legend_handles), (old.get_texts(), new.get_texts())]:
        for source, target in zip(old_items, new_items):
            if source is not None and target is not None: target._sfs_id = uid(source)


def sync_legend_names(fig, legend):
    for text in legend.get_texts(): sync_edit(fig, text, {"text": text.get_text()})


def create_legend(fig, groups, *, scope="figure", axes_id=None, columns=3, title="", fontsize=7, hide_ids=(), replace_id=None):
    if not groups: raise ValueError("请至少勾选一个系列。")
    if columns < 1 or columns > 12 or not np.isfinite(fontsize) or fontsize <= 0:
        raise ValueError("列数需为 1–12，字号必须大于零。")
    index = source_index(fig)
    handles, labels, links = [], [], []
    for group in groups:
        name = group["name"].strip()
        if not name or name.startswith("_"): raise ValueError("请填写有效系列名称，不能以下划线开头。")
        ids = list(dict.fromkeys(k for k in group["sources"] if k in index))
        if not ids: raise ValueError("系列对应的数据已不存在，请重新选择。")
        handles.append(index[ids[0]]); labels.append(name); links.append({"sources": ids})
    owner = fig if scope == "figure" else next((ax for ax in fig.axes if uid(ax) == axes_id), None)
    if owner is None: raise ValueError("目标绘图区已不存在。")
    # Replace only this tool's previous legend for the same scope.
    for old in list(all_legends(fig)):
        if uid(old) == replace_id or old.axes is (None if scope == "figure" else owner) and getattr(old, "_sfs_generated", False): old.remove()
    legend = owner.legend(handles, labels, title=title, ncols=columns, fontsize=fontsize,
                          title_fontsize=fontsize, frameon=False, loc="upper center", bbox_to_anchor=(.5, .99),
                          borderaxespad=0, handlelength=1.8, handleheight=1.0, columnspacing=1.4)
    legend._sfs_bindings, legend._sfs_generated = links, True
    families = list(fig.axes[0].title.get_fontfamily()) if fig.axes else ["sans-serif"]
    for text in [legend.get_title(),*legend.get_texts()]:
        text.set_fontfamily(list(dict.fromkeys([*families,"Microsoft YaHei","DejaVu Sans"])))
    for i, handle in enumerate(legend.legend_handles):
        paint(handle, style(handles[i]))
        name_sources(fig, set(links[i]["sources"]), labels[i])
    hide_ids = set(hide_ids)
    from core import catalog
    for node in catalog(fig):
        if node.key in hide_ids: node.artist.set_visible(False)
    sync_legend_names(fig,legend)
    return legend


def manual_candidates(fig):
    """Offer, never silently adopt, figure-level swatch/text pairs."""
    renderer = fig.canvas.get_renderer()
    artists = [*fig.artists, *fig.patches, *fig.lines]
    candidates = []
    for patch in artists:
        if not isinstance(patch, Rectangle) or not patch.get_visible() or patch.get_facecolor()[3] == 0: continue
        box = patch.get_window_extent(renderer)
        texts = []
        for text in fig.texts:
            if not text.get_visible() or not text.get_text().strip(): continue
            tb = text.get_window_extent(renderer)
            if 0 <= tb.x0-box.x1 <= max(box.width*4, 25) and abs((tb.y0+tb.y1-box.y0-box.y1)/2) <= max(box.height, 5):
                texts.append((tb.x0-box.x1, text))
        if not texts: continue
        text = min(texts, key=lambda item:item[0])[1]
        extras = []
        for a in artists:
            if a is patch or not isinstance(a, (Line2D, Ellipse)) or not a.get_visible(): continue
            ab = a.get_window_extent(renderer)
            if box.padded(2).contains(ab.x0, ab.y0) and box.padded(2).contains(ab.x1, ab.y1): extras.append(a)
        hatch = patch.get_hatch() or ""
        if not hatch:
            slopes = []
            for a in extras:
                if isinstance(a, Line2D):
                    points = a.get_transform().transform(np.column_stack([a.get_xdata(), a.get_ydata()]))
                    if len(points) > 1: slopes.append(np.sign(np.prod(points[-1]-points[0])))
            hatch = "x" if 1 in slopes and -1 in slopes else "/" if 1 in slopes else "\\" if -1 in slopes else "." if any(isinstance(a, Ellipse) for a in extras) else ""
        candidates.append({"name": text.get_text(), "color": rgba(patch.get_facecolor()), "hatch": texture(hatch),
                           "ids": [uid(patch), uid(text), *(uid(a) for a in extras)]})
    return candidates


def candidate_for(group, candidates):
    s = style(group.sources[0])
    color = rgba(s.get("facecolor", s.get("color", "none")))
    matches = [c for c in candidates if c["color"] == color and c["hatch"] == texture(s.get("hatch", ""))]
    return matches[0] if len(matches) == 1 else None
