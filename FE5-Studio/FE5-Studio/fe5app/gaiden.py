"""Requirements for reaching a gaiden chapter."""
from tkinter import messagebox
from tkinter import ttk
import json
import re
import tkinter as tk
from . import core, naming, chapter_tab, added_content, objective_tab
from ._later import later
# defined further on; only used once the program is running
step_editor = later("step_editor")

# The game always moves on to the next chapter slot, and the gaiden (2x, 4x, ...) is the slot right after its parent.
# So a requirement is a check at the end of the parent chapter: if it fails, step one slot further and skip the gaiden.
MARK = "; FE5S-GAIDEN"
OFF = MARK + "-OFF "      # a line of the original game's own rule, switched off
SKIP, DONE = "_FE5SGaidenSkip", "_FE5SGaidenDone"
EMPTY = {"mode": "always", "alive": [], "captured": True, "dead": [], "side": [], "turns": None, "flags": []}

def has_gaiden(stem):
    return (core.project / "events" / f"{stem}x.event").exists()

def ending(lines):
    """(first line of the ending, its chapter end call), or None."""
    start = next((i for i, l in enumerate(lines) if re.match(r"\s*_EndingEvent\s*(;.*)?$", l)), None)
    if start is None:
        return None
    end = next((i for i in range(start, len(lines)) if lines[i].split(";")[0].strip().endswith("rlASMCChapterEnd")), None)
    return None if end is None else (start, end)

def our_block(lines):
    """(first, last) line of the check written here, or None."""
    a = next((i for i, l in enumerate(lines) if l.strip().startswith(MARK + " begin")), None)
    if a is None:
        return None
    b = next((i for i in range(a, len(lines)) if lines[i].strip() == MARK + " end"), None)
    return None if b is None else (a, b)

def without(lines):
    """The lines with our check taken out and the original rule switched back on."""
    lines = list(lines)
    if found := our_block(lines):
        del lines[found[0]:found[1] + 1]
    return [l.replace(OFF, "") for l in lines]

def original_rule(lines):
    """Line numbers where the ending changes the chapter number by itself."""
    found = ending(lines)
    if not found:
        return []
    return [i for i in range(*found) if re.match(r"\s*ADD_WORD\s+wCurrentChapter\b", lines[i])]

def read(lines=None):
    lines = chapter_tab.lines if lines is None else lines
    if found := our_block(lines):
        try:
            return {**EMPTY, **json.loads(lines[found[0]].split("begin", 1)[1])}
        except ValueError:
            pass
    if original_rule(lines):
        return {**EMPTY, "mode": "original"}
    return dict(EMPTY)

def checks(rule):
    """The event commands for a rule."""
    if rule["mode"] == "never":
        return ["ADD_WORD wCurrentChapter, 1", "YIELD_UNK"]
    out = []
    for n, who in enumerate(rule["alive"]):
        # counts living, uncaptured units with this character on any side
        out.append(f"macroASMCCountAllUnitsUncapturedAlive {who}")
        if rule["captured"]:
            out += [f"JUMP_TRUE _FE5SGaidenKept{n}", f"macroASMCCheckUnitStateSet {who}, UnitStateCaptured",
                    f"JUMP_FALSE {SKIP}", f"_FE5SGaidenKept{n}"]
        else:
            out.append(f"JUMP_FALSE {SKIP}")
    for who in rule["dead"]:
        out += [f"macroASMCCountAllUnitsUncapturedAlive {who}", f"JUMP_TRUE {SKIP}"]
    for who in rule["side"]:
        # despite its name, this one counts only units on the player's side
        out += [f"macroASMCCountAllUnitsAlive {who}", f"JUMP_FALSE {SKIP}"]
    if rule["turns"]:
        out += [f"EVENT_CMP_WORD_LT wCurrentTurn, {rule['turns'] + 1}", f"JUMP_FALSE {SKIP}"]
    for flag in rule["flags"]:
        out += [f"EVENT_TEST_FLAG_SET {flag}", f"JUMP_FALSE {SKIP}"]
    if not out:
        return []
    return out + [f"JUMP {DONE}", SKIP, "ADD_WORD wCurrentChapter, 1", "YIELD_UNK", DONE]

def written(lines, rule):
    """The chapter's lines with this rule in place of whatever was there."""
    if rule["mode"] == "original":
        return without(lines)
    lines = without(lines)
    for i in original_rule(lines):
        indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]
        lines[i] = indent + OFF + lines[i].lstrip()
    found = ending(lines)
    if not found:
        raise ValueError("This chapter's ending could not be found, so nothing was changed.")
    body = checks(rule)
    if body:
        pad = lambda c: ("        " if c.startswith("_") else "          ") + c
        kept = {k: rule[k] for k in EMPTY}
        lines[found[1]:found[1]] = ([f"          {MARK} begin {json.dumps(kept)}"] + [pad(c) for c in body]
                                    + [f"          {MARK} end"])
    return lines

