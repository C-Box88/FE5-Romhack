"""Starting stats bar."""
from tkinter import ttk
from . import core, people_tab, battle_art

# ---- Starting stats ----
classes = core.rows(core.project / "tables/UNITS/ClassData.csv")
class_stats = {r[0]: dict(zip(classes[0], r)) for r in classes[1:] if r}
totals = ttk.Label(people_tab.cpage, font=("", 11), padding=(8, 4), wraplength=800)

def show_totals(*_):
    base = class_stats.get(people_tab.fields["Class"].get())
    parts = []
    for stat in ("HP", "STR", "MAG", "SKL", "SPD", "DEF", "CON", "MOV", "LUK"):
        try:
            own = int(people_tab.fields["HPOrAutolevel" if stat == "HP" else stat].get())
            from_class = int(base.get(stat, 0))
            parts.append(f"{stat} {own + from_class} ({from_class}+{own})")
        except (ValueError, TypeError, AttributeError):
            pass
    totals.config(text="Starting stats (class + character):  " + "    ".join(parts))

for key in ("Class", "HPOrAutolevel", "STR", "MAG", "SKL", "SPD", "DEF", "CON", "MOV", "LUK"):
    people_tab.fields[key].trace_add("write", show_totals)
people_tab.fields["Class"].trace_add("write", lambda *_: core.root.after_idle(battle_art.show_look))
totals.pack(side="bottom", fill="x", before=people_tab.holder)
