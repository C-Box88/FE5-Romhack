"""Save, build and project loading."""
from pathlib import Path
from tkinter import filedialog
from tkinter import messagebox
from tkinter import ttk
import json
import os
import subprocess
import sys
from . import core, people_tab, chapter_tab, talk_tab, step_editor

# ---- Toolbar ----
def run_build():
    talk_tab.sync_speakers()
    for script in ("tablebuilder.bat", "build.bat"):
        subprocess.run(["cmd", "/c", script], cwd=core.project, input="\n", text=True, capture_output=True)
    log = (core.project / "log.txt").read_text(errors="ignore")
    return [l for l in log.splitlines() if "error:" in l]

def build():
    errors = run_build()
    messagebox.showinfo("Build", "\n".join(errors[:8]) if errors else "Build finished with no errors.")

def build_and_open():
    errors = run_build()
    rom = core.project / "fe5trans.sfc"
    if errors or not rom.exists():
        messagebox.showerror("Build", "\n".join(errors[:8]) or "No ROM was produced. See log.txt.")
        return
    try:
        os.startfile(rom)
    except OSError as error:
        messagebox.showerror("Open ROM", f"Built, but it could not be opened: {error}")

def save_all():
    try:
        chapter_tab.rename_chapter()  # a name typed but not yet entered
        people_tab.save_chars()
        if chapter_tab.dirty["events"]:
            step_editor.save_events()
        if chapter_tab.dirty["dialogue"]:
            talk_tab.save_dialogue()
    except Exception as error:
        messagebox.showerror("Not saved", str(error))
    else:
        messagebox.showinfo("Saved", "All changes saved.")

ttk.Button(core.bar, text="Save all", command=save_all).pack(side="left")
ttk.Button(core.bar, text="Build ROM", command=build).pack(side="left", padx=6)
ttk.Button(core.bar, text="Build + Open ROM", command=build_and_open).pack(side="left")

ppage = ttk.Frame(core.tabs, padding=16)
core.tabs.add(ppage, text="Project")
ttk.Label(ppage, text="Current project folder").pack(anchor="w")
ttk.Label(ppage, text=str(core.project), font=("", 12)).pack(anchor="w", pady=(2, 12))

def open_project():
    chosen = filedialog.askdirectory(title="Choose a Lil' Manster build folder", initialdir=core.project.parent)
    if not chosen:
        return
    needed = ["buildfile.asm", "tables/UNITS/CharacterData.csv", "tables/UNITS/PortraitTable.csv",
              "text_menus/UnitNames.asm", "events/Chapter01.event"]
    missing = [n for n in needed if not (Path(chosen) / n).exists()]
    if missing:
        messagebox.showerror("Not a project", "That folder is missing:\n" + "\n".join(missing))
        return
    if not messagebox.askyesno("Load project", "Unsaved changes will be lost. Load this project?"):
        return
    core.cfg["project"] = chosen
    core.CONFIG.write_text(json.dumps(core.cfg))
    subprocess.Popen([sys.executable, str(Path(sys.argv[0]).resolve())])  # restart with a clean slate
    core.root.destroy()

ttk.Button(ppage, text="Load project...", command=open_project).pack(anchor="w")
