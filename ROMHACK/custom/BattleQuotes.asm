.enc "DialogueCharacters"

dialogueBattleQuoteSeilChapter01
	.text "Is this... really okay? Ach, forgive"
	.byte NewLine
	.text "me!"
	.byte WaitForA
	.byte EndText

aBattleQuoteTable .include "../tables/DIALOGUE/BattleQuoteTable.casm"
  .word 0

dialogueBattleQuoteGomezChapter01
	.text "Wh-why ain't ya fools stopped 'em by"
	.byte NewLine
	.text "now? Argh, fine! C'mere, I'll fix"
	.byte NewLine
	.text "ya!"
	.byte WaitForA
	.byte EndText

dialogueBattleQuoteBandoleChapter02
	.text "I'm like to cut you wide open fer"
	.byte NewLine
	.text "interferin'!"
	.byte WaitForA
	.byte EndText
