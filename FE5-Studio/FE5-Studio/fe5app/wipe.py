"""Clean slate."""
from tkinter import messagebox
from tkinter import simpledialog
from tkinter import ttk
import re
import shutil
import time
from . import core, people_tab, chapter_tab, talk_tab, map_tab, chapter_setup, toolbar, added_content

# ---- Clean slate ----
def blank_scripts(text, opening, ending):
    """Replace the chapter's scripts with just an opening and an ending. Every other label stays,
    so that nothing pointing at it breaks, and data tables are left as they are."""
    lines_ = text.split("\n")
    start = max(i for i, l in enumerate(lines_) if l.strip().startswith("END_DEFINITION")) + 1
    end = next(i for i in range(start, len(lines_)) if re.match(r"\s*\.(endsection|send)\b", lines_[i]))
    blocks_ = [[None]]
    for l in lines_[start:end]:
        if m := re.match(r"\s*(_\w+|PlaceEvent\w+)\s*(;.*)?$", l):
            blocks_.append([m[1], l])
        else:
            blocks_[-1].append(l)
    empty, data = [], []
    for label, *body in blocks_[1:]:
        code = [x.strip() for x in body[1:] if x.strip() and not x.strip().startswith(";")]
        if label in ("_OpeningEvent", "_EndingEvent"):
            continue
        if code and re.match(r"\.(byte|word|long|addr)\b|UNIT\b", code[0]):
            data += body
        else:
            empty.append(body[0])
    new = empty + ["        END2", ""] + data
    for label, body, close in (("_OpeningEvent", opening, "END3"), ("_EndingEvent", ending, "END1")):
        new += [f"        {label}"] + [f"          {x}" for x in body] + [f"        {close}", ""]
    return "\n".join(lines_[:start] + [""] + new + lines_[end:])

def emptied(text):
    """Remove the units from every group."""
    return re.sub(r"(?m)^[ \t]*UNIT[ \t]+\w+,.*\n", "", text)

def blank_events(stem, text, model, has_title, has_talk):
    units = {s_: re.search(rf"(?m)^\s*UNIT\s+\w+,\s*{s_},.*$", model)[0] for s_ in ("Player", "Enemy")}

    def unit(side_, who, x, y, gear, level):
        u = re.match(chapter_tab.UNIT, units[side_].strip())
        rest = u[10] if u[10].startswith(",") else " " + u[10]
        leader = u[7] if side_ == "Player" else who
        return f"UNIT {who}, {side_}, [{x}, {y}], [{x}, {y}], {leader}, [{gear}], {level}{rest}"

    text = emptied(text)
    for array in re.findall(r"(?m)^[ \t]*(_\w+EventDefinitions)\b", text):
        body = {"_OpeningEventDefinitions": ["EVENT FlagAlwaysZero, _OpeningEvent", "  CMP_WORD wCurrentTurn, 0", "END_DEFINITION"],
                "_LocationEventDefinitions": ["EVENT FlagAlwaysZero, _EndingEvent", "  macroECCheckCoordinates [16, 3]",
                    "  CMP_WORD wCurrentPhase, Player", "  CMP_WORD aSelectedCharacterBuffer.Character, Leif", "END_DEFINITION"]}.get(array, [])
        # one original chapter lacks a closing line, so also stop at the next list
        new = "".join(f"          {l}\n" for l in body + ["END_DEFINITION_ARRAY"])
        text = re.sub(rf"(?m)(^[ \t]*{array}\b[^\n]*\n)(?:.*\n)*?(?:[ \t]*END_DEFINITION_ARRAY[^\n]*\n|(?=[ \t]*_\w+EventDefinitions\b))",
                      lambda m: m[1] + new, text, count=1)
    group = re.search(r"(?m)^[ \t]*(_\w+|ExtraGroup\w+)[ \t]*(;[^\n]*)?\n(?=(?:[ \t]*(?:;[^\n]*)?\n)*[ \t]*UNIT[ \t]*(;[^\n]*)?$)", text)
    if group:
        name, at = group[1], group.end()
    else:  # add a plain group after the last one
        last = list(re.finditer(r"(?m)^[ \t]*UNIT[ \t]*(;[^\n]*)?\n", text))
        if not last:
            raise ValueError("no unit group")
        name, at = "_CleanGroup", last[-1].end()
        text = text[:at] + "\n        _CleanGroup\n        UNIT\n" + text[at:]
        at = text.index("_CleanGroup\n", at) + len("_CleanGroup\n")
    two = [unit("Player", "Leif", 3, 12, "IronSword, Vulnerary", 1), unit("Enemy", "Weissmann", 16, 3, "IronSword", 5)]
    text = text[:at] + "".join(f"          {l}\n" for l in two) + text[at:]  # before other edits move things
    opening = ["SET_CAMERA_POSITION [0, 0]", "HALT_UNTIL_BYTE_SKIPPABLE bBufferINIDISP, INIDISP_Setting(false, 15)",
               "SET_MUSIC $39", "YIELD"]
    if has_title:
        opening += [f"macroChapterTitlePopup dialogue{stem}Title"]
    opening += [f"LOAD_GROUP event{stem}Data.{name}", "WAIT_MOVE", "YIELD", "CALL_ASM_LOOP rlASMCSetLordIndefatigable"]
    if has_talk:
        opening += [f"DIALOGUE dialogue{stem}Opening1", "YIELD"]
    ending = ["CALL_ASM_LOOP rlASMCSaveActiveUnitClearHDMA", "CALL_ASM_LOOP rlASMCSaveChapterTurncount",
              "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)", "FADE_OUT $01", "YIELD", "CALL_ASM_LOOP rlASMCChapterEnd"]
    text = blank_scripts(text, opening, ending)
    return text

