"""Theme and program start."""
from tkinter import messagebox
from tkinter import ttk
import json
from . import core, people_tab, chapter_tab, talk_tab, map_tab, flow_tab

def theme():
    dark = core.cfg.get("dark", True)
    bg, panel, fg = ("#1e1f22", "#2b2d31", "#e6e6e6") if dark else ("#f0f0f0", "#ffffff", "#111111")
    style = ttk.Style()
    style.theme_use("clam")
    style.configure(".", background=bg, foreground=fg, fieldbackground=panel, bordercolor="#55575d",
                    lightcolor=bg, darkcolor=bg, troughcolor=bg, insertcolor=fg, arrowcolor=fg)
    style.configure("Treeview", rowheight=66, background=panel, fieldbackground=panel)
    for name in ("TButton", "TNotebook.Tab", "TScrollbar"):
        style.configure(name, background=panel)
        style.map(name, background=[("active", "#4a6fa5"), ("selected", "#4a6fa5")], foreground=[("active", "#ffffff"), ("selected", "#ffffff")])
    style.map("Treeview", background=[("selected", "#4a6fa5")])
    style.map("TRadiobutton", background=[("active", panel)])
    style.map("TCheckbutton", background=[("active", panel)])
    style.map("TCombobox", fieldbackground=[("readonly", panel)], foreground=[("readonly", fg)])
    for key, value in (("background", panel), ("foreground", fg)):
        core.root.option_add("*TCombobox*Listbox." + key, value)
    core.root.config(bg=bg)
    for box in core.lists:
        box.config(bg=panel, fg=fg, selectbackground="#4a6fa5", selectforeground="#ffffff")
    style.configure("Small.TButton", padding=0)
    style.configure("Goal.TLabelframe", bordercolor="#facc15", borderwidth=2)
    style.configure("Goal.TLabelframe.Label", font=("", 13, "bold"), foreground=fg)
    style.configure("Goal.TButton", background="#4a6fa5", foreground="#ffffff", font=("", 11, "bold"), padding=6)
    style.map("Goal.TButton", background=[("active", "#5b85c0")])
    style.configure("Flow.Treeview", rowheight=22, background=panel, fieldbackground=panel)
    for box, size in ((people_tab.tree, 13), (flow_tab.flow, 11)):  # the rows that open and close
        box.tag_configure("header", font=("", size, "bold"), background="#2f4a73" if dark else "#c9daf5",
                          foreground="#ffffff" if dark else "#0d2a52")
    talk_tab.entry.config(bg=panel, fg=fg, insertbackground=fg)
    map_tab.tool_view.config(bg=bg)
    style.configure("TScrollbar", arrowsize=18, width=18, background="#7a7d85")

def toggle():
    core.cfg["dark"] = not core.cfg.get("dark", True)
    core.CONFIG.write_text(json.dumps(core.cfg))
    theme()
    chapter_tab.refresh()

ttk.Button(core.bar, text="Light / dark", command=toggle).pack(side="right")
theme()
def closing():
    if not any(chapter_tab.dirty.values()) or messagebox.askyesno("Unsaved changes", "Close without saving chapter changes?"):
        core.root.destroy()

core.root.protocol("WM_DELETE_WINDOW", closing)
map_tab.who_box_.config(values=map_tab.names_of_type())
chapter_tab.chapter_list.selection_set(0)
chapter_tab.load_chapter(0)
core.root.mainloop()
