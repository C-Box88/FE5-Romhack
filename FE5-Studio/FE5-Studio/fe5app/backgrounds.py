"""Dialogue backgrounds: choose, preview and apply them from the Dialogue tab."""
from PIL import Image
from PIL import ImageTk
from tkinter import messagebox
from tkinter import ttk
import re
import tkinter as tk
from . import core, battle_art, chapter_tab, talk_tab, added_content, step_editor

# Compressed art for each background, from the table at $8CC6DC:
# front tiles, back tiles, front tilemap, back tilemap, colours. (A fifth entry repeats the first.)
ART = {1: (0xF08DBF, 0xF09E49, 0xF0A57F, 0xF0A6AE, 0xF0A773),
       2: (0xF0A7F5, 0xF0B31C, 0xF0B899, 0xF0BA58, 0xF0BB0E),
       3: (0xF0BB7F, 0xF0D14E, 0xF0E95C, 0xF0EAD0, 0xF0EBD6),
       4: (0xBF8887, 0xF09E49, 0xBF9A2B, 0xF0A6AE, 0xBF9BD6)}
NONE, TO_MAP, BLACK, KEEP = "None (on the map)", "Return to the map", "Stay black", "As written"

STEP = r"\s*(?i:DIALOGUE|macroDialogueWithBG)\s+{}\b"
WITH_BG = r"(?i)(\s*macroDialogueWithBG\s+\w+\s*,\s*)(\d+)"

def steps_of(lines_, label):
    return [i for i, l in enumerate(lines_) if re.match(STEP.format(label), l)]

def ending_of(lines_, i):
    """(line after the step and its closing commands, TO_MAP, BLACK or None if it has none of its own)."""
    code = lambda k: " ".join(lines_[k].split(";")[0].split()) if k < len(lines_) else ""
    def after(k):
        k += 1
        while k < len(lines_) and not code(k):
            k += 1
        return k
    filler = r"YIELD$|HALT_UNTIL_WORD_SKIPPABLE wDialogueEngineStatus, \$0000$"
    def skip(k):  # waiting commands that may sit between the scene's parts
        while re.match(filler, code(k)):
            k = after(k)
        return k
    j = after(i)
    if not re.match(WITH_BG, lines_[i]):
        return (j + 1 if code(j) == "YIELD" else i + 1), None
    j = skip(j)
    if code(j) == "CALL_ASM_LOOP rlASMCDialogueWithBGEnd":
        end, mode = j + 1, TO_MAP
        wanted = (r"YIELD$", r"HALT_UNTIL_BYTE_SKIPPABLE bBufferINIDISP, (INIDISP_Setting\(false, 15\)|\$0F)$")
    else:
        if code(j).startswith("FADE_OUT"):
            j = skip(after(j))
        if code(j) != "CALL_ASM_LOOP rlASMCDialogueWithBGEndFadeOut":
            return i + 1, None
        end, mode = j + 1, BLACK
        wanted = (r"YIELD$", r"STORE_BYTE bBufferINIDISP, (INIDISP_Setting\(false, 0\)|\$00)$")
    for pattern in wanted:
        j = after(end - 1)
        if re.match(pattern, code(j)):
            end = j + 1
    return end, mode

def shares_ending(lines_, i):
    """Is this step closed by commands further down that another branch also uses?"""
    for l in lines_[i + 1:]:
        if re.match(r"\s*END\d\b", l):
            return False
        if "rlASMCDialogueWithBGEnd" in l.split(";")[0]:
            return True
    return False

def commands(label, number, mode):
    if not number:
        return [f"DIALOGUE {label}", "YIELD"]
    show = [f"macroDialogueWithBG {label}, {number}"]
    if mode == BLACK:
        return show + ["YIELD", "HALT_UNTIL_WORD_SKIPPABLE wDialogueEngineStatus, $0000", "FADE_OUT 1", "YIELD", "CALL_ASM_LOOP rlASMCDialogueWithBGEndFadeOut",
                       "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)"]
    return show + ["CALL_ASM_LOOP rlASMCDialogueWithBGEnd", "YIELD",
                   "HALT_UNTIL_BYTE_SKIPPABLE bBufferINIDISP, INIDISP_Setting(false, 15)"]

