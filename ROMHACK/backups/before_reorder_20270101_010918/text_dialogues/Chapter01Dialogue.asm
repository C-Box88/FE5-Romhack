;text

dialogueChapter01Opening1
	.byte Right_Slot
	.word LoadPortrait
	.word leif_portrait
	.byte $09
	.text "Ahh, just a few more hours, and we'll finally be"
	.byte NewLine
	.text "in Ravenbrook."
	.byte WaitForA
	.byte ScrollText
	.text "Then we can deliver these goods, and hit the"
	.byte NewLine
	.text "tavern."
	.byte NewLine
	.text "I say we all deserve a few pints, right?"
	.byte WaitForA
	.byte Left_Slot
	.word LoadPortrait
	.word osian_portrait
	.text "It won't be ""a few more hours"" if this axle"
	.byte NewLine
	.text "gives out. These forest roads haven't"
	.byte NewLine
	.text "been kind to it."
	.byte WaitForA


	.byte ScrollText
	.text "Quinn, give me a hand with this, would ya?"
	.byte WaitForA

	.byte Right_Slot
	.byte ScrollText
	.text "Ha, what's the matter?"
	.byte NewLine
	.text "It's not even midday, and you're worn out?"
	.byte WaitForA
	.byte ScrollText
	.text "I mean, c'mon, you're all muscle, Vince!"
	.byte WaitForA
	.byte Left_Slot
	.byte ScrollText
	.text "Being strong doesn't give me extra arms, you"
	.byte NewLine
	.text "ninny, so quit complaining and put your back"
	.byte NewLine
	.text "into it."
	.byte WaitForA

	.byte Right_Slot
	.byte ScrollText
	.text "You see how he treats me, Marissa?"
	.byte NewLine
	.text "Next, he'll be having me do his laundry."
	.byte WaitForA
	.byte Left_Slot
	.byte ScrollText
	.text "Ha, don't tempt me. Then maybe you'd be worth"
	.byte NewLine
	.text "keeping around!"
	.byte WaitForA





	.byte EndText
	
dialogueChapter01Opening2B
	
.byte Right_Slot
.word LoadPortrait
.word finn_portrait

.byte Left_Slot
.word LoadPortrait
.word leif_portrait2
.byte $09 ; font 9(always use font 9)
.text "Finn, look here! That village is being raided!"
.byte WaitForA

.byte Right_Slot
.text "What's this? These pirates answer to a man"
.byte NewLine
.text "named Lifis, as I recall—but they've been quiet"
.byte NewLine
.text "for so long, I thought they might've disbanded."
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "Seems they have a macabre idea of a reunion,"
.byte NewLine
.text "then. Ready yourself, Finn."
.byte NewLine
.text "We cannot stand by and allow this to happen!"
.byte WaitForA

.byte EndText

dialogueChapter01Opening2C

.byte Right_Slot
.word LoadPortrait; load portrait
.word leif_portrait2
.byte $09 ; font 9(always use font 9)
.text "Is that... No! Another pirate raid?!"
.byte NewLine
.text "Is no place safe anymore?"
.byte WaitForA
.byte ScrollText
.text "Wait, those are the colors that Lifis' gang"
.byte NewLine
.text "once wore..."
.byte WaitForA
.byte ScrollText
.text "Well, let's give our old friend a proper greeting!"
.byte NewLine
.text "Everyone, to arms!"
.byte NewLine
.text "We'll not stand by and allow this to happen!"
.byte WaitForA

.byte EndText
	
dialogueChapter01RonanHouse

.byte Right_Slot
.word LoadPortrait
.word ronan_portrait

.byte Left_Slot
.word LoadPortrait
.word oldlady_portrait
.byte $09 ; font 9(always use font 9)	
.text "Ronan, stop! Ronan!"
.byte WaitForA

.byte Right_Slot
.text "Ma, I can't stay outta this any longer."
.byte NewLine
.text "I'll go and fight alongside—"
.byte WaitForA
	
.byte Left_Slot
.byte ScrollText
.word ClearPortrait
.word RetractBox
	
.byte Right_Slot
.byte ScrollText
.text "Oh, you must be with the Freeblades!"
.byte NewLine
.text "I want to join y'all!"
.byte WaitForA
.byte ScrollText	
.text "I'm good enough with a bow"
.byte NewLine
.text "and I can get around pretty fast."
.byte NewLine
.text "I won't hold you back none."
.byte WaitForA

