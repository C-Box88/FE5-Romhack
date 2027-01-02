
; Command definitions 

NewLine = $02
ScrollText = $04
EndText = $05
Left_Slot = $06
Right_Slot = $07
WaitForA = $08

EndTextNoPortraitFade = $0001
LoadPortrait = $3A00
ClearPortrait = $3B00
LoadPortraitalt_1 = $3000
LoadPortraitalt_2 = $8CBF9C
ClearPortraitalt = $2F00
RetractBox = $3900
PlayMusic = $1300
MoveXY = $1000
PauseDialogue = $1D00


dialogueChapter03Opening1
	.byte Left_Slot
	.word LoadPortrait
	.word finn_portrait
	.byte $09
	.text "Hold a moment. There seems to be trouble"
	.byte NewLine
	.text "ahead."
	.byte WaitForA
	.byte Right_Slot
	.word LoadPortrait
	.word leif_portrait2
	.text "Hm? What is it?"
	.byte WaitForA
	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox

	.byte Left_Slot

	.byte Right_Slot
	.byte Left_Slot
	.byte Left_Slot
	.byte Right_Slot



	.byte Right_Slot

	.byte Left_Slot
	.byte Right_Slot

	.byte Right_Slot
	.byte Right_Slot
	.byte Right_Slot
	.byte Left_Slot
	.byte Left_Slot
	.byte Right_Slot
	.byte Right_Slot
	.byte Left_Slot
	.byte Right_Slot
	.byte Left_Slot
	.byte Right_Slot
	.byte Right_Slot
	.byte Left_Slot
	.byte Right_Slot
	.byte Right_Slot
	.byte Left_Slot











	.byte EndText
	
dialogueChapter03Opening2
	.byte Right_Slot


	
	.byte Left_Slot
	.word LoadPortrait
	.word colho_portrait
	.byte $09
	.text "Heh heh, like taking candy from a baby."
	.byte WaitForA

	.byte Right_Slot
	.word LoadPortrait
	.word weissman_portrait
	.text "Alright boys, grab everything you can and head"
	.byte NewLine
	.text "for the hills. I'll be right behind you!"
	.byte WaitForA

	.byte Left_Slot
	.byte ScrollText
	.text "You got it, boss! We ain't stickin' around long!"
	.byte WaitForA

	
	.byte Right_Slot
	
	.byte Left_Slot
	
	.byte Right_Slot
	.word ClearPortrait
	
	.byte Left_Slot
	
	.byte Right_Slot
	
	.byte Left_Slot

	.byte Right_Slot
	
	.byte Left_Slot
	.byte Right_Slot
	.byte Right_Slot
	.byte Left_Slot



	
	
	.byte Right_Slot
	.byte Left_Slot


	.byte Right_Slot
	
	.byte EndText
	
dialogueChapter03Opening3

	.byte $09	

	.byte Right_Slot
	.word LoadPortrait
	.word finn_portrait
	.text "Curses! Bandits have broken into the safe"
	.byte NewLine
	.text "house."
	.byte WaitForA
	.byte Left_Slot

	.byte Right_Slot
	.byte ScrollText
	.text "...I hope the villagers are okay."
	.byte WaitForA

	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait2
	.text "We have to stop them, August!"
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
	.text "She's right, Quinn. You're far too"
	.byte NewLine
	.text "inexperienced. Let us lead the charge, and you"
	.byte NewLine
	.text "stay back."
	.byte WaitForA

	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word osian_portrait
	.byte ScrollText
	.text "You can't be serious. Quinn has every"
	.byte NewLine
	.text "right to defend the place right along with us."
	.byte NewLine
	.text "Isn't that right, August?"
	.byte WaitForA

	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word finn_portrait
	.byte ScrollText
	.text "I can't say I disagree. Quinn has come to prove"
	.byte NewLine
	.text "himself in recent months..."
	.byte WaitForA

	.byte ScrollText
	.text "And besides, we will need the help."
	.byte NewLine
	.text "What do you say, Marissa?"
	.byte WaitForA

	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.byte ScrollText
	.text "Ah,... what's the use arguing?"
	.byte WaitForA
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word leif_portrait2

	.byte Left_Slot
	.byte ScrollText
	.text "Alright Quinn, listen up. Stay close. If you get"
	.byte NewLine
	.text "in over your head, fall back and let us take"
	.byte NewLine
	.text "over."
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

