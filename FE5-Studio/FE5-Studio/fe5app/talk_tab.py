"""Dialogue editor."""
from tkinter import messagebox
from tkinter import ttk
import re
import textwrap
import tkinter as tk
from . import core, people_tab, naming, chapter_tab
from ._later import later
# defined further on; only used once the program is running
added_content = later("added_content")
chapter_setup = later("chapter_setup")
step_editor = later("step_editor")

# ---- Dialogue ----
TEXT = re.compile(r'\s*\.text "(.*)"')
SLOT = re.compile(r"\s*\.byte (Left|Right)_[Ss]lot\b")
LOAD = re.compile(r"\s*\.word LoadPortrait\s*(;.*)?$")
CLEAR = re.compile(r"\s*\.word ClearPortrait\s*(;.*)?$")
WHO = re.compile(r"\s*\.word (\w+_(?:portrait|potrait)\w*)")
SCROLL = re.compile(r"\s*\.byte ScrollText\b")

def seat(line, st):
    """Follow which side is talking and who is seated there. A box keeps its text position
    when its portrait changes, so reusing it still needs a scroll."""
    if m := SLOT.match(line):
        st["slot"] = m[1]
    elif CLEAR.match(line):
        st["who"].pop(st["slot"], None)
    elif m := WHO.match(line):
        st["who"][st["slot"]] = m[1]

def parse(body):
    """Split a conversation into blocks, one per text box."""
    blocks_, part = [], []
    for line in body:
        part.append(line)
        if re.match(r"\s*\.byte WaitForA\b", line):
            blocks_.append({"lines": part})
            part = []
    blocks_.append({"lines": part})
    st = {"slot": "Left", "who": {}, "said": set()}
    for b in blocks_:
        for line in b["lines"]:
            if TEXT.match(line) and "slot" not in b:
                b.update(slot=st["slot"], who=st["who"].get(st["slot"]), said=st["slot"] in st["said"])
            seat(line, st)
        if "slot" in b:
            st["said"].add(b["slot"])
    return blocks_

STOCK = set()  # original boxes that rightly have no scroll command

def quirks(all_lines):
    found, start = set(), None
    for i, line in enumerate(all_lines):
        if re.match(r"dialogue\w+\s*$", line):
            start = i + 1
        elif start and re.match(r"\s*\.byte EndText\b", line):
            for b in parse(all_lines[start:i + 1]):
                if "slot" in b and b["said"]:
                    first = next(k for k, x in enumerate(b["lines"]) if TEXT.match(x))
                    if not any(SCROLL.match(x) or re.match(r"\s*\.byte NewLine\b", x) for x in b["lines"][:first]):
                        found.add(b["lines"][first].strip())
            start = None
    return found

def assemble(blocks_):
    """Join blocks, adding only the commands that an edit made necessary."""
    st = {"slot": "Left", "who": {}, "said": set()}
    out = []
    for b in blocks_:
        lines_ = b["lines"]
        anchor = None
        if "slot" in b:  # just before the text and its scroll or font commands
            anchor = next(i for i, x in enumerate(lines_) if TEXT.match(x))
            while anchor and (SCROLL.match(lines_[anchor - 1]) or ".byte $09" in lines_[anchor - 1]):
                anchor -= 1
        for i, line in enumerate(lines_):
            if i == anchor:
                side_, who = b["slot"], b["who"]
                add = []
                if who and st["who"].get(side_) != who:
                    add = [f"\t.byte {side_}_Slot"] + (["\t.word ClearPortrait", "\t.word RetractBox"] if side_ in st["who"] else [])
                    add += ["\t.word LoadPortrait", f"\t.word {who}"]
                elif st["slot"] != side_:
                    add = [f"\t.byte {side_}_Slot"]
                for new in add:
                    seat(new, st)
                    out.append(new)
                said = side_ in st["said"]
                first = next(k for k, x in enumerate(lines_) if TEXT.match(x))
                advances = any(SCROLL.match(x) or re.match(r"\s*\.byte NewLine\b", x) for x in lines_[:first])
                if said and not advances and lines_[first].strip() not in STOCK:  # without this the text prints over the last box
                    lines_.insert(i, "\t.byte ScrollText")
                elif not said and b["said"]:
                    lines_[i:] = [x for x in lines_[i:] if not SCROLL.match(x)]
                b["said"] = said
                line = lines_[i]
            seat(line, st)
            out.append(line)
        if "slot" in b:
            st["said"].add(b["slot"])
    return out

