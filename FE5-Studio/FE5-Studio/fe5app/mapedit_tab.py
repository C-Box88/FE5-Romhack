"""Map Edit tab: paint the chapter's map with its own tiles."""
from PIL import Image, ImageTk
from tkinter import ttk, messagebox
import tkinter as tk
import re
from . import core, chapter_tab, map_tab, tileset_tab

page = ttk.Frame(core.tabs, padding=8)
core.tabs.add(page, text="Map Edit")
bar = ttk.Frame(page)
bar.pack(fill="x", pady=(0, 6))
chapter_box = ttk.Combobox(bar, state="readonly", width=38)
chapter_box.pack(side="left")
status = tk.StringVar()
side = ttk.Frame(page)
side.pack(side="right", fill="y", padx=(8, 0))
sheet_view = tk.Canvas(side, width=512, height=512, highlightthickness=0)
sheet_view.pack()
hint = ttk.Label(side, text="Click a tile here, then click or drag on the map.\nRight-click the map to pick up a tile.")
hint.pack(anchor="w", pady=6)
NAMES = tileset_tab.TERRAINS
COLORS = dict(zip(NAMES, ("#8b5a2b #006400 #7f7f7f #ffffff #22c55e #0033aa #38bdf8 #a0522d #facc15 #c084fc "
                          "#f97316 #ff69b4 #ff0000 #d2b48c #1e90ff #ff00ff #808000 #00ffff #e5e5e5 #000000 "
                          "#ffd700 #6a0dad").split()))
terrain_view, chosen = tk.BooleanVar(), tk.StringVar(value="Forest")
legend = ttk.Frame(side)
ttk.Label(legend, text="Paint terrain").pack(anchor="w")
ttk.Combobox(legend, textvariable=chosen, values=list(NAMES.values()), state="readonly", width=24).pack(anchor="w", pady=(0, 6))
for value, name in NAMES.items():
    line = ttk.Frame(legend)
    line.pack(anchor="w")
    tk.Frame(line, width=14, height=14, bg=COLORS[value]).pack(side="left", padx=(0, 6))
    ttk.Label(line, text=name).pack(side="left")
ttk.Label(legend, text="Right-click the map to pick up a terrain.").pack(anchor="w", pady=6)
frame = ttk.Frame(page)
frame.pack(side="left", fill="both", expand=True)
canvas = tk.Canvas(frame, highlightthickness=0, cursor="crosshair")
for orient, cmd, key, edge in (("horizontal", canvas.xview, "xscrollcommand", "bottom"),
                               ("vertical", canvas.yview, "yscrollcommand", "right")):
    scroll = ttk.Scrollbar(frame, orient=orient, command=cmd)
    scroll.pack(side=edge, fill="x" if edge == "bottom" else "y")
    canvas.config(**{key: scroll.set})
canvas.pack(fill="both", expand=True)

state, history, brush = {}, [], [None]

def tile(n):
    if n not in state["tiles"]:
        x, y = n % 32 * 16, n // 32 * 16
        part = state["sheet"].crop((x, y, x + 16, y + 16)).resize((32, 32), Image.NEAREST)
        state["tiles"][n] = ImageTk.PhotoImage(part)
    return state["tiles"][n]

def draw_brush():
    sheet_view.delete("pick")
    n = brush[0]
    if n is not None:
        x, y = n % 32 * 16, n // 32 * 16
        sheet_view.create_rectangle(x, y, x + 15, y + 15, outline="red", width=2, tags="pick")

