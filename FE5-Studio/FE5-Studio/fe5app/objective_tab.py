"""Win and lose objectives."""
from tkinter import messagebox
from tkinter import ttk
import json
import re
import tkinter as tk
from . import core, naming, chapter_tab, map_tab, added_content, places
from ._later import later
# defined further on; only used once the program is running
chapter_setup = later("chapter_setup")
escape = later("escape")
unit_info = later("unit_info")
step_editor = later("step_editor")

# ---- Objectives ----
# Win and lose conditions are written as event definitions marked with a comment, so this window can read them
# back and rewrite them. Counting is by character ID, so a generic enemy type counts as one entry.
OBJ = "; FE5S-OBJ "

def defeat_label():
    return f"PlaceEvent{chapter_tab.files[chapter_tab.chapter[0]].stem}Defeat"

def objective_marks():
    """(first line, last line, kind, args) of every objective event written by this window."""
    found, start, mark = [], None, []
    for i, l in enumerate(chapter_tab.lines):
        if OBJ in l and re.match(r"\s*EVENT\s", l):
            start, mark = i, l.split(OBJ, 1)[1].split()
        elif start is not None and l.split(";")[0].strip() == "END_DEFINITION":
            found.append((start, i, mark[0], mark[1:]))
            start = None
    return found

def read_objectives():
    goals = {"rout": None, "kill": None, "survive": None, "lossunit": [], "lossturns": None}
    for a, b, kind, args in objective_marks():
        try:
            if kind == "rout":
                goals["rout"] = int(args[0])
            elif kind == "kill":
                goals["kill"] = (int(args[0]), args[1].split(","))
            elif kind == "survive":
                goals["survive"] = int(args[0])
            elif kind == "lossunit" and args[0] not in goals["lossunit"]:
                goals["lossunit"].append(args[0])
            elif kind == "lossturns":
                goals["lossturns"] = int(args[0])
        except (IndexError, ValueError):
            pass
    return goals

def gate_span():
    """(first line, last line) of the seize-the-gate event, or None."""
    return next(((a, b) for label, a, b, where in places.definitions_in(chapter_tab.lines) if label == "_EndingEvent" and where), None)

def original_gate():
    text = chapter_setup.original_text(chapter_tab.files[chapter_tab.chapter[0]]).split("\n")
    return next((text[a:b + 1] for label, a, b, where in places.definitions_in(text) if label == "_EndingEvent" and where), None)

def roster(side_):
    """Characters placed on the map on this side, in the order they appear."""
    out = []
    for l in chapter_tab.lines:
        u = re.match(chapter_tab.UNIT, l.strip())
        if u and u[2] == side_ and u[1] in core.chars and u[1] not in out:
            out.append(u[1])
    return out

def countable_enemies():
    """(enemies that can be counted by character ID, enemies that cannot).
    Units are counted by ID, so an enemy whose ID is also used by a player or NPC unit could never reach zero."""
    shared = set(roster("Player")) | set(roster("NPC"))
    enemies = roster("Enemy")
    return [w for w in enemies if w not in shared], [w for w in enemies if w in shared]

def sync_rout():
    """Keep each rout objective's list of enemies in step with the units now on the map."""
    marks = [m for m in objective_marks() if m[2] == "rout"]
    if not marks:
        return
    fresh, _ = countable_enemies()
    if not fresh:
        return
    for a, b, kind, args in reversed(marks):
        keep = [l for l in chapter_tab.lines[a + 1:b] if "CHECK_NUM_UNITS_LTE" not in l]
        chapter_tab.lines[a + 1:b] = keep + [f"            CHECK_NUM_UNITS_LTE {who}, 0" for who in fresh]

def array_end(name):
    at = next((i for i, l in enumerate(chapter_tab.lines) if l.split(";")[0].strip().startswith(name)), None)
    if at is None:
        raise ValueError("This chapter has no " + name.strip("_") + " list, so this objective cannot be added.")
    return next(i for i in range(at, len(chapter_tab.lines)) if chapter_tab.lines[i].split(";")[0].strip().startswith("END_DEFINITION_ARRAY"))

