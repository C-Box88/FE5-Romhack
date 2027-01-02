"""FE5 Studio: a desktop editor for Lil' Manster build files. Needs Python, Pillow and FE5Tools.

The code is in the fe5app folder. To change something, open the file that covers it:
  core.py           Settings, project folders, portraits and shared widgets
  people_tab.py     Characters tab
  battle_art.py     Battle looks, colors and unique sprites
  sprite_edit.py    Battle sprite piece editor
  stat_totals.py    Starting stats bar
  portrait_art.py   New characters and the portrait editor
  naming.py         Replacing characters and in-game names
  grouping.py       Character groups
  endings.py        Ending event names, placement and background scenes
  chapter_tab.py    Chapters tab, items, ranks and step list
  talk_tab.py       Dialogue editor
  map_tab.py        Map drawing, unit placement and map files
  tileset_tab.py    Custom map tiles and terrain
  mapedit_tab.py    Map Edit tab: painting the map
  added_content.py  Added unit groups, conversations and the command palette
  flow_tab.py       Chapter flow and walk-ins
  places.py         Events, gate, houses, shops, doors and chests
  escape.py         Escape tiles and their events
  unit_info.py      Hover card, unit details and movement range
  objective_tab.py  Win and lose objectives
  chapter_setup.py  Blank and restored chapters
  gaiden.py         Requirements for reaching gaiden chapters
  step_editor.py    Editing event steps and units
  quotes.py         Death quotes
  wm_scene.py      World map markers and portraits in events
  debug_tab.py      Sound test, play chapter and renaming
  toolbar.py        Save, build and project loading
  wipe.py           Clean slate
  ordering.py       Chapter order
  startup.py        Theme and program start

They load in the order listed, and each builds its share of the window as it loads.
A name written as module.name lives in that other file.
"""
import importlib

for name in ("core people_tab battle_art sprite_edit stat_totals portrait_art naming grouping endings chapter_tab "
             "talk_tab map_tab tileset_tab mapedit_tab worldmap_tab added_content flow_tab places escape unit_info objective_tab "
             "chapter_setup gaiden step_editor backgrounds quotes wm_scene debug_tab toolbar wipe ordering startup").split():
    importlib.import_module("fe5app." + name)