dialogueChapter03Opening4

	.byte Left_Slot
    .word LoadPortrait
    .word eyvel_portrait
	
    .byte Right_Slot
    .word LoadPortrait
    .word halvan_portrait
	.byte $09 ; font 9(always use font 9)	
	.text "Commander, Fiana is packed to the brim"
	.byte NewLine
	.text "with Imperial troops!"
	.byte NewLine
	.text "They...must have struck while we were away."
	.byte WaitForA
	
	
	
	
	
	

	
	

	
	
	
	.word leif_portrait2
	
	
	
	
	
	

	
	
	
	
	
	
	

	
	
	
	
	.byte EndText
	
dialogueChapter03DagdarArrive

	.byte Right_Slot
	.word LoadPortrait
	.word dagdar_portrait

	.byte Left_Slot
	.word LoadPortrait
	.word tanya_portrait
	.text "Papa, the fighting's started already!"
	.byte WaitForA
	
	.byte Right_Slot
	.text "Ain't no good way to go about"
	.byte NewLine
	.text "this damned battle..."
	.byte WaitForA
	.byte ScrollText
	.text "Don't matter how good Eyvel is, there's only"
	.byte NewLine
	.text "one of her an' over a dozen of them."
	.byte NewLine
	.text "We need to hurry."
	.byte WaitForA
	
	.byte EndText

dialogueChapter03MartyArrive

	.byte Right_Slot
    .word LoadPortrait
    .word marty_portrait
	.byte $09 ; font 9(always use font 9)
	.text "Oh, fer cryin' out loud!"
	.byte NewLine
	.text "Not again..."
	.byte WaitForA
	.byte Left_Slot
	.word LoadPortrait
	.word tina_portrait
	.text "Ah, cheer up, Martin. You know you want to help"
	.byte NewLine
	.text "out too."
	.byte WaitForA
	.byte Right_Slot
	.word ClearPortrait
	.word LoadPortrait
	.word marty_portrait
	.byte ScrollText
	.text "..."
	.byte NewLine
	.text "Don't make so many assumptions..."
	.byte WaitForA
	.byte Left_Slot
	.byte ScrollText
	.text "Hee hee, c'mon, let's catch up!"
	.byte WaitForA



	
	.byte EndText
	