def draw_map():
    canvas.delete("all")
    w, h = state["w"], state["h"]
    state["cells"] = [canvas.create_image(i % w * 32, i // w * 32, image=tile(n), anchor="nw")
                      for i, n in enumerate(state["ids"])]
    if terrain_view.get():
        state["marks"] = [canvas.create_rectangle(i % w * 32 + 2, i // w * 32 + 2, i % w * 32 + 30, i // w * 32 + 30,
                                                  outline=color(n), width=3) for i, n in enumerate(state["ids"])]
    for line in [] if terrain_view.get() else chapter_tab.lines:  # outline units so you can see where they stand
        u = re.match(chapter_tab.UNIT, line.strip())
        if u:
            x, y = int(u[5]) * 32, int(u[6]) * 32
            canvas.create_rectangle(x + 2, y + 2, x + 30, y + 30, outline=map_tab.TINT.get(u[2], "white"), width=2)
    canvas.config(scrollregion=(0, 0, w * 32, h * 32))

def refresh(_=None):
    titles = [chapter_tab.chapter_list.get(k) for k in range(chapter_tab.chapter_list.size())]
    chapter_box.config(values=titles)
    canvas.delete("all")
    sheet_view.delete("all")
    state.clear()
    history.clear()
    n = chapter_tab.chapter[0]
    if n is None:
        status.set("Choose a chapter.")
        return
    chapter_box.set(titles[n])
    try:
        tileset_tab.load()
        loaded = tileset_tab.state
        sheet = loaded["sheet"].copy()
        w, h, ids = map_tab.current_ids()
    except Exception as error:
        status.set(f"Cannot open this map: {error}")
        return
    state.update(chapter=n, sheet=sheet, w=w, h=h, ids=ids, tiles={}, before=None,
                 gfx=bytes(loaded["gfx"]), config=bytearray(loaded["config"]), blank=set(loaded["blank"]), added=False)
    sheet_view.photo = ImageTk.PhotoImage(sheet)
    sheet_view.create_image(0, 0, image=sheet_view.photo, anchor="nw")
    draw_brush()
    draw_map()
    status.set("Changes save when you release the mouse.")

def choose(_=None):
    chapter_tab.chapter_list.selection_clear(0, "end")
    chapter_tab.chapter_list.selection_set(chapter_box.current())
    chapter_tab.choose_chapter()
    brush[0] = None  # tile numbers mean something else in another tileset
    refresh()

def cell(event):
    x, y = int(canvas.canvasx(event.x) // 32), int(canvas.canvasy(event.y) // 32)
    if state and 0 <= x < state["w"] and 0 <= y < state["h"]:
        return y * state["w"] + x

def paint(event):
    i = cell(event)
    if i is None:
        return
    if terrain_view.get():
        n = variant(state["ids"][i])
    else:
        n = brush[0]
    if n is not None and state["ids"][i] != n:
        state["ids"][i] = n
        canvas.itemconfig(state["cells"][i], image=tile(n))
        if terrain_view.get():
            canvas.itemconfig(state["marks"][i], outline=color(n))

def color(n):
    return COLORS.get(state["config"][0x2000 + n], "#9ca3af")

def variant(n):
    """A tile that looks like n and has the chosen terrain, copying n into a blank slot if needed."""
    value = next(k for k, v in NAMES.items() if v == chosen.get())
    config = state["config"]
    if config[0x2000 + n] == value:
        return n
    look = config[n * 8:n * 8 + 8]
    for m in range(1024):
        if m not in state["blank"] and config[0x2000 + m] == value and config[m * 8:m * 8 + 8] == look:
            return m
    if not state["blank"]:
        status.set("No blank tile slots left.")
        return None
    m = min(state["blank"])
    state["blank"].remove(m)
    config[m * 8:m * 8 + 8] = look
    config[0x2000 + m] = value
    x, y = n % 32 * 16, n // 32 * 16
    state["sheet"].paste(state["sheet"].crop((x, y, x + 16, y + 16)), (m % 32 * 16, m // 32 * 16))
    state["tiles"].pop(m, None)
    state["added"] = True
    return m

def start(event):
    if state:
        state["before"] = state["ids"][:]
        paint(event)

def save():
    try:
        if state["added"]:  # the tileset goes first, so the map never points at a missing tile
            status.set("Saving new tiles...")
            page.update_idletasks()
            tileset_tab.write(state["gfx"], bytes(state["config"]))
            state["added"] = False
            map_tab.drawn.clear()
            sheet_view.photo = ImageTk.PhotoImage(state["sheet"])
            sheet_view.delete("all")
            sheet_view.create_image(0, 0, image=sheet_view.photo, anchor="nw")
            draw_brush()
        map_tab.save_map(state["w"], state["h"], state["ids"])
    except Exception as error:
        messagebox.showerror("Map not saved", str(error))
        return False
    status.set("Saved.")
    return True

def finish(_=None):
    before = state.get("before")
    state["before"] = None
    if before is not None and before != state["ids"]:
        if save():
            history.append(before)

def undo():
    if history:
        state["ids"] = history.pop()
        draw_map()
        save()

def pick(event):
    i = cell(event)
    if i is None:
        return
    if terrain_view.get():
        value = state["config"][0x2000 + state["ids"][i]]
        if value in NAMES:
            chosen.set(NAMES[value])
    else:
        brush[0] = state["ids"][i]
        draw_brush()

def switch_view():
    if terrain_view.get():
        sheet_view.pack_forget()
        hint.pack_forget()
        legend.pack(anchor="nw")
    else:
        legend.pack_forget()
        sheet_view.pack()
        hint.pack(anchor="w", pady=6)
    if state:
        draw_map()

def pick_sheet(event):
    x, y = event.x // 16, event.y // 16
    if state and 0 <= x < 32 and 0 <= y < 32:
        brush[0] = y * 32 + x
        draw_brush()

ttk.Button(bar, text="Undo", command=undo).pack(side="left", padx=8)
ttk.Checkbutton(bar, text="Terrain view", variable=terrain_view, command=switch_view).pack(side="left", padx=(0, 8))
ttk.Label(bar, textvariable=status).pack(side="left")
chapter_box.bind("<<ComboboxSelected>>", choose)
canvas.bind("<Button-1>", start)
canvas.bind("<B1-Motion>", paint)
canvas.bind("<ButtonRelease-1>", finish)
canvas.bind("<Button-2>" if core.root.tk.call("tk", "windowingsystem") == "aqua" else "<Button-3>", pick)
sheet_view.bind("<Button-1>", pick_sheet)
page.bind("<Map>", refresh)
