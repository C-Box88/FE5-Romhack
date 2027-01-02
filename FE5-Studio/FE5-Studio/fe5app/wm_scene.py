"""World map story scenes: place markers and portraits on a preview of the map."""
import re
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk, messagebox
from . import core, chapter_tab, talk_tab, map_tab, worldmap_tab, step_editor, added_content

SCENE = re.compile(r"eventChapter\w+WorldMapEvents")
DRAW = re.compile(r"\s*macroWMDrawSpecialMarker \[(\d+), (\d+)\], WMMarkerTable\.(\w+)")
CAMERA = re.compile(r"\s*(SCROLL_CAMERA_COORDS|SET_CAMERA_POSITION)\s*\[(\d+),\s*(\d+)\]")
TRAILS = ["Marker%s" % n for n in ("00", "01", "03", "04", "05", "06", "07", "08", "09", "0A")]  # 02 crashes the game
NAMES = {"Crown": "Crown", "Circle": "Circle", **{t: f"Dotted trail {k + 1}" for k, t in enumerate(TRAILS)}}
CYCLE = lambda kind: "aOAMPaletteBuffer.aPalette5" if kind in TRAILS else "aBGPaletteBuffer.aPalette6"

def in_scene():
    return bool(SCENE.fullmatch(chapter_tab.titles.get(chapter_tab.block_box.get(), "")))

def world_image():
    """(picture, width, height in tiles) of the world map as it will be built."""
    folder = core.project / "graphics/custom_worldmap"
    row, config, palette, w, h = worldmap_tab.original()
    if (folder / "map.bin").exists():
        load = lambda n: bytes(core.rp.decompress((folder / n).read_bytes(), 0, bytearray())[0])
        return map_tab.draw_map((folder / "colors.bin").read_bytes(), 0, load("art.bin"), load("layout.bin"), 0, load("map.bin"))
    rom, shift, _ = map_tab.battle_art.rom_data()
    gfx, layout, colors, data = (int(v.strip("$"), 16) for v in row[1:5])
    return map_tab.draw_map(rom, shift, map_tab.unpack(gfx), map_tab.unpack(layout), colors, map_tab.unpack(data))

_chapter_view = step_editor.view_image
step_editor.view_image = lambda: world_image() if in_scene() else _chapter_view()

def trail_dots():
    text = (core.project / "asm/WMMarkers.asm").read_text(encoding="utf-8")
    dots = {}
    for n, x, y in re.findall(r"WMSpecialMarker(0\w)Coordinates\d?\s*(?::=|\.\.=)\s*\[\(\s*(-?\d+),\s*(-?\d+)\)\]", text):
        dots.setdefault("Marker" + n, []).append((int(x), int(y)))
    return dots

def camera_at(at):
    """Top left screen pixel of the camera when step `at` runs."""
    _, w, h = world_image()
    for line in reversed(chapter_tab.lines[chapter_tab.span[0]:at]):
        if m := CAMERA.match(line):
            x, y = step_editor.view_corner(int(m[2]), int(m[3]), step_editor.CAMERA_OFFSET[m[1]], w, h)
            return x * 16, y * 16
    return 0, 0

def preview(win, at):
    """The map with the camera frame. Returns (canvas, scale, camera corner)."""
    img, _, _ = world_image()
    k = 2 if img.height * 2 < win.winfo_screenheight() - 260 else 1
    left, top = camera_at(at)
    canvas = tk.Canvas(win, width=img.width * k, height=img.height * k, highlightthickness=0, cursor="crosshair",
                       bg=chapter_tab.steps.cget("bg"))
    canvas.pack(padx=8, pady=8)
    canvas.photo = ImageTk.PhotoImage(img.resize((img.width * k, img.height * k), Image.NEAREST))
    canvas.create_image(0, 0, image=canvas.photo, anchor="nw")
    canvas.create_rectangle(left * k, top * k, (left + 256) * k, (top + 224) * k, outline="#facc15", width=2)
    return canvas, k, (left, top)

