PlaceEventChapter02N1
          macroDialogue dialogueChapter02OsianHouseOsian
          macroASMCActiveUnitSetUnitState UnitStateHidden
          macroGiveActiveUnitItem Vouge
          macroASMCActiveUnitUnsetUnitState UnitStateHidden
          macroASMCSingleTileChangeByCoords [2, 15], $03F0
        END2

PlaceEventChapter02N2
          macroDialogue dialogueChapter02OsianHouseOther
        END2

ExtraGroup1Chapter02
          UNIT Marty, Player, [2, 18], [2, 17], Leif, [IronSword], 1, false
          UNIT


PlaceEventChapter02T2
          SCROLL_CAMERA_COORDS [0, 20], 4
          YIELD

          SET_MUSIC $4A
          YIELD

          LOAD_GROUP ExtraGroup1Chapter02
          WAIT_MOVE
          YIELD

          DIALOGUE dialogueChapter02Custom2
          YIELD


          PAUSE_SKIPPABLE 16
          YIELD

        END2

PlaceEventChapter02T1
          DIALOGUE dialogueChapter02Custom3
          YIELD

          PAUSE_SKIPPABLE 16
          YIELD
        END2
