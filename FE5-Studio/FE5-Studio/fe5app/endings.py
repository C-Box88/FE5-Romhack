"""Ending events: plain names for the fixed steps, safe placement and background scenes."""
from tkinter import messagebox
from tkinter import ttk
import re
import tkinter as tk
from . import core
from ._later import later
# defined further on; only used once the program is running
chapter_tab = later("chapter_tab")
talk_tab = later("talk_tab")
added_content = later("added_content")
step_editor = later("step_editor")
flow_tab = later("flow_tab")

SCENE = "Background scene"
NEW = "(new conversation)"
ANYONE = "(always)"

# (pattern, what the step list shows); names are read from the calls and from how the chapters use them
PLAIN = [(re.compile(pattern), text) for pattern, text in (
    (r"CALL_ASM_LOOP rlASMCSaveActiveUnit(ClearHDMA|DataChapterEnd)$", "[Save] Store the units' progress"),
    (r"CALL_ASM_LOOP rlASMCSave(ChapterTurncount|ChapterAndTurncount)$", "[Save] Record the chapter's turn count"),
    (r"CALL_ASM_LOOP rlASMCSetUnitsLeftBehindAsCaptured$", "[Save] Units left behind count as captured"),
    (r"CALL_ASM_LOOP rlASMCChapterEnd$", "[End] Go to the next chapter"),
    (r"CALL_ASM_LOOP rlASMCDialogueWithBGEnd$", "[Scene] Close the background scene"),
    (r"CALL_ASM_LOOP rlASMCDialogueWithBGEndFadeOut$", "[Scene] Close the background scene, stay dark"),
    (r"STORE_BYTE bBufferINIDISP, INIDISP_Setting\(false, 0\)$", "[Screen] Hold the screen black"),
    (r"HALT_UNTIL_BYTE_SKIPPABLE bBufferINIDISP, INIDISP_Setting\(false, 15\)$", "[Screen] Wait until fully bright"),
    (r"HALT_UNTIL_WORD_SKIPPABLE wDialogueEngineStatus, \$0000$", "[Scene] Wait for the dialogue to finish"),
)]
SCENE_LINE = re.compile(r"(?:macroDialogueWithBG (dialogue\w+), *(\d+)|STORE_LONG lEventEngineLongParameter, *(dialogue\w+))$")
CHAPTER_END = re.compile(r"CALL_ASM_LOOP rlASMC(FinalChapterEnd|ChapterEnd)$")
# the last steps of an ending, which new steps must not follow
CLOSERS = re.compile(r"($|YIELD$|FADE_OUT\b|STORE_BYTE bBufferINIDISP|PLAY_SOUND_FORCED \$00E7$)")

def code(line):
    return line.split(";")[0].strip()

def said(label):
    """A conversation's own name, or its first words."""
    if chapter_tab.own_name(label):
        return chapter_tab.own_name(label)
    for key, at in talk_tab.talks.items():
        if talk_tab.words[at].strip() == label:
            return f'"{flow_tab.first_words(key)[:40]}"'
    return label

def plain(line):
    """What the step list shows for an ending step, or None to show it as usual."""
    text = code(line)
    if m := SCENE_LINE.match(text):
        if m[1]:
            return f"Scene, background {m[2]}: {said(m[1])}"
        return f"Scene continues: {said(m[3])}"
    return next((shown for pattern, shown in PLAIN if pattern.match(text)), None)

def jump_targets(text_lines):
    """Labels that a script jumps to. They are places inside a script, not the start of a new one."""
    return set(re.findall(r"\bJUMP\w*[ \t]+(_\w+)", "\n".join(text_lines)))

