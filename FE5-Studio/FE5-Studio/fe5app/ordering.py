"""Chapter order."""
from tkinter import messagebox
from tkinter import ttk
import csv
import re
import tkinter as tk
from . import core, people_tab, chapter_tab, map_tab, added_content, chapter_setup, wipe, gaiden

# ---- Chapter order ----
# Slot names (Chapter01, Chapter02x, ...) stay where they are because the game counts by them.
# What moves is each slot's contents, with the chapter part of every name rewritten to match.
CHAPTER_TOKEN = re.compile(r"Chapter\d+x?(?!\d)")

def reorder_chapters(order):
    """order[k] is the index of the chapter that moves into slot k. Returns the backup folder."""
    moves = {chapter_tab.files[src].stem: chapter_tab.files[k].stem for k, src in enumerate(order) if src != k}
    if not moves:
        return None
    rename_ = lambda t: CHAPTER_TOKEN.sub(lambda m: moves.get(m[0], m[0]), t)
    original = lambda p: p.with_name(p.name + ".original")
    read = lambda p: p.read_text(encoding="utf-8")
    titles_ = [chapter_tab.chapter_title(f) for f in chapter_tab.files]
    out, labels = {}, {}  # path -> text, bytes, table rows, or None to delete

    for old, new in moves.items():
        for folder_, end, keep_original in (("events", ".event", True), ("text_dialogues", "Dialogue.asm", True),
                                            ("custom", "Units.asm", False), ("custom", "Talk.asm", False), ("maps", ".bin", False)):
            source, target = core.project / folder_ / (old + end), core.project / folder_ / (new + end)
            if keep_original and source.exists() != target.exists():
                raise ValueError(f"{old} and {new} do not have the same kinds of files, so they cannot trade places.")
            if not source.exists():
                out[target] = None
            elif end == ".bin":
                out[target] = source.read_bytes()
            else:
                out[target] = rename_(read(source))
                if end == ".event":
                    out[target] = gaiden.for_slot(out[target], gaiden.has_gaiden(new))
                if end in ("Dialogue.asm", "Talk.asm"):
                    for label in re.findall(r"(?m)^(dialogue\w+)", read(source)):
                        if not label.endswith("Title") and rename_(label) != label:
                            labels[label] = rename_(label)
                if keep_original:
                    out[original(target)] = rename_(chapter_setup.original_text(source))

    # chapter tables: every column after the name belongs to the chapter
    for path in (core.project / "tables/CHAPTERS").glob("*.csv"):
        now = core.rows(path)
        was = core.rows(original(path) if original(path).exists() else path)
        for table_, dest in ((now, path), (was, original(path))):
            where = {}
            for i, r in enumerate(table_):
                if r and (m := CHAPTER_TOKEN.search(r[0])):
                    where[m[0], r[0][:m.start()] + r[0][m.end():]] = i
            old_rows = [r[:] for r in table_]
            for (stem, rest), i in where.items():
                if stem in moves:
                    j = where.get((moves[stem], rest))
                    if j is None:
                        raise ValueError(f"{path.name} has no matching row for {moves[stem]}.")
                    table_[j][1:] = [rename_(v) for v in old_rows[i][1:]]
            out[dest] = table_

    # custom maps live at an address set by their row, so give them new ones
    chapter_table = core.project / "tables/CHAPTERS/ChapterDataTable.csv"
    build_file = core.project / "buildfile.asm"
    build_text = read(build_file)
    block_ = r'\n\n\* = \$\w+\n\.logical \$\w+\n\.binary "maps/(\w+)\.bin"\n\.here'
    mapped = [moves.get(s, s) for s in re.findall(block_, build_text)]
    build_text = re.sub(block_, "", build_text).rstrip() + "\n"
    for stem in mapped:
        i = next(i for i, r in enumerate(out[chapter_table]) if r and r[0] == stem + "ChapterData")
        address = (0x34 + i * 0x1000 // 0x8000) << 16 | 0x8000 + i * 0x1000 % 0x8000
        row = out[chapter_table][i]
        if row[5].startswith("$") and 0 < int(row[5][1:], 16) - int(row[4][1:], 16) < 0x1000:  # changes after the map
            row[5] = f"${address + int(row[5][1:], 16) - int(row[4][1:], 16):06X}"
        out[chapter_table][i][4] = f"${address:06X}"
        build_text += f'\n* = ${0x5A0000 + i * 0x1000:06X}\n.logical ${address:06X}\n.binary "maps/{stem}.bin"\n.here\n'

    # death quotes and other dialogue tables refer to chapters by name
    for path in list((core.project / "tables/DIALOGUE").glob("*.csv")) + [core.project / "custom/DeathQuotes.asm", core.project / "custom/BattleQuotes.asm", core.project / "custom/Escapes.asm"]:
        if path.exists() and rename_(read(path)) != read(path):
            out[path] = rename_(read(path))

    # anything else that points at a conversation that just changed its name
    word = re.compile(r"\bdialogue\w+")
    relabel = lambda t: word.sub(lambda m: labels.get(m[0], m[0]), t)
    out[build_file] = relabel(build_text)
    for path in core.project.rglob("*"):
        if path.suffix in (".asm", ".event", ".inc", ".csv") and path not in out and "backups" not in path.parts:
            text = path.read_text(encoding="utf-8", errors="surrogateescape")
            if relabel(text) != text:
                out[path] = relabel(text)

    # names you typed, such as "Ch1-Opening", follow their chapter and take its new number
    def renumber(text, old, new):
        a, b = old[7:].lstrip("0"), new[7:].lstrip("0")
        return re.sub(rf"(?i)\b(ch(?:apter|p|\.)?[ _-]?)0*{a}(?![0-9a-z])", lambda m: m[1] + b, text)
    renamed = {}
    for key, value in chapter_tab.own_names.items():
        stem, label = key.split("/", 1)
        if stem in moves:
            key, value = f"{moves[stem]}/{rename_(label)}", renumber(value, stem, moves[stem])
        renamed[key] = value

    saved_at = wipe.back_up_everything("reorder")
    before = {p: p.read_bytes() if p.exists() else None for p in out}
    try:
        for path, content in out.items():
            if content is None:
                path.unlink(missing_ok=True)
                continue
            if path.suffix != ".original" and path.parent.name not in ("maps", "custom"):
                people_tab.backup(path)
            path.parent.mkdir(exist_ok=True)
            if isinstance(content, bytes):
                path.write_bytes(content)
            elif isinstance(content, list):
                with open(path, "w", newline="", encoding="utf-8") as f:
                    csv.writer(f).writerows(content)
            else:
                path.write_text(content, encoding="utf-8", errors="surrogateescape")
        # chapter names go with their chapters, wherever the title text is kept
        for k, src in enumerate(order):
            pattern = chapter_tab.title_pattern(chapter_tab.files[k])
            for d in (core.project / "text_dialogues").glob("*.asm"):
                text = read(d)
                if src != k and pattern.search(text):
                    before.setdefault(d, d.read_bytes())
                    people_tab.backup(d)
                    safe = titles_[src].replace('"', '""')
                    d.write_text(pattern.sub(lambda m: m[1] + safe + m[3], text), encoding="utf-8")
        if (core.project / "custom/_Installer.asm").exists():
            added_content.write_installer()
    except Exception:
        for path, data in before.items():
            if data is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(data)
        raise
    chapter_tab.own_names.clear()
    chapter_tab.own_names.update(renamed)
    chapter_tab.keep_own_names()
    return saved_at

def order_dialog():
    if any(chapter_tab.dirty.values()):
        messagebox.showinfo("Chapter order", "Save your chapter changes first (Save all).")
        return
    win = core.window("Chapter order")
    order = list(range(len(chapter_tab.files)))
    names_ = [chapter_tab.chapter_title(f) for f in chapter_tab.files]
    holder_ = ttk.Frame(win, padding=8)
    holder_.pack(fill="both", expand=True)
    box = tk.Listbox(holder_, width=60, height=24, exportselection=False, bg=chapter_tab.steps.cget("bg"), fg=chapter_tab.steps.cget("fg"))
    core.scrolled(box)

    def draw(select):
        top = box.yview()[0]
        box.delete(0, "end")
        for k, src in enumerate(order):
            was = f"   (was {chapter_tab.files[src].stem})" if src != k else ""
            box.insert("end", f"{chapter_tab.files[k].stem}:  {names_[src]}{was}")
        box.yview_moveto(top)
        box.selection_set(select)
        box.see(select)

    def move(step):
        if box.curselection():
            k = box.curselection()[0]
            if 0 <= k + step < len(order):
                order[k], order[k + step] = order[k + step], order[k]
                draw(k + step)

    def apply():
        if order == list(range(len(chapter_tab.files))):
            win.destroy()
            return
        if not messagebox.askyesno("Chapter order", "Move maps, units, events, dialogue and names to their new "
                                   "places? A backup is made first.", parent=win):
            return
        try:
            saved_at = reorder_chapters(order)
        except Exception as error:
            messagebox.showerror("Not reordered", str(error), parent=win)
            return
        win.destroy()
        map_tab.drawn.clear()
        chapter_tab.chapter_list.delete(0, "end")
        for f in chapter_tab.files:
            chapter_tab.chapter_list.insert("end", chapter_tab.chapter_title(f))
        chapter_tab.chapter_list.selection_set(chapter_tab.chapter[0])
        chapter_tab.load_chapter(chapter_tab.chapter[0])
        messagebox.showinfo("Chapter order", f"Done. Backup: {saved_at}\n\nBuild and play each moved chapter to check it.")

    buttons_ = ttk.Frame(win, padding=8)
    buttons_.pack(fill="x")
    for text, command in (("Move up", lambda: move(-1)), ("Move down", lambda: move(1)),
                          ("Apply order", apply), ("Cancel", win.destroy)):
        ttk.Button(buttons_, text=text, command=command).pack(side="left", padx=(0, 6))
    draw(chapter_tab.chapter[0])
    win.transient(core.root)
    win.grab_set()

ttk.Button(chapter_setup.chapter_buttons, text="Chapter order...", command=order_dialog).pack(side="left", padx=6)