.byte Left_Slot
.word LoadPortrait
.word oldlady_portrait
.text "B-But you've never been in a real fight like this"
.byte NewLine
.text "before...! You that eager to leave yer mother"
.byte NewLine
.text "alone in this world?!"
.byte WaitForA

.byte Right_Slot
.byte ScrollText
.text "That don't matter none!"
.byte NewLine
.text "Every battle is somebody's first, right?"
.byte NewLine
.text "Guess this'll be mine."
.byte WaitForA
.byte ScrollText
.text "I mean, maybe you can stand holing up in here"
.byte NewLine
.text "an' waiting to die, but I sure can't!"
.byte WaitForA

.byte EndText

dialogueChapter01RonanHouseVillageAttacked

.byte Right_Slot
.word LoadPortrait
.word braidedgirl_portrait
.byte $09 ; font 9(always use font 9)
.text "There was a ship here that could've made"
.byte NewLine
.text "its way to the Corsair Isles,"
.byte NewLine
.text "but it's been wrecked like everything else..."
.byte WaitForA

.byte EndText

dialogueChapter01SpeedRingHouse

.byte Right_Slot
.word LoadPortrait
.word youngman2_portrait
.byte $09 ; font 9(always use font 9)
.text "You lot just had to play hero, didn't you?"
.byte NewLine
.text "Now this whole village will be razed"
.byte NewLine
.text "by the pirates in revenge!"
.byte WaitForA
.byte ScrollText
.text "They'll make one big, bloody example"
.byte NewLine
.text "outta us! What are we supposed to do?!"
.byte WaitForA
	
.byte Left_Slot
.word LoadPortrait
.word braidedgirl_portrait
.text "How can you say something so cruel, Brother?"
.byte NewLine
.text "These people are puttin' their lives on the line"
.byte NewLine
.text "fer us, and you've got the nerve to complain?!"
.byte WaitForA

.byte Right_Slot
.byte ScrollText
.text "You're too naive!"
.byte NewLine
.text "The pirates would've killed a few of us, sure,"
.byte NewLine
.text "but they had no reason to hunt down everybody!"
.byte WaitForA
.byte ScrollText
.text "Except these idiots couldn't leave well enough"
.byte NewLine
.text "alone!"
.byte WaitForA

.byte ScrollText
.word ClearPortrait

.byte Left_Slot
.byte ScrollText
.word ClearPortrait
.word RetractBox
	
.byte Right_Slot
.word LoadPortrait
.word braidedgirl_portrait
.text "...I'm sorry 'bout my brother."
.byte NewLine
.text "He wasn't always like this."
.byte WaitForA
.byte ScrollText
.text "By way of apology, take this magic trinket."
.byte NewLine
.text "Not sure what it does, but maybe it'll be of use"
.byte NewLine
.text "to you."
.byte WaitForA
.byte ScrollText
.text "It's about time somebody showed those pirates"
.byte NewLine
.text "what it's like to fight for THEIR lives"
.byte NewLine
.text "for a change!"
.byte WaitForA

.byte EndText

dialogueChapter01SpeedRingHouseVillageAttacked

.byte Right_Slot
.word LoadPortrait
.word beardedman_portrait
.byte $09 ; font 9(always use font 9)
.text "A ship to take you to the Corsair Isles?"
.byte NewLine
.text "Sure, just use mine—it's about five hundred feet"
.byte NewLine
.text "below the harbor."
.byte WaitForA
.byte ScrollText
.text "Sorry, chum, but every sea-worthy vessel"
.byte NewLine
.text "was sunk in all this fighting."
.byte WaitForA

.byte EndText

	
dialogueChapter01VulneraryHouse

.byte Right_Slot
.word LoadPortrait
.word beardedman_portrait
.byte $09 ; font 9(always use font 9)
.text "These pirates grow bolder by the day!"
.byte NewLine
.text "Just recently, I heard that a cleric"
.byte NewLine
.text "fleeing Tahra was taken prisoner by 'em!"
.byte WaitForA
.byte ScrollText
.text "Mayhap you can help the poor dear, eh?"
.byte NewLine
.text "Here, take this for your trouble. If you manage"
.byte NewLine
.text "to find her, do send word that she's all right."
.byte WaitForA

.byte EndText

dialogueChapter01VulneraryHouseVillageAttacked
.byte Right_Slot
.word LoadPortrait
.word oldman2_portrait
.byte $09 ; font 9(always use font 9)
.text "What precious few ships we had 'ave been sunk"
.byte NewLine
.text "in all this fighting. There's no way to get to the"
.byte NewLine
.text "Corsair Isles now, even if you wanted to go..."
.byte WaitForA

