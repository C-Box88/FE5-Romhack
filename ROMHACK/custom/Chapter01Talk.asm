dialogueChapter01Custom1
	.byte Left_Slot
	.word LoadPortrait
	.word eyvel_portrait
	.byte $09
	.text "Would you two stop screwing around with that"
	.byte NewLine
	.text "wagon? Something's wrong."
	.byte WaitForA
	.byte Right_Slot
	.word LoadPortrait
	.word leif_portrait2
	.text "What? What is it?"
	.byte WaitForA

	.byte Left_Slot
	.byte ScrollText
	.text "The birds have gone quiet."
	.byte WaitForA
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word osian_portrait
	.byte ScrollText
	.text "A predator, maybe?"
	.byte WaitForA

	.byte Left_Slot
	.byte ScrollText
	.text "Yeah,... a whole slew of 'em, and on two feet,"
	.byte NewLine
	.text "no less."
	.byte WaitForA
	.byte ScrollText
	.text "Grab your weapons. Quick!"
	.byte WaitForA



	.byte EndText

dialogueChapter01Custom2
	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait2
	.byte Right_Slot
	.word LoadPortrait
	.word bucks_potrait
	.byte $09
	.text "My my, you fellas sure do seem to be turned"
	.byte NewLine
	.text "around."
	.byte WaitForA
	.byte ScrollText
	.text "Oh,... an having a lil' trouble with the 'ole"
	.byte NewLine
	.text "wagon, eh? Shucks, it sure seems like yer havin'"
	.byte NewLine
	.text "a rotten time."
	.byte WaitForA

	.byte ScrollText
	.text "If'n ya like... me 'n my boys could give ya a"
	.byte NewLine
	.text "hand and then show ya the way."
	.byte WaitForA
	.byte Left_Slot
	.text "Not necessary! We are neither lost, nor broken"
	.byte NewLine
	.text "down."
	.byte NewLine
	.text "Please, clear the road."
	.byte WaitForA
	.byte Right_Slot
	.byte ScrollText
	.text """Clear the road"" he says? Strong words for"
	.byte NewLine
	.text "such a small group. And we were bein' so kind."
	.byte WaitForA
	.byte ScrollText
	.text "Maybe ya let us take a peak in the wagon, and"
	.byte NewLine
	.text "there won't be no harm done."
	.byte WaitForA

	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.byte ScrollText
	.text "Are you daft? He said clear the road. Now move"
	.byte NewLine
	.text "yourselves or we will do it for you!"
	.byte WaitForA
	.byte Right_Slot
	.byte ScrollText
	.text "...So that's it then. Well, now we're gonna have"
	.byte NewLine
	.text "to see ya bleed a little, fer mouthin' off!"
	.byte WaitForA
	.byte ScrollText
	.text "And then we'll just help ourselves to the"
	.byte NewLine
	.text "wagon AND your purses!"
	.byte WaitForA










	.byte EndText

dialogueChapter01Custom3
	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait
	.byte $09
	.text "Whew! Glad that's over!"
	.byte WaitForA
	.byte EndText

dialogueChapter01Custom4
	.byte Left_Slot
	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait2
	.byte $09
	.text "Oh way to go, you really won 'em over."
	.byte WaitForA

	.byte EndText

dialogueChapter01Custom5
	.byte Right_Slot
	.word LoadPortrait
	.word eyvel_portrait
	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait2
	.byte $09
	.text "Oh way to go, you really won 'em over."
	.byte WaitForA
	.byte ScrollText
	.text "If anything happens to this cargo, Aldric will"
	.byte NewLine
	.text "hang us by our toes."
	.byte WaitForA


	.byte Right_Slot
	.word LoadPortrait
	.word eyvel_portrait
	.text "As soon as they saw the wagon, there was no"
	.byte NewLine
	.text "stopping this. At least the bluff was worth a"
	.byte NewLine
	.text "shot."
	.byte WaitForA
	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word osian_portrait
	.byte ScrollText
	.text "Garran's already gone ahead to Ravenbrook. Do"
	.byte NewLine
	.text "you think we can take this many on our own?"
	.byte WaitForA
	.byte Right_Slot
	.byte ScrollText
	.text "We can if we use our heads. Stick to the tree"
	.byte NewLine
	.text "line."
	.byte WaitForA
	.byte ScrollText
	.text "These buffoons look like they can barely walk in"
	.byte NewLine
	.text "a straight line, much less get a bead on us."
	.byte WaitForA
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word leif_portrait2
	.byte ScrollText
	.text "Never let it be said that Marissa lacks for"
	.byte NewLine
	.text "confidence — even to our own peril!"
	.byte WaitForA
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox





	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.byte ScrollText
	.text "Get ready, here they come!"
	.byte WaitForA

	.byte EndText
