"""Death quotes."""
from tkinter import messagebox
from tkinter import ttk
import csv
import re
import tkinter as tk
from . import core, people_tab, naming, grouping, chapter_tab, talk_tab, added_content

# ---- Death quotes ----
death_file = core.project / "tables/DIALOGUE/DeathQuoteTable.csv"
ANYTIME = "Any chapter"

def custom_quotes():
    return core.project / "custom/DeathQuotes.asm"

def quote_text(label):
    """The words of a quote: one line per line, a blank line between text boxes."""
    for path in [custom_quotes()] + sorted((core.project / "text_dialogues").glob("*.asm")):
        if not path.exists():
            continue
        m = re.search(rf"(?ms)^{label}[ \t]*(?:;[^\n]*)?$(.*?)^[ \t]*\.byte EndText", path.read_text(encoding="utf-8"))
        if m:
            boxes = [re.findall(r'(?m)^\s*\.text "(.*)"', part) for part in re.split(r"\.byte WaitForA", m[1])]
            return "\n\n".join("\n".join(b).replace('""', '"') for b in boxes if b)
    return ""

def quote_row(data, who, when):
    return next((r for r in data[1:] if len(r) > 4 and r[1] == who and r[2] == when), None)

def move_death_table():
    """The table has no room to grow where it is, so it moves to free space."""
    build_file = core.project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if "aDeathQuoteTable moved" in text:
        return False
    old = re.search(r'(?m)^[ \t]*aDeathQuoteTable[ \t]+\.include "tables/DIALOGUE/DeathQuoteTable\.casm"[^\n]*\n[ \t]*\.word 0[^\n]*$', text)
    if not old:
        raise ValueError("buildfile.asm is laid out differently, so a new quote cannot be added.")
    saved = death_file.with_name(death_file.name + ".original")
    size = 7 * (len([r for r in core.rows(saved if saved.exists() else death_file) if r]) - 1) + 2
    people_tab.backup(build_file)
    build_file.write_text(text[:old.start()] + f"      .fill {size}  ; aDeathQuoteTable moved" + text[old.end():], encoding="utf-8")
    return True

def save_quote(who, when, words_):
    boxes = [p for p in re.split(r"\n\s*\n", words_.strip()) if p.strip()]
    pages = [page for box in boxes for page in talk_tab.pages_of(box, 36)]
    if not pages:
        raise ValueError("Type the quote first.")
    data = [r for r in core.rows(death_file) if r]
    row = quote_row(data, who, when)
    label = f"dialogueDeathQuote{who}{when}"
    block = [label]
    for n, page in enumerate(pages):
        block += (["\t.byte ScrollText"] if n else []) + talk_tab.text_lines(page) + ["\t.byte WaitForA"]
    block += ["\t.byte EndText", ""]
    added = row is None
    if added:
        # keep the flag the game would have set for this death
        usual = quote_row(data, who, "AnyChapter")
        flag = usual[3] if usual else "FlagPlayerDeath" if grouping.default_groups().get(who) == "Player characters" else "None"
        row = [f"{who}{when}DeathQuote", who, when, flag, label]
        data.insert(len(data) if when == "AnyChapter" else 1, row)  # chapter entries must come first
    row[4] = label
    path = custom_quotes()
    path.parent.mkdir(exist_ok=True)
    old = path.read_text(encoding="utf-8") if path.exists() else '.enc "DialogueCharacters"\n'
    old = re.sub(rf"(?ms)^{label}\n.*?\.byte EndText\n+", "", old)
    moved = added and move_death_table()
    text = old.rstrip() + "\n\n" + "\n".join(block)
    if moved:
        text += '\naDeathQuoteTable .include "../tables/DIALOGUE/DeathQuoteTable.casm"\n  .word 0\n'
    people_tab.backup(death_file)
    with open(death_file, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(data)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")
    added_content.write_installer()
    build_file = core.project / "buildfile.asm"
    text = build_file.read_text(encoding="utf-8")
    if '"custom/_Installer.asm"' not in text:
        people_tab.backup(build_file)
        build_file.write_text(text.rstrip() + '\n\n* = $5C8000\n.logical $398000\n.include "custom/_Installer.asm"\n.here\n', encoding="utf-8")

def death_quote():
    who = people_tab.current[0]
    if not who:
        return
    win = core.window("Death quote: " + naming.nicks().get(who, who))
    when = tk.StringVar()
    codes = {}
    def labels():
        data = core.rows(death_file)
        codes.clear()
        for code, name in [("AnyChapter", ANYTIME)] + [(f.stem, chapter_tab.chapter_title(f)) for f in chapter_tab.files]:
            own = " (has its own)" if quote_row(data, who, code) else ""
            codes[f"{name}  [{code}]{own}"] = code
        return list(codes)
    choice = ttk.Combobox(win, textvariable=when, state="readonly", width=52)
    choice.pack(padx=8, pady=8)
    box = tk.Text(win, width=40, height=8, wrap="word", undo=True, bg=chapter_tab.steps.cget("bg"), fg=chapter_tab.steps.cget("fg"),
                  insertbackground=chapter_tab.steps.cget("fg"))
    box.pack(padx=8)
    note = ttk.Label(win, wraplength=340, padding=8)
    note.pack()

    def load(_=None):
        data = core.rows(death_file)
        code = codes[when.get()]
        row = quote_row(data, who, code)
        shown = row or quote_row(data, who, "AnyChapter")
        box.delete("1.0", "end")
        box.insert("1.0", quote_text(shown[4]) if shown and shown[4] != "None" else "")
        note.config(text=("This quote plays " + ("unless a chapter has its own." if code == "AnyChapter" else "only in this chapter.")
                          if row else "No quote of its own here yet; saving creates one.") +
                    "\n3 lines per box. A blank line starts a new box.")

    def refresh_choices(code):
        choice.config(values=labels())
        when.set(next(k for k, v in codes.items() if v == code))
        load()

    def save():
        code = codes[when.get()]
        try:
            save_quote(who, code, box.get("1.0", "end"))
        except Exception as error:
            messagebox.showerror("Not saved", str(error), parent=win)
            return
        refresh_choices(code)
        messagebox.showinfo("Saved", "Death quote saved.", parent=win)

    choice.bind("<<ComboboxSelected>>", load, add="+")
    ttk.Button(win, text="Save quote", command=save).pack(pady=(0, 8))
    refresh_choices("AnyChapter")
    return save, box, refresh_choices

ttk.Button(people_tab.right, text="Death quote...", command=death_quote).grid(row=19, column=2, columnspan=2, pady=8)
