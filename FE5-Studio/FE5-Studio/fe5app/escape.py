"""Escape objective: the tiles a unit can leave from, and the events that end the chapter.

The game calls this Retreat. Where it is offered comes from a chapter's arrow markers, not from the
map's terrain, so nothing has to be painted."""
from tkinter import messagebox
import re
from . import core, people_tab, chapter_tab, map_tab, added_content, places, endings
from ._later import later
# defined further on; only used once the program is running
chapter_setup = later("chapter_setup")
step_editor = later("step_editor")
flow_tab = later("flow_tab")

COLUMN = "ObjectiveMarkers"
MOST = 4  # the original game never has more in one chapter
OURS = "  ; FE5S-OBJ escape"
MARKER = r"\[\[(\d+), *(\d+)\], *ObjectiveMarker(\w+)\]"

def stem():
    return chapter_tab.files[chapter_tab.chapter[0]].stem

def custom_file():
    return core.project / "custom/Escapes.asm"

def label(name=None):
    return f"aEscapeMarkers{name or stem()}"

def table_value(original=False):
    """(chapter table, row number, column number) for the current chapter's markers."""
    path = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    saved = path.with_name(path.name + ".original")
    data = core.rows(saved if original and saved.exists() else path)
    name = stem() + "ChapterData"
    return data, next(i for i, r in enumerate(data) if r and r[0] == name), data[0].index(COLUMN)

def tiles():
    """The chapter's escape tiles as (x, y) pairs."""
    data, row, column = table_value()
    value = data[row][column]
    if value == label():
        path, start = custom_file(), rf"(?m)^{label()}\b.*$"
    elif value.startswith("$"):
        path = core.project / "tables/CHAPTERS/ChapterObjectiveMarkers.asm"
        start = rf"(?mi)^\w+[ \t]*;[ \t]*{value[1:3]}/{value[3:]}[ \t]*\n.*$"
    else:
        return []
    if not path.exists() or not (m := re.search(start, path.read_text(encoding="utf-8"))):
        return []
    return [(int(x), int(y)) for x, y, _ in re.findall(MARKER, m[0])]

def arrow(x, y):
    """Point the game's arrow at the nearest map edge."""
    w, h, _ = map_tab.current_ids()
    return min(((x, "Left"), (w - 1 - x, "Right"), (y, "Up"), (h - 1 - y, "Down")), key=lambda d: d[0])[1]

def write_markers(places_):
    """Keep this chapter's markers in their own file, in free space."""
    path = custom_file()
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    kept = dict(re.findall(r"(?m)^(aEscapeMarkers\w+)[ \t]+(.*)$", old))
    data, row, column = table_value()
    if places_:
        marks = ", ".join(f"[[{x}, {y}], ObjectiveMarker{arrow(x, y)}]" for x, y in places_)
        kept[label()] = f".dstruct structObjectiveMarkerArray, ObjectiveMarkerRed, [{marks}]"
        data[row][column] = label()
    else:
        kept.pop(label(), None)
        data[row][column] = "None"
    path.parent.mkdir(exist_ok=True)
    path.write_text("".join(f"{name} {body}\n" for name, body in sorted(kept.items())), encoding="utf-8")
    map_tab.write_chapter_table(data)
    added_content.write_installer()

def restore_markers():
    """Put back the chapter's original markers."""
    if custom_file().exists():
        write_markers([])
    data, row, column = table_value()
    first, first_row, first_column = table_value(original=True)
    if data[row][column] != first[first_row][first_column]:
        data[row][column] = first[first_row][first_column]
        map_tab.write_chapter_table(data)

def retreat_lines():
    return [i for i, x in enumerate(chapter_tab.lines) if endings.code(x).startswith("macroECPlayerRetreat ")]

def is_on():
    return bool(retreat_lines())

def find_label(name):
    return next((i for i, x in enumerate(chapter_tab.lines) if endings.code(x) == name), None)

def array_end(name):
    lines = chapter_tab.lines
    at = next((i for i, x in enumerate(lines) if endings.code(x).startswith(name)), None)
    if at is None:
        raise ValueError(f"This chapter has no {name.strip('_')} list, so escape cannot be added.")
    return next(i for i in range(at, len(lines)) if endings.code(lines[i]).startswith("END_DEFINITION_ARRAY"))