def apply(rule):
    saved, before = chapter_tab.lines[:], added_content.room_left()
    try:
        chapter_tab.lines[:] = written(chapter_tab.lines, rule)
        if added_content.room_left() < 0 and added_content.room_left() < before:
            raise ValueError("The original chapters have no room for that many requirements. Choose fewer.")
    except Exception:
        chapter_tab.lines[:] = saved
        raise
    chapter_tab.dirty["events"] = True
    step_editor.save_events()
    show_state()

def for_slot(text, has):
    """A chapter's text after moving it: a slot with no gaiden must not skip the next chapter."""
    if has or not our_block(text.split("\n")):
        return text
    return "\n".join(without(text.split("\n")))

def set_flags():
    """{flag: description} for every flag that something in this chapter can set."""
    found = {}
    for k, l in enumerate(chapter_tab.lines):
        t = l.split(";")[0].strip()
        m = re.match(r"(?:SET_FLAG|EVENT|macroECDoor|macroECVanillaChest)\s+(_?Flag\w+)", t)
        if not m or m[1] in ("FlagAlwaysZero", "FlagAlliedDeath", "FlagPlayerDeath", "FlagPlayerRetreat"):
            continue
        label = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", m[1].strip("_")[4:])
        event = re.match(r"EVENT\s+\w+,\s*(\w+)", t)
        if event and m[1].startswith("_FlagAdded"):  # an added or unnamed event: say what sets it off
            label = chapter_tab.own_name(event[1]) or trigger(k)
        found.setdefault(m[1], label)
    return found

def trigger(at):
    """A short description of the event definition that starts at this line."""
    for l in chapter_tab.lines[at + 1:]:
        t = l.split(";")[0].strip()
        if t == "END_DEFINITION":
            break
        if m := re.match(r"CMP_WORD wCurrentTurn, (\d+)", t):
            return f"The turn {m[1]} event"
        if m := re.match(r"macroECCheckCoordinates \[(\d+), (\d+)\]", t):
            return f"The event on tile {m[1]}, {m[2]}"
        if m := re.match(r"CHECK_CHARS2? (\w+), (\w+)", t):
            return f"The talk between {names_of(m.groups())}"
    return "Added event " + re.sub(r"\D*", "", chapter_tab.lines[at].split(",")[0])

def names_of(ids):
    known = naming.nicks()
    return ", ".join(known.get(i, i) for i in ids)

def describe(rule):
    if rule["mode"] == "never":
        return "never played"
    if rule["mode"] == "original":
        return "the original game's own rule"
    parts = []
    if rule["alive"]:
        parts.append(names_of(rule["alive"]) + " left alive")
    if rule["dead"]:
        parts.append(names_of(rule["dead"]) + " defeated")
    if rule["side"]:
        parts.append(names_of(rule["side"]) + " alive on your side")
    if rule["turns"]:
        parts.append(f"finished by turn {rule['turns']}")
    if rule["flags"]:
        labels = set_flags()
        parts.append("done: " + ", ".join(labels.get(f, f) for f in rule["flags"]))
    return "played if " + " and ".join(parts) if parts else "always played"

def player_characters():
    """Everyone who is a player or NPC unit in any chapter, for units who joined earlier."""
    out = []
    for f in chapter_tab.files:
        for u in re.finditer(r"(?m)^\s*UNIT\s+(\w+),\s*(?:Player|NPC),", f.read_text(encoding="utf-8")):
            if u[1] in core.chars and u[1] not in out:
                out.append(u[1])
    return out

