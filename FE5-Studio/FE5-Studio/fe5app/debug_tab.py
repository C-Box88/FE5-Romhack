"""Sound test, play chapter and renaming."""
from tkinter import messagebox
from tkinter import simpledialog
from tkinter import ttk
import json
import os
import re
import shutil
import tkinter as tk
from . import core, people_tab, chapter_tab, talk_tab, map_tab, added_content, flow_tab, places, unit_info, chapter_setup, step_editor
from ._later import later
# defined further on; only used once the program is running
toolbar = later("toolbar")

# ---- Debug ----
dpage = ttk.Frame(core.tabs, padding=8)
core.tabs.add(dpage, text="Debug")
ttk.Label(dpage, wraplength=900, text="Hear in game builds sound_test.sfc and opens it. Start a new game and "
          "don't skip: your choice plays as Chapter 1's opening begins. Your files and ROM are put back.").pack(anchor="w")
dbar = ttk.Frame(dpage)
dbar.pack(side="bottom", fill="x", pady=6)
dmiddle = ttk.Frame(dpage)
dmiddle.pack(fill="both", expand=True, pady=6)
sounds = tk.Listbox(dmiddle, exportselection=False)
core.scrolled(sounds)
core.lists.append(sounds)
codes_shown = []
kind_var, code_var = tk.StringVar(value="Music"), tk.StringVar()
COMMAND = {"Music": "SET_MUSIC", "Sound": "PLAY_SOUND_FORCED"}

def list_sounds(_=None):
    used = {}
    for f in chapter_tab.files:
        for command, code in re.findall(r"(SET_MUSIC|PLAY_SOUND_FORCED)\s+(\$\w+)", f.read_text(encoding="utf-8")):
            used.setdefault((command, code), set()).add(f.stem.replace("Chapter", "ch"))
    for key in chapter_tab.names:  # codes named here but not used by a chapter
        command, code = key.split("$")
        used.setdefault((command, "$" + code), set())
    codes_shown[:] = sorted(used, key=lambda k: (k[0] != "SET_MUSIC", int(k[1][1:], 16)))
    sounds.delete(0, "end")
    for command, code in codes_shown:
        kind = "Music" if command == "SET_MUSIC" else "Sound"
        sounds.insert("end", f"{kind} {code}   {chapter_tab.names.get(command + code, '(unnamed)')}   "
                             f"{', '.join(sorted(used[command, code])[:6])}")

def pick_sound(_=None):
    if sounds.curselection():
        command, code = codes_shown[sounds.curselection()[0]]
        kind_var.set("Music" if command == "SET_MUSIC" else "Sound")
        code_var.set(code)

def chosen_code():
    text = code_var.get().strip().lstrip("$").upper()
    if not re.fullmatch(r"[0-9A-F]{1,4}", text):
        messagebox.showerror("Code", "Pick a row, or type a hex code such as 39 or 00E0.")
        return None
    width = 2 if kind_var.get() == "Music" else 4
    return COMMAND[kind_var.get()], "$" + text.zfill(width)

def name_sound():
    found_ = chosen_code()
    if found_:
        new = simpledialog.askstring("Name", "Name for " + found_[1], initialvalue=chapter_tab.names.get("".join(found_), ""))
        if new is not None:
            chapter_tab.names["".join(found_)] = new
            core.CONFIG.write_text(json.dumps(core.cfg))
            list_sounds()

def test_event(command, code):
    """Return Chapter 1's event text with the chosen sound put first."""
    path = core.project / "events/Chapter01.event"
    original = path.read_bytes()
    text = original.decode("utf-8")
    m = re.search(r"^\s*_OpeningEvent\b.*\n", text, re.M)
    if not m:
        raise ValueError("Chapter 1's opening event was not found.")
    new = [f"{command} {code}", "YIELD"] + ["PAUSE_SKIPPABLE 255"] * 4
    added = "".join("          " + x + "\n" for x in new)
    return path, original, (text[:m.end()] + added + text[m.end():]).encode("utf-8")

def audition():
    found_ = chosen_code()
    if not found_:
        return
    rom, test = core.project / "fe5trans.sfc", core.project / "sound_test.sfc"
    old_rom = rom.read_bytes() if rom.exists() else None
    try:
        path, original, patched = test_event(*found_)
        try:
            path.write_bytes(patched)
            rom.unlink(missing_ok=True)
            errors = toolbar.run_build()
            if errors or not rom.exists():
                raise ValueError("\n".join(errors[:8]) or "No ROM was produced. See log.txt.")
            shutil.copy(rom, test)
        finally:
            path.write_bytes(original)
            if old_rom is not None:
                rom.write_bytes(old_rom)
        os.startfile(test)
    except Exception as error:
        messagebox.showerror("Sound test", str(error))

sounds.bind("<<ListboxSelect>>", pick_sound)
ttk.Combobox(dbar, textvariable=kind_var, values=list(COMMAND), state="readonly", width=8).pack(side="left")
ttk.Label(dbar, text="  Code $").pack(side="left")
ttk.Entry(dbar, textvariable=code_var, width=8).pack(side="left", padx=4)
ttk.Button(dbar, text="Name it", command=name_sound).pack(side="left", padx=4)
ttk.Button(dbar, text="Hear in game", command=audition).pack(side="left")
list_sounds()
core.tabs.bind("<<NotebookTabChanged>>", list_sounds, add="+")
core.tabs.bind("<<NotebookTabChanged>>", lambda e: talk_tab.find_speakers(), add="+")

