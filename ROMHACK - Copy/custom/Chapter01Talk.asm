dialogueChapter01Custom1
	.byte $09


	.byte Right_Slot
	.word LoadPortrait
	.word finn_portrait
	.text "Curses! Bandits have broken into the safe"
	.byte NewLine
	.text "house."
	.byte WaitForA

	.byte ScrollText
	.text "...I hope the villagers are okay."
	.byte WaitForA

	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait
	.text "We have to stop them, Finn!"
	.byte WaitForA

	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word halvan_portrait
	.text "Hey you can't just run off without us! Calm"
	.byte NewLine
	.text "down!"
	.byte WaitForA

	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.text "She's right, Leif. You're far too important to"
	.byte NewLine
	.text "be lost to simple bandits. Let us lead the"
	.byte NewLine
	.text "charge, and you stand back."
	.byte WaitForA

	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word osian_portrait
	.text "You can't be serious. Leif has every"
	.byte NewLine
	.text "right to defend the place right along with us."
	.byte NewLine
	.text "Isn't that right, Finn?"
	.byte WaitForA

	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word finn_portrait
	.text "I can't say I disagree. Leif must learn to"
	.byte NewLine
	.text "become a solid son eventually..."
	.byte WaitForA

	.byte ScrollText
	.text "Eyvel, pray permit Leif to join in the defense."
	.byte WaitForA

	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.text "Ah,... what's the use arguing?"
	.byte WaitForA

	.byte ScrollText
	.text "Alright Leif, listen up. Stay close. If anything"
	.byte NewLine
	.text "gets hairy, fall back and let us take over."
	.byte WaitForA

	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word leif_portrait
	.text "Yes, thank you!"
	.byte WaitForA

	.byte Left_Slot
	.byte ScrollText
	.text "Everyone, let's head up the road."
	.byte NewLine
	.text "Secure the safe house and protect any villagers"
	.byte NewLine
	.text "in trouble."
	.byte WaitForA


	.byte EndText