def text_of(b):
    return "\n".join(m[1].replace('""', '"') for x in b["lines"] if (m := TEXT.match(x)))

def pages_of(text, width=48):
    lines_ = [w for part in text.split("\n") if part.strip() for w in textwrap.wrap(part, width)]
    return [lines_[i:i + 3] for i in range(0, len(lines_), 3)]

def text_lines(page):
    out = []
    for n, line in enumerate(page):
        if n:
            out.append("\t.byte NewLine")
        safe = line.replace('"', '""')
        out.append(f'\t.text "{safe}"')
    return out

def new_block(slot, who, page):
    return {"lines": text_lines(page) + ["\t.byte WaitForA", ""], "slot": slot, "who": who, "said": False}

def set_message(blocks_, n, slot, who, text):
    """Change one box. Text too long for it flows into extra boxes."""
    b, pages = blocks_[n], pages_of(text)
    if not pages:
        raise ValueError("Type some words, or use Delete.")
    lines_ = b["lines"]
    if (slot, who) != (b["slot"], b["who"]):
        lines_ = [x for x in lines_ if not (SLOT.match(x) or LOAD.match(x) or CLEAR.match(x) or WHO.match(x))]
        b.update(slot=slot, who=who)
    if text != text_of(b):
        spots = [i for i, x in enumerate(lines_) if TEXT.match(x)]
        inside = [x for x in lines_[spots[0]:spots[-1] + 1] if not TEXT.match(x) and "NewLine" not in x]
        lines_ = lines_[:spots[0]] + text_lines(pages[0]) + inside + lines_[spots[-1] + 1:]
        blocks_[n + 1:n + 1] = [new_block(slot, who, p) for p in pages[1:]]
    b["lines"] = lines_

def delete_message(blocks_, n):
    drop = (TEXT, SCROLL, SLOT, LOAD, CLEAR, WHO)
    kept = [x for x in blocks_[n]["lines"] if not any(r.match(x) for r in drop)
            and not any(word in x for word in ("NewLine", "WaitForA", ".word RetractBox"))]
    del blocks_[n]
    blocks_[n]["lines"] = kept + blocks_[n]["lines"]

def tidy(body):
    """Drop portraits that are swapped out again before anyone says anything."""
    slot, slots = "Left", []
    for x in body:
        if m := SLOT.match(x):
            slot = m[1]
        slots.append(slot)
    gone = set()
    for i, x in enumerate(body):
        if not LOAD.match(x) or i + 1 >= len(body) or not WHO.match(body[i + 1]):
            continue
        for k in range(i + 2, len(body)):
            if TEXT.match(body[k]):
                break
            if slots[k] == slots[i] and (LOAD.match(body[k]) or CLEAR.match(body[k])):
                gone.update((i, i + 1))
                break
        else:
            gone.update((i, i + 1))
    seated, out, emptied = set(), [], False
    for i, x in enumerate(body):
        if i in gone or (emptied and ".word RetractBox" in x):
            continue
        emptied = bool(CLEAR.match(x)) and slots[i] not in seated
        if emptied:
            continue
        if CLEAR.match(x):
            seated.discard(slots[i])
        if WHO.match(x):
            seated.add(slots[i])
        out.append(x)
    return out

# ---- Who is on screen ----
def prefix_of(b):
    at = next(i for i, x in enumerate(b["lines"]) if TEXT.match(x))
    while at and (SCROLL.match(b["lines"][at - 1]) or ".byte $09" in b["lines"][at - 1]):
        at -= 1
    return at

def stage_before(n):
    """Walk the conversation up to box n: who sits where, and what each side last said."""
    st = {"slot": "Left", "who": {}, "said": set()}
    said = {}
    for k, b in enumerate(convo[:n + 1]):
        before = dict(st["who"])
        for x in b["lines"]:
            seat(x, st)
            for side_ in list(said):
                if st["who"].get(side_) != said[side_][1]:
                    del said[side_]
        if "slot" in b:
            st["said"].add(b["slot"])
            said[b["slot"]] = (text_of(b), st["who"].get(b["slot"]))
    return before, st["who"], said

