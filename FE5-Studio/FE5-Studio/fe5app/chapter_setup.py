"""Blank and restored chapters."""
from tkinter import messagebox
from tkinter import ttk
import re
import shutil
import tkinter as tk
from . import core, people_tab, naming, grouping, chapter_tab, talk_tab, map_tab, added_content, unit_info, places
from ._later import later
# defined further on; only used once the program is running
escape = later("escape")

# ---- Blank chapter ----
def original_text(path):
    saved = path.with_name(path.name + ".original")
    return (saved if saved.exists() else path).read_text(encoding="utf-8")

def set_block(text, label, body, end):
    """Replace what is between a label and its closing line."""
    pattern = rf"(?m)(^[ \t]*{label}\b[^\n]*\n)(?:.*\n)*?(?=[ \t]*{end}[ \t]*(;.*)?$)"
    new, count = re.subn(pattern, lambda m: m[1] + "".join("          " + x + "\n" for x in body), text, count=1)
    if not count:
        raise ValueError(f"This chapter is laid out differently ({label} was not found), so nothing was changed.")
    return new

def set_script(text, label, body, close):
    """Replace a whole script, however the original one ended."""
    lines_ = text.split("\n")
    start = next((i for i, l in enumerate(lines_) if re.match(rf"\s*{label}\b", l)), None)
    if start is None:
        raise ValueError(f"This chapter has no {label} script, so nothing was changed.")
    z = start + 1
    while z < len(lines_) and not re.match(r"\s*((_\w+|PlaceEvent\w+|ExtraGroup\w+)\s*(;.*)?$|\.(endsection|send)\b)", lines_[z]):
        z += 1
        if re.match(r"\s*END\d\b", lines_[z - 1]):
            break
    lines_[start + 1:z] = ["          " + x for x in body] + [f"        {close}"]
    return "\n".join(lines_)