def blank_talk(text, stem):
    """Cut every conversation down to one empty box, keeping its name so the game can still find it."""
    body_lines = text.split("\n")
    starts = [i for i, l in enumerate(body_lines) if re.match(r"dialogue\w+\s*$", l)]
    for i in reversed(starts):
        z = None
        for k in range(i + 1, len(body_lines)):
            if re.match(r"dialogue\w+\s*$", body_lines[k]):
                break
            if re.match(r"\s*\.byte EndText\b", body_lines[k]):
                z = k + 1
                break
        if z is None:
            continue
        simple = re.compile(r"\s*($|;|\.text |\.byte (NewLine|WaitForA|ScrollText|EndText|\$09|(Left|Right)_[Ss]lot)\b|"
                            r"\.word (LoadPortrait|ClearPortrait|RetractBox|\w+_(portrait|potrait)\w*)\b)")
        if "WorldMap" in body_lines[i] or not all(simple.match(l) for l in body_lines[i + 1:z]):
            # special commands (narration, choices): keep the timing, blank only the words
            body_lines[i + 1:z] = [re.sub(r'(\.text ").*(")', r"\1...\2", l) for l in body_lines[i + 1:z]]
            continue
        boxes = talk_tab.parse(body_lines[i + 1:z])
        first = next((b for b in boxes if "slot" in b), None)
        if first is None:
            continue
        kept = []
        for b in boxes[:boxes.index(first) + 1]:
            for l in b["lines"]:
                if talk_tab.TEXT.match(l):
                    if not any(talk_tab.TEXT.match(x) for x in kept):
                        kept.append('\t.text "..."')
                elif "NewLine" not in l and not talk_tab.SCROLL.match(l):
                    kept.append(l)
        if not any("EndText" in l for l in kept):
            kept += ["\t.byte EndText", ""]
        body_lines[i + 1:z] = kept
    return "\n".join(body_lines)

def back_up_everything(why="clean_slate"):
    folder_ = core.project / "backups" / time.strftime(f"before_{why}_%Y%m%d_%H%M%S")
    for part in ("events", "text_dialogues", "maps", "custom", "tables/CHAPTERS"):
        if (core.project / part).exists():
            shutil.copytree(core.project / part, folder_ / part)
    shutil.copy(core.project / "buildfile.asm", folder_ / "buildfile.asm")
    if (core.project / "tables/DIALOGUE").exists():
        shutil.copytree(core.project / "tables/DIALOGUE", folder_ / "tables/DIALOGUE")
    if chapter_tab.own_names_file.exists():
        shutil.copy(chapter_tab.own_names_file, folder_ / chapter_tab.own_names_file.name)
    return folder_