def modal(win):
    win.transient(core.root)
    win.grab_set()

def put(at, new):
    chapter_tab.lines[at:at] = ["          " + x for x in new]
    chapter_tab.dirty["events"] = True
    step_editor.save_events()

# ---- Markers ----
def marker_window(at, editing=False):
    old = DRAW.match(chapter_tab.lines[at]) if editing else None
    dots = trail_dots()
    win = core.window("World map marker")
    kind = tk.StringVar(value=NAMES.get(old[3], "Crown") if old else "Crown")
    ttk.Combobox(win, textvariable=kind, values=list(NAMES.values()), state="readonly").pack(pady=(8, 0))
    canvas, k, (left, top) = preview(win, at)
    key = lambda: next(n for n, v in NAMES.items() if v == kind.get())
    # spot is kept in map pixels; crowns and circles are written relative to the screen, trails are not
    if old:
        x, y = int(old[1]), int(old[2])
        spot = [x, y] if old[3] in TRAILS else [x + left, y + top]
    else:
        spot = [left + 128, top + 112]

    def draw(*_):
        canvas.delete("mark")
        x, y = spot[0] * k, spot[1] * k
        name = key()
        if name in TRAILS:
            for dx, dy in dots.get(name, []):
                canvas.create_oval(x + dx * k, y + dy * k, x + (dx + 7) * k, y + (dy + 7) * k, fill="#ef4444", tags="mark")
        elif name == "Crown":
            points = [(0, 14), (0, 3), (4, 8), (8, 1), (12, 8), (16, 3), (16, 14)]
            canvas.create_polygon([v for a, b in points for v in (x + a * k, y + b * k)], fill="#facc15", outline="black", tags="mark")
        else:
            canvas.create_oval(x - 4 * k, y - 4 * k, x + 12 * k, y + 12 * k, outline="#ef4444", width=3, tags="mark")

    def move(event):
        x, y = event.x // k, event.y // k
        if key() not in TRAILS:     # these stay on screen, on the 8 pixel grid
            x = left + max(0, min((x - left) // 8 * 8, 240))
            y = top + max(0, min((y - top) // 8 * 8, 208))
        spot[:] = [x, y]
        draw()

    canvas.bind("<Button-1>", move)
    canvas.bind("<B1-Motion>", move)
    kind.trace_add("write", draw)

    def ok():
        name = key()
        x, y = spot if name in TRAILS else (spot[0] - left, spot[1] - top)
        if x < 0 or y < 0:
            return messagebox.showinfo("Marker", "Click a spot on the map.", parent=win)
        command = f"macroWMDrawSpecialMarker [{x}, {y}], WMMarkerTable.{name}, 0"
        if name in TRAILS:
            command += ", " + CYCLE(name)
        cycle = f"macroWMSetCyclePalette 0, {CYCLE(name)}"
        win.destroy()
        if old:
            for i in range(at - 1, max(at - 4, -1), -1):
                if "macroWMSetCyclePalette" in chapter_tab.lines[i]:
                    chapter_tab.lines[i] = "          " + cycle
                    break
            chapter_tab.lines[at] = "          " + command
            put(at, [])
        else:
            put(at, [cycle, command])
    ttk.Label(win, text="Click or drag on the map. The yellow frame is what the screen shows at this step.").pack()
    ttk.Button(win, text="OK", command=ok).pack(pady=8)
    draw()
    modal(win)

def remove_marker(at):
    drawn = next((m for l in reversed(chapter_tab.lines[chapter_tab.span[0]:at]) if (m := DRAW.match(l))), None)
    if not drawn:
        return messagebox.showinfo("Marker", "There is no marker before this step.")
    put(at, ["macroWMClearSpecialMarker 0", f"macroWMClearCyclePalette {CYCLE(drawn[3])}"])

# ---- Portraits (these live inside the conversation) ----
def boxes(label):
    """Text boxes of a conversation as (first line, first text line, words)."""
    key = next(k for k, i in talk_tab.talks.items() if talk_tab.words[i].strip() == label)
    a, z = talk_tab.body_range(key)
    out, start = [], a
    for i in range(a, z):
        if re.match(r"\s*\.byte (WaitForA|EndText)\b", talk_tab.words[i]):
            texts = [j for j in range(start, i) if talk_tab.TEXT.match(talk_tab.words[j])]
            if texts:
                out.append((start, texts[0], " ".join(talk_tab.TEXT.match(talk_tab.words[j])[1] for j in texts)))
            start = i + 1
    return out

def shown_before(label, end):
    """{slot: (portrait number, x, y)} on screen once the lines before `end` have run."""
    seen, words = {}, talk_tab.words
    for i in range(boxes(label)[0][0], end):
        if re.match(r"\s*\.word LoadPortraitalt_1\b", words[i]):
            who, spot = (int(re.search(r"\$(\w+)", words[i + n])[1], 16) for n in (2, 3))
            seen[who >> 8] = (who & 255, spot & 255, spot >> 8)
        elif re.match(r"\s*\.word ClearPortraitalt\b", words[i]):
            seen.pop(int(re.search(r"\$(\w+)", words[i + 2])[1], 16), None)
    return seen

def portrait_window(at, remove=False):
    lines, (a, z) = chapter_tab.lines, chapter_tab.span
    talks = [(i, m[1]) for i in range(a, z) if (m := re.search(r"macroASMCWMDialogue (\w+)", lines[i]))]
    if not talks:
        return messagebox.showinfo("Portrait", "This scene has no conversation to put a portrait in.")
    step, label = next((t for t in talks if t[0] >= at), talks[-1])
    if not boxes(label):
        return messagebox.showinfo("Portrait", "That conversation has no text boxes.")
    win = core.window("Remove a portrait" if remove else "Show a portrait")
    bar = ttk.Frame(win)
    bar.pack(pady=(8, 0))
    line, who, slot = tk.StringVar(), tk.StringVar(), tk.StringVar(value="0")
    choices = [f"{n + 1}. {b[2][:50]}" for n, b in enumerate(boxes(label))]
    line.set(choices[0])
    ttk.Label(bar, text="Before line").pack(side="left")
    ttk.Combobox(bar, textvariable=line, values=choices, state="readonly", width=44).pack(side="left", padx=4)
    if not remove:
        ttk.Combobox(bar, textvariable=who, values=sorted(talk_tab.speakers), state="readonly", width=20).pack(side="left", padx=4)
        who.set(sorted(talk_tab.speakers)[0])
    ttk.Label(bar, text="Slot").pack(side="left")
    ttk.Combobox(bar, textvariable=slot, values=["0", "1", "2"], state="readonly", width=3).pack(side="left", padx=4)
    canvas, k, (left, top) = preview(win, step)
    spot = [2, 2]   # screen position in 8 pixel tiles
    box = lambda: boxes(label)[choices.index(line.get())]

    def face(number, x, y, tag, color):
        picture = core.face(list(core.portraits)[number], k)
        px, py = (left + x * 8) * k, (top + y * 8) * k
        canvas.create_image(px, py, image=picture, anchor="nw", tags="face")
        canvas.create_rectangle(px, py, px + 48 * k, py + 64 * k, outline=color, width=2, tags="face")
        canvas.create_text(px + 4, py + 4, anchor="nw", text=tag, fill=color, tags="face")

    def draw(*_):
        canvas.delete("face")
        for s, (number, x, y) in shown_before(label, box()[1]).items():
            face(number, x, y, str(s), "#ef4444" if remove and str(s) == slot.get() else "white")
        if not remove:
            face(talk_tab.number_for(talk_tab.speakers[who.get()]), *spot, slot.get(), "#facc15")

    def move(event):
        spot[:] = [max(0, min((event.x // k - left) // 8, 26)), max(0, min((event.y // k - top) // 8, 20))]
        draw()

    if not remove:
        canvas.bind("<Button-1>", move)
        canvas.bind("<B1-Motion>", move)
    for var in (line, who, slot):
        var.trace_add("write", draw)

    def save(new_lines, at_line):
        talk_tab.words[at_line:at_line] = new_lines
        talk_tab.index_talks()
        talk_tab.save_dialogue()
        talk_tab.show_talk()
        draw()

    def ok():
        if remove:
            if int(slot.get()) not in shown_before(label, box()[1]):
                return messagebox.showinfo("Portrait", "Nothing is in that slot at this line.", parent=win)
            new = ["\t.word ClearPortraitalt", "\t.long $82937A", f"\t.word ${int(slot.get()):04X}"]
        else:
            number = talk_tab.number_for(talk_tab.speakers[who.get()])
            new = ["\t.word LoadPortraitalt_1", "\t.long LoadPortraitalt_2",
                   f"\t.word ${int(slot.get()) << 8 | number:04X}", f"\t.word ${spot[1] << 8 | spot[0]:04X}"]
        save(new, box()[1])
        win.destroy()

    def clear_line():
        """Take out the portrait changes made before the chosen line."""
        start, text, _ = box()
        drop, i = [], start
        while i < text:
            size = 4 if "LoadPortraitalt_1" in talk_tab.words[i] else 3 if "ClearPortraitalt" in talk_tab.words[i] else 0
            drop += range(i, i + size)
            i += size or 1
        for i in reversed(drop):
            del talk_tab.words[i]
        save([], 0)
    ttk.Label(win, text="White: already on screen." + ("" if remove else " Click the map to place the new one.")).pack()
    buttons = ttk.Frame(win)
    buttons.pack(pady=8)
    ttk.Button(buttons, text="OK", command=ok).pack(side="left", padx=4)
    ttk.Button(buttons, text="Undo this line's portrait changes", command=clear_line).pack(side="left", padx=4)
    draw()
    modal(win)

# ---- Hooking into the Events page ----
TOOLS = {
    "Map marker": ("World map: place a crown, circle or dotted trail.", marker_window),
    "Remove map marker": ("World map: take the marker away.", remove_marker),
    "Map portrait appears": ("World map: show a portrait at a line of the next conversation.", portrait_window),
    "Map portrait leaves": ("World map: remove a portrait at a line.", lambda at: portrait_window(at, True)),
}
for name, (help_, _) in TOOLS.items():
    added_content.COMMANDS[name] = (help_, [], [])
    added_content.palette.insert("end", name)
added_content.palette.config(height=len(added_content.COMMANDS))

_insert = added_content.insert_command
def insert_command(name, position):
    if name not in TOOLS:
        return _insert(name, position)
    if not in_scene():
        return messagebox.showinfo(name, "Open the World map story scene first.")
    try:
        TOOLS[name][1](chapter_tab.span[0] + min(position, chapter_tab.span[1] - chapter_tab.span[0]))
    except Exception as error:
        messagebox.showerror(name, str(error))
added_content.insert_command = insert_command

def edit(i, text):
    """Double-clicking a marker step reopens the map."""
    if DRAW.match(text) and in_scene():
        marker_window(chapter_tab.span[0] + i, editing=True)
        return True

step_editor.hooks.append(edit)

_pretty, _title = chapter_tab.pretty, chapter_tab.title

def pretty(line):
    if m := DRAW.match(line):
        return f"Marker: {NAMES.get(m[3], m[3])} at {m[1]}, {m[2]}"
    if "macroWMClearSpecialMarker" in line:
        return "Marker: remove"
    return _pretty(line)

def title(label, kind):
    if SCENE.fullmatch(label) and not chapter_tab.own_name(label):
        return f"{kind}: World map story"
    return _title(label, kind)

chapter_tab.pretty, chapter_tab.title = pretty, title