def blank_chapter(boss, w, h):
    n = chapter_tab.chapter[0]
    event_path, talk_path = chapter_tab.files[n], talk_tab.dialogue_file()
    stem = event_path.stem
    text = original_text(event_path)
    goal = re.search(r"_EndingEvent\s*\n\s*macroECCheckCoordinates \[(\d+), (\d+)\]", text)
    units = {side_: re.search(rf"(?m)^\s*UNIT\s+\w+,\s*{side_},.*$", text) for side_ in ("Player", "Enemy")}
    if not goal or not all(units.values()) or "PrepScreen" in re.findall(r"LOAD_PREP\w*|PrepScreen", text):
        raise ValueError("This template needs a chapter with a seize point and no preparation screen, such as Chapter 1.")

    def unit(side_, who, x, y, gear, level):
        u = re.match(chapter_tab.UNIT, units[side_][0].strip())
        rest = u[10] if u[10].startswith(",") else " " + u[10]
        return f"UNIT {who}, {side_}, [{x}, {y}], [{x}, {y}], {u[7] if side_ == 'Player' else boss}, [{', '.join(filter(None, (chapter_tab.match_item(g, chapter_tab.ranks_of(unit_info.character(who))) for g in gear.split(', '))))}], {level}{rest}"

    seize = (w - 4, 3)
    player = [unit("Player", "Leif", 3, h - 4, "IronSword, Vulnerary", 1)]
    enemy = [unit("Enemy", boss, *seize, "IronSword", 5)]
    # empty every unit group, then fill the first player group and the first enemy group
    groups = {}
    for m in re.finditer(r"(?m)^[ \t]*(_\w+)[^\n]*\n((?:[ \t]*UNIT[ \t]+\w+,[^\n]*\n)+)[ \t]*UNIT[ \t]*(;[^\n]*)?$", text):
        side_ = re.search(r"UNIT\s+\w+,\s*(\w+)", m[2])[1]
        groups[m[1]] = side_
    first = {side_: next(k for k, v in groups.items() if v == side_) for side_ in ("Player", "Enemy")}
    for label in groups:
        body = player if label == first["Player"] else enemy if label == first["Enemy"] else []
        text = set_block(text, label, body, "UNIT")
    text = set_block(text, "_TurnEventDefinitions", ["EVENT FlagAlliedDeath, eventMapDeathQuoteDummyEvent",
                     "  TEST_FLAG_SET FlagPlayerDeath", "END_DEFINITION"], "END_DEFINITION_ARRAY")
    for label in ("_TalkEventDefinitions", "_BattleEventDefinitions", "_ShopEventDefinitions"):
        text = set_block(text, label, [], "END_DEFINITION_ARRAY")
    text = set_block(text, "_LocationEventDefinitions", [
        "EVENT FlagAlwaysZero, _EndingEvent", f"  macroECCheckCoordinates [{seize[0]}, {seize[1]}]",
        "  CMP_WORD wCurrentPhase, Player", "  CMP_WORD aSelectedCharacterBuffer.Character, Leif",
        "END_DEFINITION"], "END_DEFINITION_ARRAY")
    data = f"event{stem}Data."
    text = set_script(text, "_OpeningEvent", [
        "SET_CAMERA_POSITION [0, 0]", "HALT_UNTIL_BYTE_SKIPPABLE bBufferINIDISP, INIDISP_Setting(false, 15)", "",
        "SET_MUSIC $39", "YIELD", "", f"macroChapterTitlePopup dialogue{stem}Title", "",
        f"LOAD_GROUP {data}{first['Enemy']}", "WAIT_MOVE", "YIELD", "",
        f"LOAD_GROUP {data}{first['Player']}", "WAIT_MOVE", "YIELD", "",
        "CALL_ASM_LOOP rlASMCSetLordIndefatigable", "", f"DIALOGUE dialogue{stem}Opening1", "YIELD"], "END3")
    text = set_script(text, "_EndingEvent", [
        "PLAY_SOUND_FORCED $00E0", "PAUSE_SKIPPABLE 16", "YIELD", "", "CALL_ASM_LOOP rlASMCSaveActiveUnitClearHDMA", "",
        "SET_MUSIC $41", "YIELD", "", "CALL_ASM_LOOP rlASMCSaveChapterTurncount", "",
        "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)", "PLAY_SOUND_FORCED $00E7", "FADE_OUT $01", "YIELD", "",
        "CALL_ASM_LOOP rlASMCChapterEnd"], "END1")

    # placeholder opening conversation
    ids = {v: k for k, v in reversed(list(talk_tab.portrait_ids().items()))}
    order = list(core.portraits)
    talk = talk_path.read_text(encoding="utf-8")
    found = re.search(rf"(?m)^dialogue{stem}Opening1[ \t]*\n(?:.*\n)*?[ \t]*\.byte EndText.*$", talk)
    if not found:
        raise ValueError("The opening conversation was not found, so nothing was changed.")
    said = [f"dialogue{stem}Opening1", "\t.byte $09"]
    for side_, who, words_ in (("Left", "Leif", "Our story begins here."), ("Right", boss, "Come and take this gate!")):
        face_name = ids.get(order.index(core.pid_of(who)))
        said += [f"\t.byte {side_}_Slot"]
        said += ["\t.word LoadPortrait", f"\t.word {face_name}"] if face_name else []
        said += [f'\t.text "{words_}"', "\t.byte WaitForA"]
    said.insert(1, said.pop(1))
    said.append("\t.byte EndText")
    talk = talk[:found.start()] + "\n".join(said) + talk[found.end():]

    # a blank map in this chapter's own tiles, with its gate at the seize point
    table_, i = map_tab.chapter_row()
    saved_table = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    old = next(r for r in core.rows(saved_table.with_name(saved_table.name + ".original") if saved_table.with_name(saved_table.name + ".original").exists()
                               else saved_table) if r and r[0] == table_[i][0])
    source = map_tab.unpack(int(old[4].strip("$"), 16))
    old_w = source[0] | source[1] << 8
    cell = lambda x, y: (source[4 + (y * old_w + x) * 2] | source[5 + (y * old_w + x) * 2] << 8) // 8
    every = [cell(x, y) for y in range(source[2]) for x in range(old_w)]
    tiles = [max(set(every), key=every.count)] * (w * h)
    tiles[seize[1] * w + seize[0]] = cell(int(goal[1]), int(goal[2]))
    for column in map_tab.TILE_COLUMNS:
        table_[i][column] = old[column]
    map_tab.write_chapter_table(table_)
    map_tab.save_map(w, h, tiles, b"")
    escape.write_markers([])  # the old arrows belong to the old map
    for kind in ("Units", "Talk"):
        if added_content.extra_file(kind).exists():
            added_content.write_extra(kind, [])
    for path, content in ((event_path, text), (talk_path, talk)):
        people_tab.backup(path)
        path.write_text(content, encoding="utf-8")
    places.reset_start_column()
    chapter_tab.forget_names(f"{stem}/")
    chapter_tab.load_chapter(n)

