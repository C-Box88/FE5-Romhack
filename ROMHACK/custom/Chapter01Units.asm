
ExtraGroup1Chapter01
          UNIT Leif, Player, [1, 1], [3, 2], Leif, [IronSword, LightBrand, Vulnerary], 1, false, [$00, $00, $00, $00]
          UNIT Osian, Player, [1, 1], [2, 3], Leif, [IronAxe, Vulnerary], 2, false, [$00, $00, $00, $00]
          UNIT Eyvel, Player, [2, 2], [2, 2], Leif, [IronSword, Vulnerary], 3, false, [$00, $00, $00, $00]
          UNIT









PlaceEventChapter01Defeat  ; FE5S-OBJ script
          PLAY_SOUND_FORCED $00E0
          PAUSE_SKIPPABLE 32
          YIELD
          macroASMCGameOver
        END1
