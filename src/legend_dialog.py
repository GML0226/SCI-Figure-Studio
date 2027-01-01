"""Native series naming / linked legend builder with an isolated live preview."""
from __future__ import annotations

import pickle
import tkinter as tk
from tkinter import ttk, messagebox

from matplotlib.legend import Legend

from core import identity, visible_bounds
from legends import (discover_series, create_legend, manual_candidates, candidate_for, style,
                     valid_label)


class LegendDialog:
    def __init__(self, app, modal=True):
        if not app.doc.figure.axes: raise ValueError("当前图中没有绘图区。请先导入绘图源文件或数据。")
        self.app, self.result, self.pending = app, None, None
        self.closed = False
        self.original_selection = list(app.doc.selected)
        self.axes_id = identity(app.active_axes())
        app.doc.normalize()
        self.base = pickle.dumps(app.doc.figure, protocol=5)
        self.fig = app.doc.figure
        self.candidates = manual_candidates(self.fig)
        self.groups, self.rows, self.selected = [], [], 0
        self.adopted = False
        self.preview_canvas = None
        self.preview_figure = None
        self.traces, self.row_traces = [], []
        self.replace_id = None
        existing = next((app.doc.lookup(k) for k in app.doc.selected if isinstance(app.doc.lookup(k), Legend)), None)
        self.window = tk.Toplevel(app.root)
        self.window.title("添加 / 更新联动图例 · SCI Figure Studio")
        self.window.transient(app.root)
        width = min(1120, max(820, self.window.winfo_screenwidth()-90))
        height = min(820, max(590, self.window.winfo_screenheight()-110))
        self.window.geometry(f"{width}x{height}")
        self.window.minsize(min(820,width), min(590,height))
        self.window.columnconfigure(0, weight=1); self.window.rowconfigure(1, weight=1)
        self.scope = tk.StringVar(value="整张图共享" if existing and existing.axes is None else "当前绘图区")
        self.columns = tk.StringVar(value=str(existing._ncols if existing else 3))
        self.font = tk.StringVar(value=str(existing.get_texts()[0].get_fontsize() if existing and existing.get_texts() else 7))
        self.title = tk.StringVar(value=existing.get_title().get_text() if existing else "")
        self.merge = tk.BooleanVar(value=False)
        self.hide_old = tk.BooleanVar(value=False)
        self.message = tk.StringVar(value="填写名称并核对对应数据；生成后，图例示意与数据样式双向同步。")
        if existing: self.replace_id = identity(existing)
        header = ttk.Frame(self.window, padding=(18,12)); header.grid(row=0,column=0,sticky="ew")
        ttk.Label(header,text="为数据补全图例",font=("Microsoft YaHei",14)).pack(anchor="w")
        ttk.Label(header,text="识别原始绘制分组，名称由你确认；预览不会修改原图。",wraplength=900).pack(anchor="w",pady=(4,0))
        body = ttk.Frame(self.window,padding=(14,0)); body.grid(row=1,column=0,sticky="nsew")
        body.columnconfigure(0,weight=1, minsize=300); body.columnconfigure(1,weight=2,minsize=350); body.rowconfigure(0,weight=1)
        left = ttk.LabelFrame(body,text="系列与名称",padding=8); left.grid(row=0,column=0,sticky="nsew",padx=(0,10))
        left.columnconfigure(0,weight=1); left.rowconfigure(1,weight=1)
        ttk.Button(left,text="采用现有图例名称（生成时替换）",command=self.adopt_names,
                   state="normal" if self.candidates else "disabled").grid(row=0,column=0,columnspan=2,sticky="ew",pady=(0,8))
        self.list_canvas = tk.Canvas(left,highlightthickness=0,width=330)
        self.list_canvas.grid(row=1,column=0,sticky="nsew")
        scrollbar = ttk.Scrollbar(left,orient="vertical",command=self.list_canvas.yview); scrollbar.grid(row=1,column=1,sticky="ns")
        self.list_canvas.configure(yscrollcommand=scrollbar.set)
        self.list_host = ttk.Frame(self.list_canvas)
        host_id = self.list_canvas.create_window(0,0,anchor="nw",window=self.list_host)
        self.list_host.bind("<Configure>",lambda e:self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")))
        self.list_canvas.bind("<Configure>",lambda e:self.list_canvas.itemconfigure(host_id,width=e.width))
        ttk.Checkbutton(left,text="跨面板按相同样式合并（需核对）",variable=self.merge,command=self.rebuild_rows).grid(row=2,column=0,columnspan=2,sticky="w",pady=(8,3))
        ttk.Label(left,text="不同名称或同一面板内的分组不会按颜色自动合并。",wraplength=310).grid(row=3,column=0,columnspan=2,sticky="w")
        right = ttk.LabelFrame(body,text="布局预览",padding=8); right.grid(row=0,column=1,sticky="nsew")
        right.columnconfigure(0,weight=1); right.rowconfigure(0,weight=1)
        self.preview_host = ttk.Frame(right); self.preview_host.grid(row=0,column=0,sticky="nsew")
        self.preview_host.bind("<Configure>",self.schedule_preview)
        settings = ttk.Frame(right,padding=(0,10)); settings.grid(row=1,column=0,sticky="ew")
        settings.columnconfigure(0,weight=1); settings.columnconfigure(1,weight=1)
        ttk.Label(settings,text="图例范围").grid(row=0,column=0,sticky="w")
        scope = ttk.Combobox(settings,textvariable=self.scope,values=["当前绘图区","整张图共享"],state="readonly")
        scope.grid(row=1,column=0,columnspan=2,sticky="ew",pady=(3,9)); scope.bind("<<ComboboxSelected>>",lambda e:self.rebuild_rows())
        for col,(label,var) in enumerate([("列数（1–12）",self.columns),("字号 pt",self.font)]):
            ttk.Label(settings,text=label).grid(row=2,column=col,sticky="w")
            ttk.Entry(settings,textvariable=var,width=12).grid(row=3,column=col,sticky="ew",padx=(0,8) if col==0 else 0,pady=(3,9))
        ttk.Label(settings,text="图例标题（可选）").grid(row=4,column=0,sticky="w")
        ttk.Entry(settings,textvariable=self.title).grid(row=5,column=0,columnspan=2,sticky="ew",pady=(3,9))
        ttk.Checkbutton(settings,text="生成时隐藏已匹配的旧色块和文字",variable=self.hide_old,command=self.schedule_preview).grid(row=6,column=0,columnspan=2,sticky="w")
        ttk.Label(settings,text="仅同步颜色、纹理、线型、线宽和标记等适用样式；位置与数值独立。",wraplength=520).grid(row=7,column=0,columnspan=2,sticky="w",pady=(8,0))
        footer = ttk.Frame(self.window,padding=14); footer.grid(row=2,column=0,sticky="ew"); footer.columnconfigure(0,weight=1)
        ttk.Label(footer,textvariable=self.message,wraplength=700).grid(row=0,column=0,sticky="w",padx=(0,15))
        ttk.Button(footer,text="取消",command=self.cancel).grid(row=0,column=1,padx=(0,8))
        self.generate_button = ttk.Button(footer,text="生成联动图例",command=self.commit)
        self.generate_button.grid(row=0,column=2)
        for var in (self.columns,self.font,self.title): self.traces.append((var,var.trace_add("write",self.schedule_preview)))
        self.window.protocol("WM_DELETE_WINDOW",self.cancel)
        self.window.bind("<Escape>",lambda e:self.cancel())
        self.rebuild_rows()
        if modal:
            self.window.grab_set()
            self.window.wait_window()

    def rebuild_rows(self):
        previous = {key:(row["name"].get(),row["enabled"].get()) for group,row in zip(self.groups,self.rows) for key in group.ids}
        self.clear_traces(self.row_traces)
        for widget in self.list_host.winfo_children(): widget.destroy()
        axes = next((ax for ax in self.fig.axes if identity(ax)==self.axes_id),None) if self.scope.get()=="当前绘图区" else None
        self.groups = discover_series(self.fig,axes,self.merge.get())
        self.rows = []
        for i,group in enumerate(self.groups):
            old = [previous[key] for key in group.ids if key in previous]
            match = candidate_for(group,self.candidates) if self.adopted else None
            name = old[0][0] if old and all(item[0]==old[0][0] for item in old) else match["name"] if match else group.name
            row = {"name":tk.StringVar(value=name),"enabled":tk.BooleanVar(value=all(v[1] for v in old) if old else True)}
            frame = ttk.Frame(self.list_host,padding=(3,7)); frame.pack(fill="x"); frame.columnconfigure(2,weight=1)
            ttk.Checkbutton(frame,variable=row["enabled"],command=self.schedule_preview).grid(row=0,column=0,rowspan=2,padx=(0,5))
            swatch = tk.Canvas(frame,width=30,height=24,highlightthickness=0)
            swatch.grid(row=0,column=1,rowspan=2,padx=(0,8))
            s = style(group.sources[0]); from matplotlib.colors import to_hex
            swatch.create_rectangle(2,3,29,21,fill=to_hex(s.get("facecolor",s.get("color","#8090A0"))),outline="#303030")
            h = s.get("hatch","") or ""
            if "/" in h or "x" in h: swatch.create_line(3,20,28,4,fill="#303030",width=2)
            if "\\" in h or "x" in h: swatch.create_line(3,4,28,20,fill="#303030",width=2)
            if "." in h:
                for x in (10,21): swatch.create_oval(x-2,10,x+2,14,fill="#303030",outline="")
            ttk.Label(frame,text=f"系列 {i+1} · {len(group.sources)} 元素 / {len(group.axes)} 面板").grid(row=0,column=2,sticky="w")
            entry = ttk.Entry(frame,textvariable=row["name"]); entry.grid(row=1,column=2,sticky="ew",pady=(3,0))
            entry.bind("<FocusIn>",lambda e,index=i:self.locate(index))
            ttk.Button(frame,text="定位",width=4,command=lambda index=i:self.locate(index)).grid(row=0,column=3,rowspan=2,padx=(5,0))
            self.row_traces.append((row["name"],row["name"].trace_add("write",self.schedule_preview)))
            for child in [frame,*frame.winfo_children()]: child.bind("<MouseWheel>",self.scroll_rows)
            self.rows.append(row)
        self.selected = min(self.selected,max(0,len(self.groups)-1))
        self.schedule_preview()

    def adopt_names(self):
        self.adopted = True
        self.merge.set(True)
        # Clear placeholder names before matching the candidate text explicitly.
        self.rows = []
        self.rebuild_rows()
        count = 0
        for group,row in zip(self.groups,self.rows):
            match = candidate_for(group,self.candidates)
            if match: row["name"].set(match["name"]); count += 1
        self.hide_old.set(True)
        self.message.set(f"已采用 {count} 个候选名称；请核对。生成时隐藏已匹配旧图例，可取消勾选。")
        self.schedule_preview()

    def options(self):
        groups = [{"name":row["name"].get(),"sources":group.ids} for group,row in zip(self.groups,self.rows) if row["enabled"].get()]
        hide = []
        if self.hide_old.get():
            for group,row in zip(self.groups,self.rows):
                match = candidate_for(group,self.candidates)
                if match: hide.extend(match["ids"])
        return groups, {"scope":"figure" if self.scope.get()=="整张图共享" else "axes", "axes_id":self.axes_id,
                        "columns":int(self.columns.get()),"fontsize":float(self.font.get()),"title":self.title.get(),
                        "hide_ids":hide,"replace_id":self.replace_id}

    def schedule_preview(self,*args):
        if self.closed: return
        self.generate_button.configure(state="normal" if any(row["enabled"].get() for row in self.rows) else "disabled")
        if self.pending:
            try: self.window.after_cancel(self.pending)
            except tk.TclError: pass
        self.pending = self.window.after(180,self.preview)

    def preview(self):
        if self.closed: return
        self.pending = None
        try:
            groups,options = self.options()
            if not groups:
                self.message.set("请至少勾选一个系列；未勾选项不会删除原图数据。")
                return
            fig = pickle.loads(self.base)
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            FigureCanvasAgg(fig).draw()
            create_legend(fig,groups,**options)
            if self.preview_canvas:
                idle = getattr(self.preview_canvas,"_idle_draw_id",None)
                if idle: self.preview_canvas._tkcanvas.after_cancel(idle)
                self.preview_canvas.get_tk_widget().destroy()
            w,h = fig.get_size_inches()
            dpi = min(max(300,self.preview_host.winfo_width()-16)/w,max(200,self.preview_host.winfo_height()-16)/h)
            fig.set_dpi(max(25,min(220,dpi)))
            from app import StableCanvas
            self.preview_figure = fig
            self.preview_canvas = StableCanvas(fig,self.preview_host)
            self.preview_canvas.get_tk_widget().pack(expand=True)
            self.preview_canvas.draw()
            self.highlight()
        except (ValueError,TypeError) as error: self.message.set(str(error))

    def locate(self,index):
        self.selected = index
        self.highlight()

    def highlight(self):
        if not self.preview_canvas or not self.groups: return
        from legends import source_index
        fig = self.preview_figure; widget = self.preview_canvas._tkcanvas
        widget.delete("legend_preview_selection")
        index = source_index(fig)
        for key in self.groups[self.selected].ids:
            if key not in index: continue
            box = visible_bounds(index[key],fig)
            if box is None: continue
            coords = (box.x0-2,fig.bbox.height-box.y1-2,box.x1+2,fig.bbox.height-box.y0+2)
            widget.create_rectangle(*coords,outline="white",width=4,tags="legend_preview_selection")
            widget.create_rectangle(*coords,outline="#2563EB",width=2,tags="legend_preview_selection")

    def commit(self):
        try:
            groups,options = self.options()
            def action():
                legend = create_legend(self.app.doc.figure,groups,**options)
                self.app.doc.selected = [identity(legend)]
            self.app.doc.change(action)
            self.result = True
            self.app.refresh_all()
            self.app.status.set("已生成联动图例；编辑图例示意或对应数据样式会双向同步，Ctrl+Z 整体撤销。")
            self.close()
        except (ValueError,TypeError) as error:
            self.app.refresh_all()
            self.fig = self.app.doc.figure
            messagebox.showerror("无法生成图例",str(error),parent=self.window)

    def cancel(self):
        self.close()

    def close(self):
        if self.closed: return
        self.closed = True
        if self.pending:
            self.window.after_cancel(self.pending); self.pending=None
        if self.preview_canvas:
            idle = getattr(self.preview_canvas,"_idle_draw_id",None)
            if idle: self.preview_canvas._tkcanvas.after_cancel(idle)
        self.clear_traces(self.traces)
        self.clear_traces(self.row_traces)
        self.window.destroy()

    @staticmethod
    def clear_traces(traces):
        for var,callback in traces:
            try: var.trace_remove("write",callback)
            except tk.TclError: pass
        traces.clear()

    def scroll_rows(self,event):
        if event.delta: self.list_canvas.yview_scroll(-3 if event.delta>0 else 3,"units")
        return "break"
