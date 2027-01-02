.enc "DialogueCharacters"

dialogueDeathQuoteMartyAnyChapter
	.text "Th-That's an awful lotta blood..."
	.byte NewLine
	.text "H-hang on... The Johnson..?"
	.byte NewLine
	.text "...Killed?"
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteLeifAnyChapter
	.text "No..! Not here... not.. yet..."
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteEyvelAnyChapter
	.text "Just... like that...?"
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteOsianAnyChapter
	.text "Argh, Ughn,... Stupid."
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteRalphAnyChapter
	.text "Hrk..."
	.byte NewLine
	.text "Looks like this is it...for me..."
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteDagdarAnyChapter
	.text "...Looks like,...this is it..."
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteSafyAnyChapter
	.text "W-wait... this c-can't... be"
	.byte NewLine
	.text "right...? Oh no..."
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteRonanAnyChapter
	.text "So... I'm really... gonna--"
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteFinnAnyChapter
	.text "So,... it's to be this then..."
	.byte NewLine
	.text "...Farewell..."
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteGomezAnyChapter
	.text "Y-ya gotta be... kiddin' me..!"
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteSeilAnyChapter
	.text "Ack! S-stop, I surrender!"
	.byte WaitForA
	.byte EndText

aDeathQuoteTable .include "../tables/DIALOGUE/DeathQuoteTable.casm"
  .word 0

dialogueDeathQuoteBandoleAnyChapter
	.text "You only seen... the TIP... of"
	.byte NewLine
	.text "the Red Blades!"
	.byte WaitForA
	.byte EndText

dialogueDeathQuoteTanyaAnyChapter
	.text "Ugh...! S-somebody help...me..."
	.byte WaitForA
	.byte EndText