def stage_of(n):
    """(clear left first, clear right first, newcomer on the other side) for box n."""
    before, now, _ = stage_before(n)
    b = convo[n]
    cleared, slot = set(), stage_before(n - 1)[1] if n else {}
    st = {"slot": "Left", "who": {}, "said": set()}
    for earlier in convo[:n]:
        for x in earlier["lines"]:
            seat(x, st)
    for x in b["lines"][:prefix_of(b)]:
        if CLEAR.match(x):
            cleared.add(st["slot"])
        seat(x, st)
    other = "Right" if b["slot"] == "Left" else "Left"
    joins = now.get(other) if now.get(other) != before.get(other) else None
    gone = {s_ for s_ in cleared if s_ in before}
    return "Left" in gone, "Right" in gone, joins

def set_stage(n, clear_left, clear_right, joins):
    if (clear_left, clear_right, joins) == stage_of(n):
        return
    b = convo[n]
    at = prefix_of(b)
    portrait_only = lambda x: SLOT.match(x) or LOAD.match(x) or CLEAR.match(x) or WHO.match(x) or ".word RetractBox" in x
    add = []
    for side_, wanted_ in (("Left", clear_left), ("Right", clear_right)):
        if wanted_:
            add += [f"\t.byte {side_}_Slot", "\t.word ClearPortrait", "\t.word RetractBox"]
    if joins:
        other = "Right" if b["slot"] == "Left" else "Left"
        add += [f"\t.byte {other}_Slot"]
        if stage_before(n)[0].get(other) and not (clear_left if other == "Left" else clear_right):
            add += ["\t.word ClearPortrait", "\t.word RetractBox"]
        add += ["\t.word LoadPortrait", f"\t.word {joins}"]
    b["lines"] = add + [x for x in b["lines"][:at] if not portrait_only(x)] + b["lines"][at:]