dialogueChapter03OsianHouseOsian

	.byte Right_Slot
    .word LoadPortrait
    .word osian_portrait
	
	.byte Left_Slot
    .word LoadPortrait
    .word oldman_portrait
	.byte $09 ; font 9(always use font 9)
	.text "How's that Uber Eats job working out for you,"
	.byte NewLine
	.text "boy?"
	.byte NewLine
	.text "I better not hear you're slackin' off."
	.byte WaitForA
	
	.byte Right_Slot
	.text "We're risking life and limb to protect the"
	.byte NewLine
	.text "village, and you're giving me slack about some"
	.byte NewLine
	.text "greasy cheeseburger delivery?"
	.byte WaitForA
	.byte ScrollText
	.text "It's really not that deep, bro."
	.byte NewLine
	.text "Absolutely massive L take."
	.byte WaitForA

	
	.byte Left_Slot
	.byte ScrollText
	.text "Not even the Empire knockin' down our front"
	.byte NewLine
	.text "door can stop that fool mouth of yours, I see."
	.byte WaitForA
	.byte ScrollText
	.text "Well, no point in draggin' this out."
	.byte NewLine
	.text "Here. This is what you came for, right?"
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "For once, you read my mind."
	.byte NewLine
	.text "When a fight breaks out, I just feel off"
	.byte NewLine
	.text "without this axe at my side."
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "Which don't explain why you forget it at home"
	.byte NewLine
	.text "half the damn time!"
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "Hey, I came here for the axe,"
	.byte NewLine
	.text "not to get chewed out!"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "If that's all you wanted, then get going!"
	.byte NewLine
	.text "Go on, now!"
	.byte NewLine
	.text "Don't keep the Commander waitin' on you!"
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "You don't need to tell me twice!"
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03OsianHouseOther

	.byte Right_Slot
    .word LoadPortrait
    .word oldman_portrait
	.byte $09 ; font 9(always use font 9)	
	.text "Where has that fool boy of mine gone off to"
	.byte NewLine
	.text "in this fracas? I swear, my Osian's gonna get"
	.byte NewLine
	.text "himself killed one of these days..."
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03LifeRingHouse

	.byte Right_Slot
    .word LoadPortrait
    .word oldlady_portrait
	.byte $09 ; font 9(always use font 9)
	.text "Those Imperial dogs took Dame Mareeta"
	.byte NewLine
	.text "and Lady Nanna—just snatched 'em right up"
	.byte NewLine
	.text "like they was cattle!"
	.byte WaitForA
	.byte ScrollText
	.text "You're not gonna let 'em get away with that,"
	.byte NewLine
	.text "are you?"
	.byte WaitForA
	.byte ScrollText
	.text "If you're fixin' to fight the Empire,"
	.byte NewLine
	.text "take this with you. This here ring's enchanted"
	.byte NewLine
	.text "with some spell or another."
	.byte WaitForA
	.byte ScrollText
	.text "But don't just wear it on your finger like some"
	.byte NewLine
	.text "common bauble! You gotta actually [Use] it"
	.byte NewLine
	.text "for it to do any good!"
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03VulneraryHouse

	.byte Right_Slot
    .word LoadPortrait
    .word oldlady3_portrait
	.byte $09 ; font 9(always use font 9)
	
	.text "Y'all made it back! What a relief..."
	.byte WaitForA
	.byte ScrollText
	.text "But look, there's no Fiana Freeblades without"
	.byte NewLine
	.text "Fiana, right? So don't just stop with them"
	.byte NewLine
	.text "pirates—drive the Empire from our village, too!"
	.byte WaitForA
	.byte ScrollText
	.text "...Not to imply that I ain't grateful, a' course."
	.byte NewLine
	.text "Take this with you. Use it if you get scraped up."
	.byte WaitForA
	.byte ScrollText
	.text "We don't have much in the way of medicine,"
	.byte NewLine
	.text "but it's the least we can do after everythin'"
	.byte NewLine
	.text "the Commander's done fer us."
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03IronSwordHouse

	.byte Right_Slot
    .word LoadPortrait
    .word moustache_portrait
	.byte $09 ; font 9(always use font 9)	
	.text "Weapons can be mighty expensive, can't they?" 
	.byte NewLine
	.text "Most folk here gotta make do by nicking"
	.byte NewLine
	.text "supplies from Imperial troops."
	.byte WaitForA
	.byte ScrollText
	.text "It's awful risky, but if you can capture an enemy"
	.byte NewLine
	.text "alive, you get to help yourself to their stuff."
	.byte WaitForA
	.byte ScrollText
	.text "Matter of fact, I got the drop on an Imperial"
	.byte NewLine
	.text "soldier myself. Heard 'im snoring from three"
	.byte NewLine
	.text "houses away, so I took me a souvenir!"
	.byte WaitForA
	.byte ScrollText
	.text "...Not that it'll do me much good, though."
	.byte NewLine
	.text "Probably better off in your hands, I reckon."
	.byte WaitForA
	.byte ScrollText
	.text "And hey, if you don't need it,"
	.byte NewLine
	.text "you can just hawk it for somethin' you do need."
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03HalvanHouseHalvan
	
	.byte Right_Slot
    .word LoadPortrait 
    .word halvan_portrait

	.byte Left_Slot
    .word LoadPortrait
    .word younglady_portrait
	.byte $09 ; font 9(always use font 9)	
	.text "Big brother!"
	.byte NewLine
	.text "I've got something real special for you!"
	.byte NewLine
	.text "You can use this to keep yourself safe, right?"
	.byte WaitForA
	
	.byte Right_Slot
	.text "An...axe? Where in the world did you get"
	.byte NewLine
	.text "such a fine weapon?"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "Darnedest thing... I was walkin' past the lake"
	.byte NewLine
	.text "up on the mountain, when this strange ol' crone"
	.byte NewLine
	.text "just floated outta the water!"
	.byte WaitForA
	.byte ScrollText
	.text "She gave it to me, then vanished, quick"
	.byte NewLine
	.text "as you can blink! I been keepin' it for you,"
	.byte NewLine
	.text "and takin' real good care of it."
	.byte WaitForA
	.byte ScrollText
	.text "Now go put it to use, an' make me proud!"
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03HalvanHouseOther

	.byte Right_Slot
    .word LoadPortrait
    .word younglady_portrait
	.byte $09 ; font 9(always use font 9)	
	.text "Hey, hey, have you seen my big brother,"
	.byte NewLine
	.text "Halvan? He's got me awful scared..."
	.byte NewLine
	.text "I hope he's all right..."
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03Ending

	.byte Right_Slot
    .word LoadPortrait
    .word leif_portrait2
	.byte $09 ; font 9(always use font 9)
	.text "Nanna! Mareeta! Where are you?!"
	.byte NewLine
	.text "Please, answer me!"
	.byte WaitForA
	
	.byte Left_Slot
    .word LoadPortrait
    .word eyvel_portrait
	.text "Little Nan, Mareeta..."
	.byte NewLine
	.text "Raydrik must've taken 'em."
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "What?! That means...they were taken"
	.byte NewLine
	.text "to Munster, right?"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "Yeah—as bargaining chips, in case Weismann"
	.byte NewLine
	.text "couldn't finish the job. It's the sort of thing"
	.byte NewLine
	.text "Raydrik would pull, all right."
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "Gods' breath..."
	.byte NewLine
	.text "Commander, we have to give chase!"
	.byte NewLine
	.text "The two of them are counting on us!"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "Now look here, Little Leif—" ;interrupt
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "Commander, you yourself said"
	.byte NewLine
	.text "I'm not a child anymore."
	.byte WaitForA
	.byte ScrollText
	.text "Nanna and Mareeta were taken captive"
	.byte NewLine
	.text "because of me—and I refuse to let anyone"
	.byte NewLine
	.text "suffer in my place."
	.byte WaitForA
	.byte ScrollText
	.text "I will never again let someone sacrifice"
	.byte NewLine
	.text "their life in exchange for mine."
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "...I understand. We leave at dawn, then."
	.byte NewLine
	.text "I won't lie, Little Lord: this is gonna get rough."
	.byte NewLine
	.text "Get some rest while you can."
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03EndingNoEyvel

	.byte Right_Slot
    .word LoadPortrait
    .word leif_portrait2
	.byte $09 ; font 9(always use font 9)	
	.text "Nanna! Mareeta! Where are you?!"
	.byte NewLine
	.text "Please, answer me!"
	.byte WaitForA
		
	.byte Left_Slot
    .word LoadPortrait
    .word youngman_portrait
	.text "L-Lord Leif!"
	.byte NewLine
	.text "Gods' breath, are you a sight fer sore eyes!"
	.byte NewLine
	.text "I...wish I had better news fer you."
	.byte WaitForA
	.byte ScrollText
	.text "They came fer Lady Nanna, they did,"
	.byte NewLine
	.text "and we couldn't do nuthin' to stop 'em!"
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "Nanna? What happened to Nanna?"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "The Empire took 'er, sure as you're standin'"
	.byte NewLine
	.text "here. Mareeta tried to break her loose,"
	.byte NewLine
	.text "but only got captured 'erself."
	.byte WaitForA
	.byte ScrollText
	.text "They both wore chains, last I saw."
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "Where were they taken?"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "Don't rightfully know, Lord Leif. One of them"
	.byte NewLine
	.text "soldiers said somethin' about headin' back"
	.byte NewLine
	.text "to Munster, but nuthin' more specific'n that."
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "Munster... Then that's where I'm headed, too."
	.byte NewLine
	.text "I'll bring everyone home: Nanna, Mareeta,"
	.byte NewLine
	.text "and the Commander!"
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03WorldMap1

	.text "Thracia, the ideal utopia."
	.byte WaitForA
	
	.word LoadPortraitalt_1
	.long LoadPortraitalt_2
	.word $0001 ;leify-right
	.word $0406 ;y then x
	.byte ScrollText
	.text "Once a country so peaceful and prosperous."
	.word LoadPortraitalt_1
	.long LoadPortraitalt_2
	.word $0102 ;finn
	.word $0C10 ;y then x
	.byte WaitForA
	.byte ScrollText
	
	.byte EndText
	