# ---- Play one chapter ----
def jump_text(text, stem):
    """Chapter 1's events, changed to load its party and then finish straight into another chapter."""
    m = re.search(r"(?m)^[ \t]*_OpeningEvent\b[^\n]*\n", text)
    if not m:
        raise ValueError("Chapter 1's opening event was not found.")
    new = []
    if re.search(r"(?m)^[ \t]*_LeifUnitGroup\b[^\n]*\n[ \t]*UNIT[ \t]+\w+,", text):
        new += ["LOAD_GROUP eventChapter01Data._LeifUnitGroup", "WAIT_MOVE", "YIELD"]
    # ending a chapter moves on to the next one, so name the one before the target
    new += [f"STORE_WORD wCurrentChapter, {stem} - 1", "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)",
            "FADE_OUT $01", "YIELD", "CALL_ASM_LOOP rlASMCChapterEnd", "END1"]
    return text[:m.end()] + "".join("          " + x + "\n" for x in new) + text[m.end():]

def play_chapter():
    if chapter_tab.chapter[0] is None:
        return
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    try:
        chapter_tab.rename_chapter()
        people_tab.save_chars()
        if chapter_tab.dirty["events"]:
            step_editor.save_events()
        if chapter_tab.dirty["dialogue"]:
            talk_tab.save_dialogue()
        rom, test = core.project / "fe5trans.sfc", core.project / "chapter_test.sfc"
        old_rom = rom.read_bytes() if rom.exists() else None
        path = core.project / "events/Chapter01.event"
        original = path.read_bytes()
        try:
            if stem != "Chapter01":
                path.write_bytes(jump_text(original.decode("utf-8"), stem).encode("utf-8"))
            rom.unlink(missing_ok=True)
            errors = toolbar.run_build()
            if errors or not rom.exists():
                raise ValueError("\n".join(errors[:8]) or "No ROM was produced. See log.txt.")
            shutil.copy(rom, test)
        finally:
            path.write_bytes(original)
            if old_rom is not None:
                rom.write_bytes(old_rom)
        os.startfile(test)
    except Exception as error:
        messagebox.showerror("Play this chapter", str(error))

ttk.Button(chapter_setup.chapter_buttons, text="Play this chapter", command=play_chapter).pack(side="left")

# ---- Renaming events and conversations ----
def rename(label, kind):
    """kind is "Scene" or "Talk". A blank name brings the original back."""
    current_name = chapter_tab.own_name(label)
    if not current_name:
        if kind == "Talk":
            key = next(k for k, at in talk_tab.talks.items() if talk_tab.words[at].strip() == label)
            current_name = key.split(": ", 1)[1]
        else:
            current_name = chapter_tab.title(label, kind).split(": ", 1)[1]
    new = simpledialog.askstring("Rename", "New name (leave blank for the original):", initialvalue=current_name)
    if new is None:
        return
    new = " ".join(new.split())
    taken = {chapter_tab.own_name(talk_tab.words[at].strip()) or k.split(": ", 1)[1] for k, at in talk_tab.talks.items() if talk_tab.words[at].strip() != label}
    taken |= {chapter_tab.title(n, "Scene").split(": ", 1)[1] for n in chapter_tab.blocks if n != label}
    if new and new.lower() in {t.lower() for t in taken}:
        messagebox.showerror("Rename", "Something else in this chapter already has that name.")
        return
    key = f"{chapter_tab.files[chapter_tab.chapter[0]].stem}/{label}"
    if new and new != current_name:
        chapter_tab.own_names[key] = new
    elif not new:
        chapter_tab.own_names.pop(key, None)
    chapter_tab.keep_own_names()
    open_talk = talk_tab.words[talk_tab.talks[talk_tab.talk_box.get()]].strip() if talk_tab.talk_box.get() in talk_tab.talks else None
    talk_tab.index_talks()
    talk_tab.talk_box.config(values=list(talk_tab.talks))
    talk_tab.talk_box.set(next((k for k, at in talk_tab.talks.items() if talk_tab.words[at].strip() == open_talk), ""))
    if chapter_tab.subtabs.index("current") in (0, 1):
        chapter_tab.show_blocks(chapter_tab.titles.get(chapter_tab.block_box.get()))
        if chapter_tab.subtabs.index("current") == 1:
            flow_tab.draw_flow()
    map_tab.group_pick.set("")  # the map's group list holds titles, which just changed

def rename_group():
    name = chapter_tab.titles.get(chapter_tab.block_box.get())
    if name:
        rename(name, "Units")

def rename_talk():
    if talk_tab.talk_box.get() in talk_tab.talks:
        rename(talk_tab.words[talk_tab.talks[talk_tab.talk_box.get()]].strip(), "Talk")

def rename_selected():
    """The event or conversation picked in the list, else the scene in the dropdown."""
    picked = flow_tab.flow_info.get(flow_tab.flow.focus()) if flow_tab.flow.selection() and flow_tab.flow.focus() in flow_tab.flow.selection() else None
    kind, value = picked or ("scene", chapter_tab.titles.get(chapter_tab.block_box.get()))
    if kind == "talk":
        rename(talk_tab.words[talk_tab.talks[value]].strip(), "Talk")
    elif value:
        rename(value, "Scene")

def rename_clicked(event):
    node = flow_tab.flow.identify_row(event.y)
    if node in flow_tab.flow_info:
        flow_tab.flow.selection_set(node)
        flow_tab.flow.focus(node)
        rename_selected()

ttk.Button(talk_tab.top, text="Rename...", command=rename_talk).pack(side="left")
ttk.Button(added_content.group_bar, text="Rename group...", command=rename_group).pack(side="left", padx=6)
ttk.Button(places.event_bar, text="Rename...", command=rename_selected).pack(side="left")
flow_tab.flow.bind(f"<Button-{unit_info.RIGHT}>", rename_clicked)