def edit():
    if chapter_tab.chapter[0] is None:
        return
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    if not has_gaiden(stem):
        return
    known, rule = naming.nicks(), read()
    has_original = bool(original_rule(without(chapter_tab.lines)))
    enemies, npcs = objective_tab.roster("Enemy"), objective_tab.roster("NPC")
    others = enemies + [n for n in npcs if n not in enemies]
    everyone = objective_tab.roster("Player")
    everyone += [w for w in others + player_characters() if w not in everyone]
    flags = set_flags()
    copies = {}
    for l in chapter_tab.lines:
        if u := re.match(chapter_tab.UNIT, l.strip()):
            copies[u[1]] = copies.get(u[1], 0) + 1

    slot = stem[7:].lstrip("0")
    win = core.window(f"Gaiden {slot}x")
    form = ttk.Frame(win, padding=10)
    form.pack()
    mode = tk.StringVar(win, value=rule["mode"])
    ttk.Label(form, text=f"After this chapter, play chapter {slot}x:", font=("", 11, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
    choices = [("always", "Always, or only when everything chosen below is met"), ("never", "Never (skip it)")]
    if has_original:
        choices.append(("original", "Use the original game's own rule"))
    for row_, (value, text) in enumerate(choices, 1):
        ttk.Radiobutton(form, text=text, variable=mode, value=value).grid(row=row_, column=0, columnspan=2, sticky="w")

    def picker(row_, column, heading, ids, chosen, label):
        ids = ids + [i for i in chosen if i not in ids]  # keep a choice whose unit has since been removed
        ttk.Label(form, text=heading).grid(row=row_, column=column, sticky="w", pady=(10, 0), padx=(0, 10))
        holder_ = ttk.Frame(form)
        holder_.grid(row=row_ + 1, column=column, sticky="nwe", padx=(0, 10))
        box = tk.Listbox(holder_, selectmode="multiple", exportselection=False, height=6, width=34,
                         bg=chapter_tab.steps.cget("bg"), fg=chapter_tab.steps.cget("fg"), selectbackground="#4a6fa5")
        core.scrolled(box)
        box.insert("end", *[label(i) for i in ids])
        for k, i in enumerate(ids):
            if i in chosen:
                box.selection_set(k)
        return lambda: [ids[k] for k in box.curselection()]

    who = lambda i: known.get(i, i) + (f"  ({copies[i]} units)" if copies.get(i, 0) > 1 else "")
    alive = picker(5, 0, "Must be left alive (enemy or NPC)", others, rule["alive"], who)
    dead = picker(5, 1, "Must be defeated or captured", others, rule["dead"], who)
    side = picker(7, 0, "Must be alive on your side (recruited or protected)", everyone, rule["side"], lambda i: known.get(i, i))
    done = picker(7, 1, "Must have happened (house, talk, event)", list(flags), rule["flags"], lambda f: flags.get(f, f))

    captured = tk.BooleanVar(win, value=rule["captured"])
    ttk.Checkbutton(form, text="A captured unit still counts as left alive", variable=captured).grid(row=9, column=0, columnspan=2, sticky="w", pady=(8, 0))
    limit = tk.BooleanVar(win, value=bool(rule["turns"]))
    turns = tk.StringVar(win, value=str(rule["turns"] or 20))
    turn_row = ttk.Frame(form)
    turn_row.grid(row=10, column=0, columnspan=2, sticky="w")
    ttk.Checkbutton(turn_row, text="Finish by turn", variable=limit).pack(side="left")
    ttk.Entry(turn_row, textvariable=turns, width=5).pack(side="left", padx=6)
    note = ("Every chosen requirement must be met. A unit that never appeared on the map does not count as alive, "
            "so do not require reinforcements the player might not trigger. Story dialogue is not changed.")
    if has_original:
        note += " This chapter's original rule is switched off unless you choose to use it."
    ttk.Label(form, text=note, wraplength=520, justify="left", padding=(0, 8)).grid(row=11, column=0, columnspan=2, sticky="w")

    def save():
        try:
            new = {**EMPTY, "mode": mode.get()}
            if new["mode"] == "always":
                new.update(alive=alive(), dead=dead(), side=side(), flags=done(), captured=captured.get())
                if limit.get():
                    if not turns.get().isdigit() or not 1 <= int(turns.get()) <= 999:
                        raise ValueError("The turn number must be from 1 to 999.")
                    new["turns"] = int(turns.get())
                if both := [w for w in new["dead"] if w in new["alive"] or w in new["side"]]:
                    raise ValueError(names_of(both) + " cannot be required to be both alive and defeated.")
            apply(new)
        except Exception as error:
            messagebox.showerror("Gaiden requirements not saved", str(error), parent=win)
            return
        win.destroy()

    row_ = ttk.Frame(win, padding=8)
    row_.pack()
    ttk.Button(row_, text="Save", command=save).pack(side="left", padx=4)
    ttk.Button(row_, text="Cancel", command=win.destroy).pack(side="left", padx=4)
    win.transient(core.root)
    return save

gaiden_row = ttk.Frame(chapter_tab.area)
gaiden_row.pack(fill="x", before=chapter_tab.subtabs, pady=(0, 6))
button = ttk.Button(gaiden_row, text="Gaiden requirements...", command=edit, state="disabled")
button.pack(side="left")
state_text = tk.StringVar()
ttk.Label(gaiden_row, textvariable=state_text, wraplength=620, justify="left").pack(side="left", padx=8)

def show_state():
    n = chapter_tab.chapter[0]
    stem = None if n is None else chapter_tab.files[n].stem
    if stem and has_gaiden(stem):
        button.config(state="normal")
        state_text.set(f"Chapter {stem[7:].lstrip('0')}x: {describe(read())}")
    else:
        button.config(state="disabled")
        state_text.set("" if stem is None else "This chapter has no gaiden slot after it.")
