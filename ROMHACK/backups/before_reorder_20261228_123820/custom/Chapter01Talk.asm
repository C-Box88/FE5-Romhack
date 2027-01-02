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
	.byte ScrollText
	.text "Hey you can't just run off without us! Calm"
	.byte NewLine
	.text "down!"
	.byte WaitForA

	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.byte ScrollText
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
	.byte ScrollText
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
	.byte ScrollText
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
	.byte ScrollText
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
	.byte ScrollText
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

dialogueChapter01Custom2
	.byte Left_Slot
	.word LoadPortrait
	.word marty_portrait
	.byte $09
	.text "Alright, you knuckle heads. You've overstayed"
	.byte NewLine
	.text "your welcome."
	.byte NewLine
	.text "Ole' Johnson here is going to show you the boot!"
	.byte WaitForA
	.byte Right_Slot
	.word LoadPortrait
	.word bandit1_portrait
	.text "Drat the luck! It's the Johnson!"
	.byte WaitForA
	.byte Left_Slot
	.byte ScrollText
	.text "That's right, son. C'mere, boy."
	.byte WaitForA


	.byte EndText

dialogueChapter01Custom3
	.byte Right_Slot
	.word LoadPortrait
	.word marty_portrait
	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait
	.byte $09
	.text "Oh, I know you! You're Jameson!"
	.byte NewLine
	.text "Wow, I can't believe someone like you is helping"
	.byte NewLine
	.text "us out!"
	.byte WaitForA
	.byte Right_Slot
	.text "Seein' as how we ain't never met before face-to-"
	.byte NewLine
	.text "face, I will forgive this grave error precisely"
	.byte NewLine
	.text "once, sir."
	.byte WaitForA
	.byte ScrollText
	.text "The name's Johnson, boy, and I'd have you take"
	.byte NewLine
	.text "care to remember that."
	.byte WaitForA
	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word leif_portrait2
	.byte ScrollText
	.text "...Right. My mistake. I'll do my best."
	.byte WaitForA
	.byte Right_Slot
	.byte ScrollText
	.text "See that you do."
	.byte NewLine
	.text "And now, back to showing these boys the road."
	.byte NewLine
	.text "Scat!"
	.byte WaitForA
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.byte Left_Slot
	.byte ScrollText
	.text "...I sure hope he doesn't stick around."
	.byte WaitForA






	.byte EndText