dialogueChapter03WorldMap2

	.text "A country where children were as free as the"
	.byte NewLine
	.text "wind."
	.word LoadPortraitalt_1
	.long LoadPortraitalt_2
	.word $0213 ;nanna
	.word $0C03 ;y then x
	.byte WaitForA
	.byte ScrollText
	.text "A country where harmony blew through the hearts"
	.byte NewLine
	.text "of all men."
	.byte WaitForA
	
	.byte NewLine
	.text "Thracia, a kingdom ruled by the wisdom and"
	.byte NewLine
	.text "charity of it's six powerful Deadlords."
	.byte WaitForA
	
	.word ClearPortraitalt
	.long $82937A
	.word $0000
	.byte ScrollText
	.word ClearPortraitalt
	.long $82937A
	.word $0001
	.byte ScrollText
	.word ClearPortraitalt
	.long $82937A
	.word $0002
	
	.text "An empire watched over and blessed by the"
	.byte NewLine
	.text "enchanting aura of it's two beautiful CEOs."
	.byte WaitForA
	.byte ScrollText
	
	.byte EndText
	
dialogueChapter03WorldMap3

	.text "of Ulster"
	.byte WaitForA
	.byte ScrollText
	
	.byte EndText
	
dialogueChapter03WorldMap4

	.text "and Tahra, posing as common vagrants."
	.byte WaitForA
	.byte ScrollText
	
	.byte EndText
	