def set_background(lines_, label, number, mode):
    """Rewrite every step that plays this conversation. number is None for no background."""
    new = lines_[:]
    for i in reversed(steps_of(new, label)):
        end, old = ending_of(new, i)
        has_bg = re.match(WITH_BG, new[i])
        if not has_bg and not number:
            continue
        if has_bg and number and mode in (old, KEEP):  # only the picture changes
            new[i] = re.sub(WITH_BG, lambda m: m[1] + str(number), new[i])
            continue
        if has_bg and old is None and shares_ending(new, i):
            raise ValueError("This conversation shares its ending with another branch. You can change its picture, "
                             "but change the rest under Events > Edit as text.")
        new[i:end] = ["          " + c for c in commands(label, number, mode)]
    lines_[:] = new

# ---- Pictures ----
pictures = {}

def compose(front, back, front_map, back_map, colors):
    """Draw the 256 x 224 screen from the five unpacked blocks."""
    tiles = front[:0x2000].ljust(0x2000, b"\0") + back
    word = lambda d, k: d[k * 2] | d[k * 2 + 1] << 8
    def color(n):
        w = word(colors, n) if n * 2 + 1 < len(colors) else 0
        return (w & 31) << 3, (w >> 5 & 31) << 3, (w >> 10 & 31) << 3, 255
    img = Image.new("RGBA", (256, 224), (0, 0, 0, 255))
    layers = ((back_map, 0x100, 352), (front_map, 0, 896))  # the game loads 11 rows of the back layer
    for priority in (0, 1):
        for tilemap, base, count in layers:
            for k in range(min(count, len(tilemap) // 2)):
                entry = word(tilemap, k)
                if entry >> 13 & 1 != priority:
                    continue
                at = ((entry & 0x3FF) + base) * 32
                raw = tiles[at:at + 32]
                if len(raw) < 32:
                    continue
                tile = Image.new("RGBA", (8, 8))
                for y in range(8):
                    for x in range(8):
                        v = sum((raw[p // 2 * 16 + y * 2 + p % 2] >> (7 - x) & 1) << p for p in range(4))
                        if v:
                            tile.putpixel((x, y), color((entry >> 10 & 7) * 16 + v))
                if entry & 0x4000:
                    tile = tile.transpose(Image.FLIP_LEFT_RIGHT)
                if entry & 0x8000:
                    tile = tile.transpose(Image.FLIP_TOP_BOTTOM)
                img.alpha_composite(tile, (k % 32 * 8, k // 32 * 8))
    return img

def picture(number):
    """The background as a picture, or None if it cannot be read."""
    if number not in pictures:
        try:
            rom, shift, _ = battle_art.rom_data()
            built = core.project / "fe5trans.sfc"  # has anything the build adds
            if built.exists():
                rom = built.read_bytes()
            unpacked = [bytes(core.rp.decompress(rom, battle_art.off(a) + shift, bytearray())[0]) for a in ART[number]]
            pictures[number] = compose(*unpacked)
        except Exception:
            pictures[number] = None
    return pictures[number]

def used_in(number):
    found = []
    for path in chapter_tab.files:
        if re.search(rf"(?i)macroDialogueWithBG\s+\w+\s*,\s*{number}\b", path.read_text(encoding="utf-8")):
            found.append(path.stem.replace("Chapter", "").lstrip("0"))
    return ", ".join(found[:6]) + ("..." if len(found) > 6 else "")

# ---- Dialogue tab ----
row = ttk.Frame(talk_tab.editor)
row.grid(row=5, column=1, columnspan=3, sticky="w", pady=(6, 0))
choice, after_var = tk.StringVar(value=NONE), tk.StringVar(value=TO_MAP)
shown_mode = [TO_MAP]
names = [NONE] + [f"Background {n}" for n in ART]
ttk.Label(row, text="Background:").pack(side="left")
box = ttk.Combobox(row, textvariable=choice, values=names, state="readonly", width=18)
box.pack(side="left", padx=4)
ttk.Button(row, text="Pick by picture...", command=lambda: pick_background()).pack(side="left")
ttk.Label(row, text="  Afterwards:").pack(side="left")
after_box = ttk.Combobox(row, textvariable=after_var, values=[TO_MAP, BLACK], state="readonly", width=18)
after_box.pack(side="left", padx=4)
apply_button = ttk.Button(row, text="Apply background", command=lambda: apply())
apply_button.pack(side="left")
note = ttk.Label(talk_tab.editor, wraplength=600)
note.grid(row=6, column=1, columnspan=3, sticky="w")

def number_chosen():
    return names.index(choice.get()) if choice.get() in names else 0

def current_label():
    key = talk_tab.talk_box.get()
    return talk_tab.words[talk_tab.talks[key]].strip() if key in talk_tab.talks else None

def preview(*_):
    """Put the chosen picture behind the portraits in the 'As it looks in game' box."""
    img = picture(number_chosen()) if number_chosen() else None
    talk_tab.backdrop[0] = ImageTk.PhotoImage(img.resize((336, 300), Image.NEAREST)) if img else None
    picked = talk_tab.talk.curselection()
    talk_tab.draw_stage(talk_tab.shown_at[picked[0]] if picked else None)

def show(*_):
    label = current_label()
    found = steps_of(chapter_tab.lines, label) if label else []
    number, mode, choices = 0, TO_MAP, [TO_MAP, BLACK]
    if found:
        i = found[0]
        if m := re.match(WITH_BG, chapter_tab.lines[i]):
            number = int(m[2]) if int(m[2]) in ART else 1
            mode = ending_of(chapter_tab.lines, i)[1]
            if mode is None:
                mode, choices = KEEP, [KEEP] + choices
        else:  # a new background in an ending should normally leave the screen black
            block = next((n for n, (a, b) in chapter_tab.blocks.items() if a <= i < b), "")
            mode = BLACK if "Ending" in block else TO_MAP
    choice.set(names[number])
    after_var.set(mode)
    shown_mode[0] = mode
    after_box.config(values=choices)
    apply_button.state(["!disabled" if found else "disabled"])
    note.config(text="" if found else "No event step in this chapter plays this conversation (houses, world map and "
                "battle quotes cannot take a background here). Add a Show conversation step first.")
    preview()

def apply():
    label = current_label()
    if not label:
        return
    saved, before = chapter_tab.lines[:], added_content.room_left()
    mode = after_var.get()
    if mode == shown_mode[0] and any(re.match(WITH_BG, chapter_tab.lines[i]) for i in steps_of(chapter_tab.lines, label)):
        mode = KEEP  # only the picture was changed, so leave every ending as it is
    try:
        set_background(chapter_tab.lines, label, number_chosen(), mode)
        if added_content.room_left() < 0 and added_content.room_left() < before:
            raise ValueError("The original chapters have no room for another background.")
    except ValueError as error:
        chapter_tab.lines[:] = saved
        messagebox.showerror("Background", str(error))
        return
    chapter_tab.dirty["events"] = True
    step_editor.save_events()
    show()

def pick_background():
    win = core.window("Choose a background")
    def done(number):
        choice.set(names[number])
        preview()
        win.destroy()
    for k, number in enumerate(ART):
        img = picture(number)
        shown = ImageTk.PhotoImage(img or Image.new("RGB", (256, 224), "gray"))
        where = used_in(number)
        text = f"Background {number}" + (f"  (chapters {where})" if where else "") + ("" if img else "\nNo preview")
        button = ttk.Button(win, text=text, image=shown, compound="top", command=lambda n=number: done(n))
        button.photo = shown
        button.grid(row=k // 2, column=k % 2, padx=6, pady=6)
    ttk.Button(win, text="No background", command=lambda: done(0)).grid(row=2, column=0, columnspan=2, pady=6)
    ttk.Label(win, text="Choose, then press Apply background.").grid(row=3, column=0, columnspan=2, pady=(0, 6))
    win.transient(core.root)

box.bind("<<ComboboxSelected>>", preview, add="+")
talk_tab.after_show.append(show)
chapter_tab.subtabs.bind("<<NotebookTabChanged>>", lambda e: chapter_tab.subtabs.index("current") == 2 and show(), add="+")