def safe_spot(at):
    """Move a new step's position so that it is not inside a background scene or after the chapter ends."""
    a, z = chapter_tab.span
    lines = [code(x) for x in chapter_tab.lines]
    ends = [i for i in range(a, z) if CHAPTER_END.match(lines[i])]
    if not ends:
        return at
    starts = [i for i in range(a, z) if lines[i].startswith("macroDialogueWithBG ")]
    for k, start in enumerate(starts):
        limit = starts[k + 1] if k + 1 < len(starts) else z
        close = next((i for i in range(start, limit) if "rlASMCDialogueWithBGEnd" in lines[i]), None)
        if close is None:
            continue
        after = close + 1
        while after < limit and re.match(r"($|YIELD$|HALT_UNTIL|STORE_BYTE bBufferINIDISP)", lines[after]):
            after += 1
        if start < at < after:
            at = after
    last = ends[-1]
    while last > a and CLOSERS.match(lines[last - 1]):
        last -= 1
    return min(at, last)

def scene_lines(label, background, who=None, skip=None):
    """A background conversation, opened and closed the way the original endings do it."""
    body = [f"macroDialogueWithBG {label}, {background}", "YIELD",
            "HALT_UNTIL_WORD_SKIPPABLE wDialogueEngineStatus, $0000", "FADE_OUT 1", "YIELD",
            "CALL_ASM_LOOP rlASMCDialogueWithBGEndFadeOut", "STORE_BYTE bBufferINIDISP, INIDISP_Setting(false, 0)"]
    if who:
        body = [f"macroASMCCountAllUnitsAlive {who}", f"JUMP_FALSE {skip}"] + body + [skip]
    return body

def new_scene_talk():
    """A new conversation laid out for a background: without the map text box command."""
    label = added_content.create_talk(None)
    words = talk_tab.words
    at = next(i for i, x in enumerate(words) if x.strip() == label)
    box = next(i for i in range(at, len(words)) if words[i].strip() == ".byte $09")
    del words[box]
    added_content.write_extra("Talk", added_content.split_extra(words)[1])
    talk_tab.index_talks()
    talk_tab.show_talk()
    return label

def scene_dialog(position):
    """Ask for the conversation and background, then add the scene at this step."""
    block = chapter_tab.titles.get(chapter_tab.block_box.get())
    win = core.window(SCENE)
    talks = {k: talk_tab.words[at].strip() for k, at in talk_tab.talks.items()}
    people = added_content.people()
    talk, background, who = tk.StringVar(value=NEW), tk.StringVar(value="1"), tk.StringVar(value=ANYONE)
    for row, (text, var, values) in enumerate((("Conversation", talk, [NEW] + list(talks)),
                                               ("Background", background, ["1", "2", "3", "4"]),
                                               ("Only if alive", who, [ANYONE] + sorted(people)))):
        ttk.Label(win, text=text).grid(row=row, column=0, sticky="e", padx=6, pady=4)
        ttk.Combobox(win, textvariable=var, values=values, state="readonly", width=34).grid(row=row, column=1, padx=6)

    def ok():
        unit = None if who.get() == ANYONE else people.get(who.get())
        number = 1
        while any(f"_SkipScene{number}" in x for x in chapter_tab.lines):
            number += 1
        skip = f"_SkipScene{number}"
        size = len(scene_lines("x", 1, unit, skip))
        if added_content.room_left() < 4 * size:
            messagebox.showerror("No room", "The original chapters have no room for more steps. Delete some first.", parent=win)
            return
        label = talks.get(talk.get()) or new_scene_talk()
        a, z = chapter_tab.blocks[block]
        chapter_tab.span[:] = a, z
        at = safe_spot(a + min(position, z - a))
        chapter_tab.lines[at:at] = ["          " + x for x in scene_lines(label, background.get(), unit, skip)]
        chapter_tab.dirty["events"] = True
        win.destroy()
        step_editor.save_events()

    ttk.Label(win, wraplength=340, text="Shows the conversation over a background picture. Write its words on the "
              "Dialogue tab; double-click the blue step to get there.").grid(row=3, column=0, columnspan=2, padx=8, pady=4)
    ttk.Button(win, text="Add", command=ok).grid(row=4, column=0, columnspan=2, pady=8)