class Chat:
    """A conversation drawn as it reads in game: left speakers left, right speakers right."""
    def __init__(self, parent):
        self.canvas = tk.Canvas(parent, highlightthickness=0, width=420)
        core.scrolled(self.canvas)
        self.rows, self.chosen, self.anchor = [], None, None
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<Shift-Button-1>", self.drag)
        self.canvas.bind("<Control-c>", lambda e: copy_lines())
        self.canvas.bind("<Control-v>", lambda e: paste_lines())
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<Configure>", lambda e: self.draw())

    def set(self, rows_):
        self.rows, self.chosen = rows_, None
        self.draw()

    def draw(self):
        c = self.canvas
        dark = core.cfg.get("dark", True)
        c.delete("all")
        c.config(bg="#2b2d31" if dark else "#ffffff")
        width, y = max(c.winfo_width(), 420), 4
        for k, (side_, name, text, who, note) in enumerate(self.rows):
            tag = f"row{k}"
            if note:
                c.create_text(width // 2, y + 8, text=note, fill="#9ca3af", tags=tag)
                y += 20
            left = side_ == "Left"
            x = 56 if left else width - 56
            words_ = c.create_text(x, y + 20, text=text, anchor="nw" if left else "ne", width=width - 150,
                                   fill="#ffffff", tags=tag)
            c.create_text(x, y + 3, text=name, anchor="nw" if left else "ne", fill="#facc15" if dark else "#92400e", tags=tag)
            x1, y1, x2, y2 = c.bbox(words_)
            bubble = c.create_rectangle(x1 - 6, y1 - 3, x2 + 6, y2 + 4, fill="#24397a", width=3 if k in self.marked() else 1,
                                        outline="#facc15" if k in self.marked() else "#6b7bb5", tags=tag)
            c.tag_lower(bubble, words_)
            picture = face_for(who)
            if picture:
                c.create_image(4 if left else width - 4, y, image=picture, anchor="nw" if left else "ne", tags=tag)
            y = max(y2 + 12, y + 68)
        c.config(scrollregion=(0, 0, width, y))

    def row_at(self, event):
        y = self.canvas.canvasy(event.y)
        hits = [t for item in self.canvas.find_overlapping(0, y - 6, 2000, y + 6) for t in self.canvas.gettags(item) if t.startswith("row")]
        return int(hits[0][3:]) if hits else None

    def click(self, event):
        self.canvas.focus_set()
        k = self.row_at(event)
        if k is not None:
            self.selection_set(k)
            pick_line()

    def drag(self, event):
        if event.y < 0 or event.y > self.canvas.winfo_height():
            self.canvas.yview_scroll(-1 if event.y < 0 else 1, "units")
        k = self.row_at(event)
        if k is not None and k != self.chosen and self.anchor is not None:
            self.chosen = k
            self.draw()
            pick_line()

    def marked(self):
        if self.chosen is None:
            return []
        return list(range(min(self.anchor, self.chosen), max(self.anchor, self.chosen) + 1))

    # the same calls the old list answered
    def curselection(self):
        return () if self.chosen is None else (self.chosen,)

    def selection_set(self, k):
        self.chosen = self.anchor = k
        self.draw()

    def selection_clear(self, *_):
        self.chosen = None

    def see(self, k):
        box = self.canvas.bbox(f"row{k}")
        total = self.canvas.bbox("all")
        top, bottom = self.canvas.yview()
        if box and total and not (top * total[3] <= box[1] and box[3] <= bottom * total[3]):
            self.canvas.yview_moveto(max(0, box[1] - 80) / total[3])

def number_for(who):
    """Portrait table position for a dialogue portrait name, or -1."""
    return {k.lower(): v for k, v in portrait_ids().items()}.get((who or "").lower(), -1)

def face_for(who, scale=1):
    number_ = number_for(who)
    return core.face(list(core.portraits)[number_], scale) if 0 <= number_ < len(core.portraits) else None

backdrop, after_show = [None], []  # filled in by backgrounds.py

def draw_stage(n):
    """Preview the two portraits and text boxes at this line."""
    scene_.delete("all")
    if backdrop[0]:
        scene_.create_image(0, 0, image=backdrop[0], anchor="nw")
    if n is None:
        return
    _, seated, said = stage_before(n)
    for side_, x, top in (("Left", 14, 4), ("Right", 226, 222)):
        picture = face_for(seated.get(side_), 2)
        if picture:
            scene_.create_image(x, 84, image=picture, anchor="nw")
        if side_ in said:
            now = convo[n]["slot"] == side_
            scene_.create_rectangle(4, top, 332, top + 74, fill="#24397a", outline="#facc15" if now else "#55618f", width=2)
            scene_.create_text(14, top + 10, anchor="nw", width=310, fill="#ffffff" if now else "#8b93b5", text=said[side_][0])

page_ = chapter_tab.pages["Dialogue"]
top = ttk.Frame(page_)
top.pack(fill="x", pady=4)
talk_box = ttk.Combobox(top, state="readonly", width=45)
talk_box.pack(side="left")
editor = ttk.Frame(page_, padding=(0, 6))
editor.pack(side="bottom", fill="x")
talk_middle = ttk.Frame(page_)
talk_middle.pack(fill="both", expand=True)
stage_side = ttk.Frame(talk_middle)
stage_side.pack(side="right", fill="y", padx=(8, 0))
ttk.Label(stage_side, text="As it looks in game").pack()
scene_ = tk.Canvas(stage_side, width=336, height=300, bg="#16291c", highlightthickness=0)
scene_.pack()
chat_holder = ttk.Frame(talk_middle)
chat_holder.pack(side="left", fill="both", expand=True)
talk = Chat(chat_holder)
words, talks, convo, shown_at = [], {}, [], []
speakers = {}
side_var, who_var = tk.StringVar(value="Left"), tk.StringVar()
portrait_box = ttk.Label(editor)
portrait_box.grid(row=0, column=0, rowspan=4, padx=(0, 8))
ttk.Combobox(editor, textvariable=side_var, values=["Left", "Right"], state="readonly", width=7).grid(row=0, column=1, sticky="w")
who_box = ttk.Combobox(editor, textvariable=who_var, state="readonly", width=34)
who_box.grid(row=0, column=2, sticky="w", padx=6)
ttk.Button(editor, text="Pick by picture...", command=lambda: pick_any_portrait()).grid(row=0, column=3, sticky="w")
entry = tk.Text(editor, height=3, width=52, wrap="word", undo=True)
entry.grid(row=1, column=1, columnspan=2, sticky="we", pady=4)
stage_row = ttk.Frame(editor)
stage_row.grid(row=2, column=1, columnspan=2, sticky="w", pady=(0, 4))
clear_left, clear_right, joins_var = tk.BooleanVar(), tk.BooleanVar(), tk.StringVar(value="(no change)")
ttk.Label(stage_row, text="Before this line:").pack(side="left")
ttk.Checkbutton(stage_row, text="clear left", variable=clear_left).pack(side="left", padx=4)
ttk.Checkbutton(stage_row, text="clear right", variable=clear_right).pack(side="left", padx=4)
ttk.Label(stage_row, text="  other side shows").pack(side="left")
joins_box = ttk.Combobox(stage_row, textvariable=joins_var, state="readonly", width=20)
joins_box.pack(side="left", padx=4)
buttons = ttk.Frame(editor)
buttons.grid(row=3, column=1, columnspan=2, sticky="w")

DEFS = "text_dialogues/PortraitDefinitions.asm"
ADDED = "; FE5 Studio"
DEFINITION = r"^[ \t]*(\w+_(?:portrait|potrait)\w*)[ \t]*=[ \t]*\$(\w+)"

def portrait_ids():
    text = (core.project / DEFS).read_text(encoding="utf-8")
    return {m[0]: int(m[1], 16) for m in re.findall(DEFINITION, text, re.M)}

def sync_speakers():
    """Give every added character a dialogue name that points at its current portrait."""
    path = core.project / DEFS
    text = path.read_text(encoding="utf-8")
    lines_ = text.rstrip("\n").split("\n")
    manual = {m[1].lower() for l in lines_ if ADDED not in l and (m := re.match(DEFINITION, l))}
    order = list(core.portraits)
    wanted_ = {}
    for name in list(core.chars)[342:]:  # the game shipped with 342 characters
        symbol = f"{name.lower()}_portrait"
        if symbol not in manual and core.pid_of(name) in order:
            wanted_[symbol] = f"{symbol} = ${order.index(core.pid_of(name)):04X}  {ADDED}"
    out = []
    for l in lines_:
        m = re.match(DEFINITION, l)
        out.append(wanted_.pop(m[1].lower(), l) if m and ADDED in l else l)
    out += wanted_.values()
    if out != lines_:
        people_tab.backup(path)
        path.write_text("\n".join(out) + "\n", encoding="utf-8")

def find_speakers():
    sync_speakers()
    known = {k.lower(): v for k, v in naming.shown_names().items() if v}
    labels = {}
    for symbol in portrait_ids():
        base, extra = re.match(r"(\w+?)_(?:portrait|potrait)(\w*)", symbol).groups()
        label = known.get(base.lower(), base.title())
        if extra:
            label += " (angry)" if symbol.lower() == "leif_portrait2" else f" (alternate {extra})"
        labels[symbol] = label
    seen = list(labels.values())
    speakers.clear()
    speakers.update({(v if seen.count(v) == 1 else f"{v} ({p.split('_')[0]})"): p for p, v in labels.items()})
    who_box.config(values=sorted(speakers))
    joins_box.config(values=["(no change)"] + sorted(speakers))

def label_of(who):
    return next((k for k, v in speakers.items() if v.lower() == (who or "").lower()), who or "(no portrait)")

def show_face(_=None):
    picture = face_for(speakers.get(who_var.get(), who_var.get()), 2)
    portrait_box.config(image=picture or "")

def pick_any_portrait():
    """Choose the speaker by picture, including portraits the game never gave a dialogue name."""
    def chosen(pid):
        number_ = list(core.portraits).index(pid)
        symbol = next((k for k, v in portrait_ids().items() if v == number_), None)
        if not symbol:
            symbol = f"fe5s_{pid.lower()}_portrait"
            path = core.project / DEFS
            people_tab.backup(path)
            text = path.read_text(encoding="utf-8").rstrip("\n")
            path.write_text(f"{text}\n{symbol} = ${number_:04X}  {ADDED}\n", encoding="utf-8")
        find_speakers()
        who_var.set(label_of(symbol))
        show_face()
    core.pick(core.portraits, core.face, chosen)

def dialogue_file():
    return core.project / "text_dialogues" / (chapter_tab.files[chapter_tab.chapter[0]].stem + "Dialogue.asm")

def index_talks():
    talks.clear()
    for i, line in enumerate(words):
        if m := re.match(r"(dialogue\w+)\s*$", line):
            name = chapter_tab.title(m[1], "Talk") if chapter_tab.own_name(m[1]) else chapter_tab.title(m[1].split("Chapter", 1)[-1].lstrip("0123456789xAB"), "Talk")
            talks[name if name not in talks else f"{name} ({m[1]})"] = i

def load_dialogue():
    path = dialogue_file()
    words[:] = added_content.with_extra(path.read_text(encoding="utf-8").split("\n"), "Talk") if path.exists() else []
    index_talks()
    STOCK.clear()
    if path.exists():
        STOCK.update(quirks(chapter_setup.original_text(path).split("\n")))
    for key in sorted(talks, key=talks.get, reverse=True):  # repair boxes saved without a scroll
        a, z = body_range(key)
        fixed = assemble(parse(words[a:z]))
        if fixed != words[a:z]:
            words[a:z] = fixed
            chapter_tab.dirty["dialogue"] = True
    index_talks()
    talk_box.config(values=list(talks))
    talk_box.set(next(iter(talks), ""))
    find_speakers()
    show_talk()

def body_range(key=None):
    start = talks[key or talk_box.get()] + 1
    for i in range(start, len(words)):
        if re.match(r"dialogue\w+\s*$", words[i]):
            break
        if re.match(r"\s*\.byte EndText\b", words[i]):
            return start, i + 1
    return start, start

def show_talk(_=None, select=0):
    convo[:] = parse(words[slice(*body_range())]) if talk_box.get() in talks else []
    shown_at[:] = [n for n, b in enumerate(convo) if "slot" in b]
    bubbles = []
    for n in shown_at:
        left_gone, right_gone, _ = stage_of(n)
        gone = [side_ for side_, flag in (("left", left_gone), ("right", right_gone)) if flag]
        note = f"-- {' and '.join(gone)} portrait{'s' if len(gone) > 1 else ''} cleared --" if gone else ""
        bubbles.append((convo[n]["slot"], label_of(convo[n]["who"]), text_of(convo[n]).replace("\n", " "), convo[n]["who"], note))
    talk.set(bubbles)
    entry.delete("1.0", "end")
    who_var.set("")
    portrait_box.config(image="")
    draw_stage(None)
    if shown_at:
        select = max(0, min(select, len(shown_at) - 1))
        talk.selection_set(select)
        talk.see(select)
        pick_line()
    for hook in after_show:
        hook()

def pick_line(_=None):
    if not talk.curselection():
        return
    b = convo[shown_at[talk.curselection()[0]]]
    side_var.set(b["slot"])
    who_var.set(label_of(b["who"]))
    entry.delete("1.0", "end")
    entry.insert("1.0", text_of(b))
    n = shown_at[talk.curselection()[0]]
    left_gone, right_gone, joins = stage_of(n)
    clear_left.set(left_gone)
    clear_right.set(right_gone)
    joins_var.set(label_of(joins) if joins else "(no change)")
    show_face()
    draw_stage(n)

def commit(select):
    start, end = body_range()
    words[start:end] = assemble(convo)
    index_talks()
    chapter_tab.dirty["dialogue"] = True
    show_talk(select=select)

def talk_action(action):
    if not shown_at:
        messagebox.showinfo("Dialogue", "This conversation has no text boxes to work from.")
        return
    at = talk.curselection()[0] if talk.curselection() else len(shown_at) - 1
    n = shown_at[at]
    who = speakers.get(who_var.get(), convo[n]["who"])
    text = entry.get("1.0", "end").strip()
    try:
        if action == "apply":
            set_message(convo, n, side_var.get(), who, text)
            joins = speakers.get(joins_var.get())
            set_stage(n, clear_left.get(), clear_right.get(), joins)
        elif action == "add":
            convo.insert(n + 1, new_block(side_var.get(), who, ["..."]))
            at += 1
        elif action == "delete":
            if len(shown_at) == 1:
                raise ValueError("A conversation needs at least one line.")
            delete_message(convo, n)
        elif 0 <= at + action < len(shown_at):
            m = shown_at[at + action]
            one, two = [(convo[k]["slot"], convo[k]["who"], text_of(convo[k])) for k in (n, m)]
            set_message(convo, n, *two)
            set_message(convo, m, *one)
            at += action
        else:
            return
    except ValueError as error:
        messagebox.showerror("Dialogue", str(error))
        return
    commit(at)

clip = []

def copy_lines():
    if talk.marked():
        clip[:] = [(convo[n]["slot"], convo[n]["who"], text_of(convo[n])) for n in (shown_at[k] for k in talk.marked())]
        core.root.clipboard_clear()
        core.root.clipboard_append("\n".join(f"{label_of(w)}: {t}" for _, w, t in clip))

def paste_lines():
    if not clip or not talk.marked():
        messagebox.showinfo("Paste", "Copy some lines, then select the line to paste after.")
        return
    last = talk.marked()[-1]
    n = shown_at[last]
    convo[n + 1:n + 1] = [new_block(side_, who, text.split("\n")) for side_, who, text in clip]
    commit(last + len(clip))

def split_lines():
    picked = talk.marked()
    if not picked or len(picked) == len(shown_at):
        messagebox.showinfo("Split", "Drag over some of the lines, leaving at least one behind.")
        return
    source = words[talks[talk_box.get()]].strip()
    found = next((i for i, l in enumerate(chapter_tab.lines) if re.match(rf"\s*DIALOGUE {source}\b", l)), None)
    if found is not None and added_content.room_left() < 8:
        messagebox.showerror("Split", "There is no room for another event step. Delete some steps first.")
        return
    stem = chapter_tab.files[chapter_tab.chapter[0]].stem
    n = next(k for k in range(1, 99) if not any(w_.strip() == f"dialogue{stem}Custom{k}" for w_ in words))
    label = f"dialogue{stem}Custom{n}"
    moved = [new_block(convo[m]["slot"], convo[m]["who"], text_of(convo[m]).split("\n")) for m in (shown_at[k] for k in picked)]
    moved[0]["lines"].insert(0, "\t.byte $09")
    for k in reversed(picked):
        delete_message(convo, shown_at[k])
    commit(picked[0])
    words.extend([label, "\t.byte Left_Slot"] + assemble(moved + [{"lines": ["\t.byte EndText", ""]}]))
    index_talks()
    talk_box.config(values=list(talks))
    talk_box.set(next(k for k, at in talks.items() if words[at] == label))
    save_dialogue()
    show_talk()
    if found is None:
        note = "No event in this chapter played the original, so add a Show conversation step for the new one."
    else:
        at = found
        if picked[0]:  # play after the original, unless the selection was its beginning
            at += 2 if chapter_tab.lines[found + 1].strip() == "YIELD" else 1
        chapter_tab.lines[at:at] = [f"          DIALOGUE {label}", "          YIELD"]
        chapter_tab.dirty["events"] = True
        step_editor.save_events()
        note = "It plays " + ("after" if picked[0] else "before") + " the original."
    messagebox.showinfo("Split", "New conversation created and saved. " + note)

def remove_ghosts():
    if talk_box.get() not in talks:
        return
    a, z = body_range()
    cleaned = tidy(words[a:z])
    if cleaned == words[a:z]:
        messagebox.showinfo("Ghost portraits", "This conversation has none.")
        return
    words[a:z] = assemble(parse(cleaned))
    index_talks()
    chapter_tab.dirty["dialogue"] = True
    show_talk()

ttk.Button(top, text="Remove ghosts", command=remove_ghosts).pack(side="left")

def save_dialogue():
    if not words:
        return
    people_tab.backup(dialogue_file())
    for key in sorted(talks, key=talks.get, reverse=True):  # repair missing scrolls
        a, z = body_range(key)
        words[a:z] = assemble(parse(words[a:z]))
    index_talks()
    main_, added = added_content.split_extra(words)
    dialogue_file().write_text("\n".join(main_), encoding="utf-8")
    if any(l.strip() for l in added) or added_content.extra_file("Talk").exists():
        added_content.write_extra("Talk", added)
    chapter_tab.dirty["dialogue"] = False

talk_box.bind("<<ComboboxSelected>>", show_talk)
who_box.bind("<<ComboboxSelected>>", show_face)
for text, action in [("Apply change", "apply"), ("Add line after", "add"), ("Delete line", "delete"),
                     ("Move up", -1), ("Move down", 1)]:
    ttk.Button(buttons, text=text, command=lambda a=action: talk_action(a)).pack(side="left", padx=(0, 4))
select_row = ttk.Frame(editor)
select_row.grid(row=4, column=1, columnspan=2, sticky="w", pady=(4, 0))
ttk.Label(select_row, text="Drag over lines:").pack(side="left")
for text, command in (("Copy", copy_lines), ("Paste after", paste_lines), ("Split to new conversation", split_lines)):
    ttk.Button(select_row, text=text, command=command).pack(side="left", padx=(4, 0))