def turn_on(capture):
    """Add the events. capture: units still on the map when the lord leaves are captured."""
    lines = chapter_tab.lines
    if not is_on():
        flag = "_FlagEnding" if any(re.match(r"\s*_FlagEnding\s*=", x) for x in lines) else places.new_flag()
        if find_label("_PlayerRetreat") is None:
            at = find_label("_OpeningEvent")
            if at is None:
                raise ValueError("This chapter has no opening event, so escape cannot be added.")
            lines[at:at] = ["        _PlayerRetreat", "          macroHaveActiveUnitRetreat _RetreatMovestring", "        END2",
                            "        _RetreatMovestring", "        MS_END", ""]
        at = array_end("_BeforeActionEventDefinitions")
        lines.insert(at, f"          macroECPlayerRetreat {flag}, _PlayerRetreat, Leif")
    flag = endings.code(lines[retreat_lines()[0]]).split()[1].rstrip(",")
    block = "\n".join(endings.code(x) for x in lines)
    if not re.search(rf"EVENT FlagAlwaysZero, _EndingEvent\nTEST_FLAG_SET {flag}\nEND_DEFINITION", block):
        at = array_end("_AfterActionEventDefinitions")
        lines[at:at] = ["          EVENT FlagAlwaysZero, _EndingEvent", f"            TEST_FLAG_SET {flag}", "          END_DEFINITION"]
    set_capture(capture)

def set_capture(on):
    lines = chapter_tab.lines
    lines[:] = [x for x in lines if not x.endswith(OURS)]
    chapter_tab.scan()
    if on and "_EndingEvent" in chapter_tab.blocks:
        a, z = chapter_tab.blocks["_EndingEvent"]
        if not any("rlASMCSetUnitsLeftBehindAsCaptured" in x for x in lines[a:z]):
            span = chapter_tab.span[:]
            chapter_tab.span[:] = a, z
            lines.insert(endings.safe_spot(z), "          CALL_ASM_LOOP rlASMCSetUnitsLeftBehindAsCaptured" + OURS)
            chapter_tab.span[:] = span

def turn_off():
    """Take away what starts an escape. Scripts and flags stay, as other steps may use them."""
    lines = chapter_tab.lines
    for i in reversed(retreat_lines()):
        flag = endings.code(lines[i]).split()[1].rstrip(",")
        del lines[i]
        for k in range(len(lines) - 3, -1, -1):
            if [endings.code(x) for x in lines[k:k + 3]] == [
                    "EVENT FlagAlwaysZero, _EndingEvent", f"TEST_FLAG_SET {flag}", "END_DEFINITION"]:
                del lines[k:k + 3]
    set_capture(False)

def save(places_):
    """Store new escape tiles; the events are added with the first one and removed with the last."""
    saved, before = chapter_tab.lines[:], added_content.room_left()
    try:
        if places_ and not is_on():
            turn_on(capture=not any(kind == "gate" for kind, _, _ in places.features()))
            if added_content.room_left() < 0 and added_content.room_left() < before:
                raise ValueError("The original chapters have no room for the escape events.")
        elif not places_:
            turn_off()
    except Exception as error:
        chapter_tab.lines[:] = saved
        chapter_tab.scan()
        messagebox.showerror("Escape", str(error))
        return False
    write_markers(places_)
    chapter_tab.dirty["events"] = True
    step_editor.save_events()
    map_tab.draw_units()
    return True

def problem_at(where):
    if where[0] == 0:
        return "The game cannot mark a tile in the leftmost column. Use the next one."
    if not flow_tab.can_walk("Leif", where, where):
        return "Leif cannot stand on that tile."
    return None

def add(x, y):
    now = tiles() if is_on() else []  # replaces arrows that were only decoration
    if (x, y) in now:
        return
    problem = "A chapter can have up to 4 escape tiles." if len(now) >= MOST else problem_at((x, y))
    if problem:
        messagebox.showinfo("Escape tile", problem)
    elif save(now + [(x, y)]):
        map_tab.info.set("Escape tile added. Leif leaving from one ends the chapter.")

def move(old, new):
    if problem := problem_at(new):
        messagebox.showinfo("Escape tile", problem)
    else:
        save([new if t == old else t for t in tiles()])

def remove(where):
    save([t for t in tiles() if t != where])