def start_blank():
    if chapter_tab.chapter[0] is None or any(chapter_tab.dirty.values()):
        messagebox.showinfo("Blank chapter", "Save your chapter changes first.")
        return
    win = core.window("Start blank chapter")
    kinds, known = grouping.default_groups(), naming.nicks()
    bosses = {known.get(k, k): k for k, v in kinds.items() if v == "Unique enemies"}
    boss, w, h = tk.StringVar(value=known.get("Weissmann", "Weissmann")), tk.StringVar(value="20"), tk.StringVar(value="16")
    for row_, (label, var) in enumerate((("Boss", boss), ("Width", w), ("Height", h))):
        ttk.Label(win, text=label).grid(row=row_, column=0, sticky="e", padx=6, pady=4)
        box_ = ttk.Combobox(win, textvariable=var, values=sorted(bosses), state="readonly", width=24) if not row_ else ttk.Entry(win, textvariable=var, width=6)
        box_.grid(row=row_, column=1, sticky="w", padx=6)
    ttk.Label(win, wraplength=360, text=f"This REPLACES {chapter_tab.chapter_list.get(chapter_tab.chapter[0])}: its map, units, events and opening "
              "conversation. Goal: Leif seizes the gate. Backups are kept.").grid(row=3, column=0, columnspan=2, padx=8, pady=8)

    def ok():
        try:
            blank_chapter(bosses[boss.get()], int(w.get()), int(h.get()))
        except Exception as error:
            messagebox.showerror("Not created", str(error), parent=win)
        else:
            win.destroy()
    ttk.Button(win, text="Replace with blank chapter", command=ok).grid(row=4, column=0, columnspan=2, pady=8)

def restore_chapter():
    if not messagebox.askyesno("Restore chapter", "Put back this chapter's original map, units, events and dialogue? "
                               "All your changes to it are lost."):
        return
    for path in (chapter_tab.files[chapter_tab.chapter[0]], talk_tab.dialogue_file()):
        saved = path.with_name(path.name + ".original")
        if saved.exists():
            shutil.copy(saved, path)
    for kind in ("Units", "Talk"):
        if added_content.extra_file(kind).exists():
            added_content.write_extra(kind, [])
    try:
        map_tab.restore_map()
    except ValueError:
        pass
    escape.restore_markers()
    map_tab.drawn.pop(chapter_tab.chapter[0], None)
    places.reset_start_column()
    chapter_tab.forget_names(f"{chapter_tab.files[chapter_tab.chapter[0]].stem}/")
    chapter_tab.load_chapter(chapter_tab.chapter[0])

chapter_buttons = ttk.Frame(chapter_tab.area)
chapter_buttons.pack(fill="x", before=chapter_tab.subtabs, pady=(0, 6))
ttk.Button(chapter_buttons, text="Start blank chapter...", command=start_blank).pack(side="left")
ttk.Button(chapter_buttons, text="Restore original chapter", command=restore_chapter).pack(side="left", padx=6)

chapter_tab.chapter_list.bind("<<ListboxSelect>>", chapter_tab.choose_chapter)
chapter_tab.block_box.bind("<<ComboboxSelected>>", chapter_tab.load_block)
chapter_tab.subtabs.bind("<<NotebookTabChanged>>", chapter_tab.show_tab)