def objective_event(target, tag, conditions):
    return ([f"          EVENT FlagAlwaysZero, {target}  {OBJ}{tag}"] + ["            " + c for c in conditions]
            + ["          END_DEFINITION"])

def after_turn(n):
    return [f"CMP_WORD_RANGE wCurrentTurn, {n}, $FFFF"] if n > 1 else []

def apply_objectives(seize, rout, kill, survive, lose_units, lose_turns, leave=None):
    """rout: first turn or None. kill: (first turn, [characters]) or None. survive, lose_turns: turns or None.
    leave: True or False to turn escape on or off, None to leave it alone."""
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    saved, before = chapter_tab.lines[:], added_content.room_left()
    try:
        for a, b, kind, args in reversed(objective_marks()):
            del chapter_tab.lines[a:b + 1]
        body = places.body_of(defeat_label())
        if len(body):
            del chapter_tab.lines[body[0]:body[-1] + 2]
        gate = gate_span()
        if seize and not gate:
            block = core.cfg.get("gates", {}).get(stem) or original_gate()
            if not block:
                raise ValueError("This chapter has no seize point to bring back.")
            end = places.location_range(chapter_tab.lines)[1]
            chapter_tab.lines[end:end] = block
        elif gate and not seize:
            core.cfg.setdefault("gates", {})[stem] = chapter_tab.lines[gate[0]:gate[1] + 1]
            del chapter_tab.lines[gate[0]:gate[1] + 1]
        if leave:
            escape.turn_on(capture=not seize)
        elif leave is False:
            escape.turn_off()
        elif escape.is_on():  # nobody is "left behind" when the gate can also be seized
            escape.set_capture(not seize)
        adds = {"_TurnEventDefinitions": [], "_AfterActionEventDefinitions": []}
        counted, skipped = countable_enemies()
        if rout is not None:
            if not counted:
                raise ValueError("Rout needs at least one enemy that no player or NPC unit shares an ID with.")
            conditions = after_turn(rout) + [f"CHECK_NUM_UNITS_LTE {who}, 0" for who in counted]
            adds["_AfterActionEventDefinitions"] += objective_event("_EndingEvent", f"rout {rout}", conditions)
            # a last enemy lost in the enemy phase is only noticed after the next player action, so also check when the player phase starts
            adds["_TurnEventDefinitions"] += objective_event("_EndingEvent", f"rout {rout}", conditions + ["CMP_WORD wCurrentPhase, Player"])
        if kill:
            conditions = after_turn(kill[0]) + [f"CHECK_NUM_UNITS_LTE {who}, 0" for who in kill[1]]
            tag = f"kill {kill[0]} {','.join(kill[1])}"
            adds["_AfterActionEventDefinitions"] += objective_event("_EndingEvent", tag, conditions)
            adds["_TurnEventDefinitions"] += objective_event("_EndingEvent", tag, conditions + ["CMP_WORD wCurrentPhase, Player"])
        if survive:
            adds["_TurnEventDefinitions"] += objective_event("_EndingEvent", f"survive {survive}", [
                f"CMP_WORD_RANGE wCurrentTurn, {survive + 1}, $FFFF", "CMP_WORD wCurrentPhase, Player"])
        for who in lose_units:
            adds["_AfterActionEventDefinitions"] += objective_event(defeat_label(), f"lossunit {who}", [f"CHECK_NUM_UNITS_LTE {who}, 0"])
            adds["_TurnEventDefinitions"] += objective_event(defeat_label(), f"lossunit {who}", [f"CHECK_NUM_UNITS_LTE {who}, 0"])
        if lose_turns:
            adds["_TurnEventDefinitions"] += objective_event(defeat_label(), f"lossturns {lose_turns}", [
                f"CMP_WORD_RANGE wCurrentTurn, {lose_turns + 1}, $FFFF", "CMP_WORD wCurrentPhase, Player"])
        for name in sorted((n for n in adds if adds[n]), key=array_end, reverse=True):
            end = array_end(name)
            chapter_tab.lines[end:end] = adds[name]
        if lose_units or lose_turns:
            chapter_tab.lines.extend([f"{defeat_label()}  {OBJ}script", "          PLAY_SOUND_FORCED $00E0", "          PAUSE_SKIPPABLE 32",
                          "          YIELD", "          macroASMCGameOver", "        END1", ""])
        if added_content.room_left() < 0 and added_content.room_left() < before:
            raise ValueError("The original chapters have no room for that many objective steps. Choose fewer units.")
    except Exception:
        chapter_tab.lines[:] = saved
        raise
    core.CONFIG.write_text(json.dumps(core.cfg))
    chapter_tab.dirty["events"] = True
    step_editor.save_events()
    if leave is False:
        escape.write_markers([])
    map_tab.draw_units()
    return skipped if rout is not None else []