def wipe_chapters():
    """Empty every chapter. Returns (backup folder, chapters that could not be wiped)."""
    saved_at = back_up_everything()
    table_path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    original_table = table_path.with_name(table_path.name + ".original")
    old_rows = {r[0]: r for r in core.rows(original_table if original_table.exists() else table_path) if r}
    first = old_rows["Chapter01ChapterData"]
    model = chapter_setup.original_text(core.project / "events/Chapter01.event")
    source = map_tab.unpack(int(first[4].strip("$"), 16))
    old_w = source[0] | source[1] << 8
    cell = lambda k: (source[4 + k * 2] | source[5 + k * 2] << 8) // 8
    every = [cell(k) for k in range((len(source) - 4) // 2)]
    gate = re.search(r"_EndingEvent\s*\n\s*macroECCheckCoordinates \[(\d+), (\d+)\]", model)
    tiles = [max(set(every), key=every.count)] * (20 * 16)
    tiles[3 * 20 + 16] = cell(int(gate[2]) * old_w + int(gate[1]))
    skipped, before = [], chapter_tab.chapter[0]
    for n, path in enumerate(chapter_tab.files):
        stem = path.stem
        chapter_tab.chapter[0] = n
        try:
            talk_path = talk_tab.dialogue_file()
            talk = chapter_setup.original_text(talk_path) if talk_path.exists() else ""
            events = blank_events(stem, chapter_setup.original_text(path), model, f"dialogue{stem}Title" in
                                  "".join(d.read_text(encoding="utf-8") for d in (core.project / "text_dialogues").glob("*.asm")),
                                  bool(re.search(rf"(?m)^dialogue{stem}Opening1\b", talk)))
            table_, i = map_tab.chapter_row()
            if i is None:
                raise ValueError("no map entry")
            for column in map_tab.TILE_COLUMNS:
                table_[i][column] = first[column]
            table_[i][table_[0].index("ObjectiveMarkers")] = "None"  # escape arrows
            map_tab.write_chapter_table(table_)
            map_tab.save_map(20, 16, tiles, b"")
            people_tab.backup(path)
            path.write_text(events, encoding="utf-8")
            if talk:
                # keep the chapter's name as it is now
                current_talk = talk_path.read_text(encoding="utf-8")
                pattern = chapter_tab.title_pattern(path)
                now, was = pattern.search(current_talk), pattern.search(talk)
                if now and was:
                    talk = talk[:was.start(2)] + now[2] + talk[was.end(2):]
                people_tab.backup(talk_path)
                talk_path.write_text(blank_talk(talk, stem), encoding="utf-8")
        except Exception as error:
            skipped.append(f"{stem} ({error})")
    extras = core.project / "custom"
    (extras / "Escapes.asm").unlink(missing_ok=True)
    if extras.exists():
        for old in extras.glob("Chapter*.asm"):
            old.unlink()
        added_content.write_installer()  # quote files stay included
    chapter_tab.chapter[0] = before
    chapter_tab.forget_names()
    map_tab.drawn.clear()
    chapter_tab.load_chapter(before)
    return saved_at, skipped

def clean_slate():
    if not messagebox.askyesno("Clean slate", "Wipe the story from EVERY chapter?\n\nErased: maps, units, events and "
            "dialogue.\nKept: characters, classes, items, portraits, sprites, music, chapter names and the game's code.\n\n"
            "A backup is made first.", icon="warning"):
        return
    if simpledialog.askstring("Are you sure?", "Type ERASE to wipe all chapters:") != "ERASE":
        messagebox.showinfo("Clean slate", "Nothing was changed.")
        return
    try:
        people_tab.save_chars()
        saved_at, skipped = wipe_chapters()
    except Exception as error:
        messagebox.showerror("Clean slate", str(error))
        return
    messagebox.showinfo("Clean slate", f"Done. Backup: {saved_at}" +
                        ("\n\nLeft unchanged:\n" + "\n".join(skipped) if skipped else ""))

ttk.Button(toolbar.ppage, text="Clean slate...", command=clean_slate).pack(anchor="w", pady=(24, 4))
ttk.Label(toolbar.ppage, text="Empties every chapter so you can build your own game.").pack(anchor="w")