.byte EndText

dialogueChapter01WorldMap1

.word LoadPortraitalt_1
.long LoadPortraitalt_2
.word $0078 ;raydrik
.word $0207 ;y then x
	.text "This,... is the MAP."
.word LoadPortraitalt_1
.long LoadPortraitalt_2
.word $0313 ;nanna
.word $0A0B ;y then x
.word LoadPortraitalt_1
.long LoadPortraitalt_2
.word $012A ;mareeta
.word $0A04 ;y then x
.byte WaitForA

.word ClearPortraitalt
.long $82937A
.word $0000
.byte ScrollText
.word ClearPortraitalt
.long $82937A
.word $0003
.byte ScrollText
.word ClearPortraitalt
.long $82937A
.word $0001
.byte ScrollText

.byte EndText
	
dialogueChapter01WorldMap2
	
.word LoadPortraitalt_1
.long LoadPortraitalt_2
.word $0001 ;leify-right
.word $060B ;y then x
.text "But while making his way along the shore,"

.byte EndText
	
dialogueChapter01WorldMap3

.byte NewLine ; this NewLine is after an EndText to exploit a display glitch and avoid using a ScrollText mid-sentence
.text "he passed near a small settlement:"
.byte WaitForA
.byte NewLine
.text "a coastal village by the name of Iz..."
.byte WaitForA

.byte EndText
	
dialogueChapter01Ending1Gaiden

.byte Right_Slot
.word LoadPortrait
.word leif_portrait

.byte Left_Slot
.word LoadPortrait
.word augustus_potrait
.byte $09 ; font 9(always use font 9)
.text "Lord Leif, I presume?"
.byte WaitForA

.byte Right_Slot
.text "...And you are?"
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "August, at your service."
.byte NewLine
.text "I am a priest of Bragi on pilgrimage."
.byte WaitForA

.byte Right_Slot
.byte ScrollText
.text "Is there something you need from me?"
.byte NewLine
.text "With respect, I don't have time to spare on talk."
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "Neither do I."
.byte NewLine
.text "I take it you're headed to the Corsair Isles"
.byte NewLine
.text "to nip this pirate threat in the bud?"
.byte WaitForA

.byte Right_Slot
.byte ScrollText
.text "Indeed. If we leave them be, it's only a matter"
.byte NewLine
.text "of time until the scum attack Iz again."
.byte WaitForA
.byte ScrollText
.text "Besides, I hear they're also keeping a cleric"
.byte NewLine
.text "captive there."
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "I see. In that case, allow me to be"
.byte NewLine
.text "your navigator. I can guide you to the isles."
.byte WaitForA

.byte Right_Slot
.byte ScrollText
.text "What?"
.byte NewLine
.text "Why would a priest know the way"
.byte NewLine
.text "to the Corsair Isles?"
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "This old man has many surprises left"
.byte NewLine
.text "in him yet, I'll tell you that much."
.byte NewLine
.text "Still, the decision is yours."
.byte WaitForA

.byte EndText

dialogueChapter01Ending1Regular

.byte Right_Slot
.word LoadPortrait
.word leif_portrait

.byte Left_Slot
.word LoadPortrait
.word augustus_potrait
.byte $09 ; font 9(always use font 9)
.text "Lord Leif, I presume?"
.byte WaitForA

.byte Right_Slot
.text "...And you are?"
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "August, at your service."
.byte NewLine
.text "I am a priest of Bragi on pilgrimage."
.byte WaitForA

.byte Right_Slot
.byte ScrollText
.text "Is there something you need from me?"
.byte NewLine
.text "With respect, I don't have time to spare on talk."
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "Neither do I. I'm headed to Munster, but with"
.byte NewLine
.text "the pirates running amok, it's far too dangerous"
.byte NewLine
.text "for a man of the cloth to travel alone."
.byte WaitForA
.byte ScrollText
.text "May I accompany you?"
.byte WaitForA

.byte Right_Slot
.byte ScrollText
.text "Certainly, it's no trouble."
.byte NewLine
.text "We'll be passing through Kerberos' Gate shortly."
.byte WaitForA

.byte Left_Slot
.byte ScrollText
.text "I'm in your debt. Along the way, I'm certain"
.byte NewLine
.text "I'll be able to offer your group much wisdom."
.byte NewLine
.text "I'll make myself worth the trouble, I assure you."
.byte WaitForA

.byte EndText