def describe_objectives():
    goals, known = read_objectives(), naming.nicks()
    names_ = lambda ids: ", ".join(known.get(i, i) for i in ids)
    win = (["seize the gate"] if gate_span() else [])
    if escape.is_on():
        win.append("escape with Leif")
    if goals["rout"] is not None:
        win.append("rout the enemy" + (f" (from turn {goals['rout']})" if goals["rout"] > 1 else ""))
    if goals["kill"]:
        win.append("defeat " + names_(goals["kill"][1]))
    if goals["survive"]:
        win.append(f"survive {goals['survive']} turns")
    # the game itself always ends when the lord, Leif, dies
    lose = ["Lord dies"] + [known.get(i, i) + " dies" for i in goals["lossunit"] if i != "Leif"]
    if chapter_tab.files[chapter_tab.chapter[0]].stem == "Chapter23":  # the game also ends if Ced falls here
        lose.insert(1, "Ced dies")
    if goals["lossturns"]:
        lose.append(f"more than {goals['lossturns']} turns")
    return "\nor ".join(win) or "none set", "\nor ".join(lose)

def edit_objectives():
    if chapter_tab.chapter[0] is None:
        return
    known = naming.nicks()
    goals, gate = read_objectives(), gate_span()
    can_seize = bool(gate or core.cfg.get("gates", {}).get(chapter_tab.files[chapter_tab.chapter[0]].stem) or original_gate())
    win = core.window("Objectives")
    form = ttk.Frame(win, padding=10)
    form.pack()
    seize = tk.BooleanVar(win, value=bool(gate))
    rout, rout_turn = tk.BooleanVar(win, value=goals["rout"] is not None), tk.StringVar(win, value=str(goals["rout"] or 1))
    kill, kill_turn = tk.BooleanVar(win, value=bool(goals["kill"])), tk.StringVar(win, value=str(goals["kill"][0] if goals["kill"] else 1))
    survive, survive_turns = tk.BooleanVar(win, value=bool(goals["survive"])), tk.StringVar(win, value=str(goals["survive"] or 10))
    limit, limit_turns = tk.BooleanVar(win, value=bool(goals["lossturns"])), tk.StringVar(win, value=str(goals["lossturns"] or 20))
    leave = tk.BooleanVar(win, value=escape.is_on())
    enemies, players = roster("Enemy"), roster("Player") + [p for p in roster("NPC") if p not in roster("Player")]

    def picker(parent, ids, chosen):
        box = tk.Listbox(parent, selectmode="multiple", exportselection=False, height=6, width=30,
                         bg=chapter_tab.steps.cget("bg"), fg=chapter_tab.steps.cget("fg"), selectbackground="#4a6fa5")
        box.insert("end", *[known.get(i, i) for i in ids])
        for k, i in enumerate(ids):
            if i in chosen:
                box.selection_set(k)
        return box

    ttk.Label(form, text="Victory (any one of these ends the chapter)", font=("", 11, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")
    seize_box = ttk.Checkbutton(form, text="Seize the gate", variable=seize, state="normal" if can_seize else "disabled")
    seize_box.grid(row=1, column=0, sticky="w")
    ttk.Checkbutton(form, text="Escape", variable=leave).grid(row=1, column=1, columnspan=2, sticky="w")
    ttk.Checkbutton(form, text="Rout: defeat every enemy", variable=rout).grid(row=2, column=0, sticky="w")
    ttk.Label(form, text="not before turn").grid(row=2, column=1, sticky="e")
    ttk.Entry(form, textvariable=rout_turn, width=5).grid(row=2, column=2, sticky="w")
    ttk.Checkbutton(form, text="Defeat selected enemies (all of them)", variable=kill).grid(row=3, column=0, sticky="w", pady=(6, 0))
    ttk.Label(form, text="not before turn").grid(row=3, column=1, sticky="e")
    ttk.Entry(form, textvariable=kill_turn, width=5).grid(row=3, column=2, sticky="w")
    kill_list = picker(form, enemies, goals["kill"][1] if goals["kill"] else [])
    kill_list.grid(row=4, column=0, columnspan=3, sticky="we")
    ttk.Checkbutton(form, text="Survive this many turns", variable=survive).grid(row=5, column=0, sticky="w", pady=(6, 0))
    ttk.Entry(form, textvariable=survive_turns, width=5).grid(row=5, column=2, sticky="w", pady=(6, 0))
    ttk.Label(form, text="Defeat (any one of these is a game over)", font=("", 11, "bold")).grid(row=6, column=0, columnspan=3, sticky="w", pady=(12, 0))
    ttk.Label(form, text="Game over if any selected unit dies or is captured").grid(row=7, column=0, columnspan=3, sticky="w")
    lose_list = picker(form, players, goals["lossunit"])
    lose_list.grid(row=8, column=0, columnspan=3, sticky="we")
    ttk.Checkbutton(form, text="Turn limit", variable=limit).grid(row=9, column=0, sticky="w", pady=(6, 0))
    ttk.Entry(form, textvariable=limit_turns, width=5).grid(row=9, column=2, sticky="w", pady=(6, 0))
    ttk.Label(form, wraplength=420, justify="left", padding=(0, 8), text=
              "Only units placed on the map by this chapter's unit groups are listed. A unit that is not on the map yet counts "
              "as defeated, so do not pick units that join later. Rout and defeat checks run after each action; use "
              "'not before turn' if reinforcements arrive later. For escape, the chapter ends when Leif leaves from an E tile on the map.").grid(row=10, column=0, columnspan=3)

    def save():
        try:
            numbers = {}
            for key, flag, var, low in (("rout", rout, rout_turn, 1), ("kill", kill, kill_turn, 1),
                                        ("survive", survive, survive_turns, 1), ("limit", limit, limit_turns, 1)):
                if flag.get():
                    if not var.get().isdigit() or not low <= int(var.get()) <= 99:
                        raise ValueError("Turn numbers must be whole numbers from 1 to 99.")
                    numbers[key] = int(var.get())
            picked = [enemies[k] for k in kill_list.curselection()]
            if kill.get() and not picked:
                raise ValueError("Select the enemy units to defeat.")
            if rout.get() and not enemies:
                raise ValueError("This chapter has no enemy units to rout.")
            if not (seize.get() or rout.get() or kill.get() or survive.get() or leave.get()) and not messagebox.askyesno(
                    "No victory", "Nothing here can end the chapter. Save anyway?", parent=win):
                return
            place_first = leave.get() and not (escape.is_on() and escape.tiles())  # events come with the first tile
            skipped = apply_objectives(seize.get(), numbers.get("rout"), (numbers["kill"], picked) if kill.get() else None,
                             numbers.get("survive"), [players[k] for k in lose_list.curselection()], numbers.get("limit"),
                             None if place_first or leave.get() == escape.is_on() else leave.get())
        except Exception as error:
            messagebox.showerror("Objectives not saved", str(error), parent=win)
            return
        win.destroy()
        map_tab.info.set("Objectives saved.")
        if place_first:
            unit_info.want(escape.add)
            map_tab.info.set("Now click the tile where Leif escapes.")
        if skipped:
            messagebox.showinfo("Rout", "These enemies share a character with a player or NPC unit, so the game cannot "
                                "count them separately and rout ignores them: " + ", ".join(known.get(i, i) for i in skipped))

    row_ = ttk.Frame(win, padding=8)
    row_.pack()
    ttk.Button(row_, text="Save", command=save).pack(side="left", padx=4)
    ttk.Button(row_, text="Cancel", command=win.destroy).pack(side="left", padx=4)
    win.transient(core.root)
    return save
