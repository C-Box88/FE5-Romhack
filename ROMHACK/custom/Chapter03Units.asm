PlaceEventChapter03N1
          macroDialogue dialogueChapter03OsianHouseOsian
          macroASMCActiveUnitSetUnitState UnitStateHidden
          macroGiveActiveUnitItem Vouge
          macroASMCActiveUnitUnsetUnitState UnitStateHidden
          macroASMCSingleTileChangeByCoords [2, 15], $03F0
        END2

PlaceEventChapter03N2
          macroDialogue dialogueChapter03OsianHouseOther
        END2

ExtraGroup1Chapter03
          UNIT Marty, Player, [2, 18], [2, 17], Leif, [IronSword], 1, false
          UNIT


PlaceEventChapter03T2
          SCROLL_CAMERA_COORDS [0, 20], 4
          YIELD

          SET_MUSIC $4A
          YIELD

          LOAD_GROUP ExtraGroup1Chapter03
          WAIT_MOVE
          YIELD

          DIALOGUE dialogueChapter03Custom2
          YIELD


          PAUSE_SKIPPABLE 16
          YIELD

        END2

PlaceEventChapter03T1
          DIALOGUE dialogueChapter03Custom3
          YIELD

          PAUSE_SKIPPABLE 16
          YIELD
        END2
