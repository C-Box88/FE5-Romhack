ExtraGroup1Chapter02
          UNIT Finn, Player, [8, 15], [12, 3], Leif, [SteelSword, IronLance], 1, false, [$00, $00, $00, $00]
          UNIT

ExtraGroup2Chapter02
          UNIT Tanya, Player, [12, 3], [13, 3], Leif, [IronBow], 1, false, [$00, $00, $00, $00]
          UNIT


PlaceEventChapter02N2
          macroDestroyHouseByTileChangeID 1
        END1


PlaceEventChapter02N4
          macroDestroyHouseByTileChangeID 2
        END1



PlaceEventChapter02N7
          macroDestroyHouseByTileChangeID 0
        END1



ExtraGroup3Chapter02
          UNIT LifisCrewPirate, Enemy, [25, 6], [24, 7], LifisCrewPirate, [IronAxe], 3, true, [$02, $09, $00, $80]
          UNIT LifisCrewPirate, Enemy, [25, 14], [24, 16], LifisCrewPirate, [IronAxe], 3, true, [$02, $09, $00, $80]
          UNIT LifisCrewPirate, Enemy, [0, 7], [2, 6], LifisCrewPirate, [IronAxe], 3, true, [$02, $09, $00, $80]
          UNIT

PlaceEventChapter02T2
          PAUSE_SKIPPABLE 16
          YIELD
          SCROLL_CAMERA_COORDS [17, 11], 4
          YIELD
          LOAD_GROUP ExtraGroup3Chapter02
          WAIT_MOVE
          YIELD
          SCROLL_CAMERA_COORDS [0, 0], 4
          YIELD
        END2

PlaceEventChapter02T1
          SCROLL_CAMERA_COORDS [17, 7], 4
          YIELD
          LOAD_GROUP eventChapter02Data._EnemyGroup1
          WAIT_MOVE
          YIELD
          SCROLL_CAMERA_COORDS [0, 0], 4
          YIELD
          PAUSE_SKIPPABLE 16
          YIELD

        END2






PlaceEventChapter02N6
          macroDialogue dialogueChapter02Custom4
          macroASMCActiveUnitSetUnitState UnitStateHidden
          macroGiveActiveUnitItem HezulsScroll
          macroASMCActiveUnitUnsetUnitState UnitStateHidden
          macroASMCSingleTileChangeByCoords [17, 20], $03F0
        END2

PlaceEventChapter02N1
          macroDialogue dialogueChapter02Custom3
          macroASMCActiveUnitSetUnitState UnitStateHidden
          macroGiveActiveUnitItem NoneItem
          macroASMCActiveUnitUnsetUnitState UnitStateHidden
          macroASMCSingleTileChangeByCoords [11, 15], $03F0
        END2

PlaceEventChapter02N3
          macroDialogue dialogueChapter02Custom2
          STORE_WORD wEventEngineParameter1, 2000
          CALL_ASM_LOOP rlASMCAddGoldShortSilent
          macroASMCSingleTileChangeByCoords [17, 12], $03F0
        END2

PlaceEventChapter02N5
          macroDialogue dialogueChapter02Custom5
        END2