dialogueChapter03WorldMap5

	.text "Eventually, they drifted into Fiana,"
	.byte NewLine
	.text "a small village on Thracia's eastern coast."
	.byte WaitForA
	.byte ScrollText
	
	.text "Fiana was an independent community"
	.byte NewLine
	.text "with its own militia, "
	.byte WaitForA
	.text "the Fiana Freeblades,"
	.byte NewLine
	.text "led by the swordswoman Eyvel."
	.word LoadPortraitalt_1
	.long LoadPortraitalt_2
	.word $0005 ;eyvel
	.word $080B ;y then x
	.byte WaitForA
	.byte ScrollText
	
	.text "Eyvel welcomed Leif's group"
	.byte NewLine
	.word LoadPortraitalt_1
	.long LoadPortraitalt_2
	.word $0101 ;leify-left
	.word $0817 ;y then x
	.text "as if they were her own kin."
	.byte WaitForA
	.byte ScrollText
	
	.text "Under her watchful eye, the deposed prince"
	.byte NewLine
	.text "spent his childhood in Fiana, "
	.byte WaitForA
	.text "growing into"
	.byte NewLine
	.text "maturity alongside youths of common birth."
	.byte WaitForA
	
	.word ClearPortraitalt
	.long $82937A
	.word $0000
	.byte ScrollText
	.word ClearPortraitalt
	.long $82937A
	.word $0001
	.byte ScrollText
	
	.byte EndText
	
dialogueChapter03WorldMap6

	.text "Now, in year 776 of the Grannvale calendar..."
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03EyvelDagdarTalk
	
	.byte Right_Slot
    .word LoadPortrait
    .word dagdar_portrait

	.byte Left_Slot
	.word LoadPortrait
    .word eyvel_portrait
	.byte $09 ; font 9(always use font 9)	
	.text "Dagdar?! You...came down to fight with us?"
	.byte WaitForA
	
	.byte Right_Slot
	.text "Eyvel! Does me heart good to see you"
	.byte NewLine
	.text "in one piece!"
	.byte WaitForA
	.byte ScrollText
	.text "Listen, ya have any idea why the Empire"
	.byte NewLine
	.text "would come all the way out here?"
	.byte WaitForA
	.byte ScrollText
	.text "It have anything to do with...the boy?"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "Yeah. The Little Lord, Leif, he's..."
	.byte NewLine
	.text "He's not just some nobleman."
	.byte NewLine
	.text "He's the heir to House Leonster."
	.byte WaitForA
	.byte ScrollText
	.text "I've been helping him hide from the Empire."
	.byte NewLine
	.text "I'm sorry... I shouldn't have kept it from you."
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "Mm, I figured as much. Well, no use worryin'"
	.byte NewLine
	.text "about it now. Long as I get to cut down some of"
	.byte NewLine
	.text "those Imperial dastards meself, we're even."
	.byte WaitForA
	
	.byte EndText
	
dialogueChapter03OsianTanyaTalk

	.byte Right_Slot
    .word LoadPortrait
    .word tanya_portrait
	
	.byte Left_Slot
    .word LoadPortrait
    .word osian_portrait
	.text "Tanya? What do you think you're doing here?"
	.byte WaitForA
	
	.byte Right_Slot
	.text "What does it look like, Osian?"
	.byte NewLine
	.text "I'm here to help you guys, any way I can!"
	.byte WaitForA
	
	.byte Left_Slot
	.byte ScrollText
	.text "“Help any way you can,” huh?"
	.byte NewLine
	.text "In that case, turn tail and march back home."
	.byte WaitForA
	.byte ScrollText
	.text "That's the only way a kid like you could help—"
	.byte NewLine
	.text "you'd just get in the way."
	.byte WaitForA
	
	.byte Right_Slot
	.byte ScrollText
	.text "You've got some nerve, Osian!"
	.byte NewLine
	.text "You're just a kid yourself, you know!"
	.byte WaitForA
	.byte ScrollText
	.text "You want me gone, I'm gone—not all of us are"
	.byte NewLine
	.text "as eager to throw ourselves into danger as you!"
	.byte WaitForA
	
	.byte EndText