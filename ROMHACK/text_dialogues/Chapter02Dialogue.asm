dialogueChapter02WorldMap1

.text "Ridding Iz of the pirates besetting it,"
.word LoadPortraitalt_1
.long LoadPortraitalt_2 
.word $0101 ;leify-left
.word $0A17 ;y then x
.byte NewLine
.text "Leif hurriedly resumed his course to Munster."
.byte WaitForA
.byte ScrollText
.byte EndText

dialogueChapter02WorldMap2

.text "It was not long until he arrived"
.byte NewLine
.text "at Kerberos' Gate, "
.byte WaitForA
.text "a small fortress that guarded"
.byte NewLine
.text "the entrance to the province of Munster..."
.byte WaitForA
.byte EndText

dialogueChapter02Opening1
	.byte Left_Slot
	.word LoadPortrait
	.word leif_portrait
	.byte $09
	.text "Ah, finally! Ravenbrook."
	.byte NewLine
	.text "It's a little rustic, but in a charming way."
	.byte WaitForA
	.byte ScrollText
	.text "Still, talk about being in the middle of"
	.byte NewLine
	.text "nowhere. And the bugs! I can hardly keep from"
	.byte NewLine
	.text "inhaling them. Blegh!"
	.byte WaitForA
	.byte Right_Slot
	.word LoadPortrait
	.word eyvel_portrait
	.text "*Spit* I'm up to about a dozen so far."
	.byte WaitForA
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word osian_portrait
	.byte ScrollText
	.text "A place like this is like medicine for the mind."
	.byte NewLine
	.text "The trees, fresh air, quiet streams..."
	.byte WaitForA
	.byte ScrollText
	.text "I should've taken more jobs here."
	.byte WaitForA
	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.byte ScrollText
	.text "There's someone riding out to us."
	.byte WaitForA
	.byte ScrollText
	.text "Is that... Garran? Who's he got with him?"
	.byte WaitForA







	.byte EndText

dialogueChapter02Opening2
	.byte Right_Slot
	.word LoadPortrait
	.word leif_portrait2


	.byte Left_Slot
	.word LoadPortrait
	.word finn_portrait
	.text "You're late arriving. What happened?"
.byte WaitForA
	.byte Right_Slot
	.text "We were waylaid by highwaymen. Is something"
	.byte NewLine
	.text "wrong? Who's that you've got with you?"
	.byte WaitForA
	.byte Left_Slot
	.byte ScrollText
	.text "Hm, then the pieces are coming together."
	.byte WaitForA
	.byte ScrollText
	.text "Ravenbrook is under attack by bandits — likely"
	.byte NewLine
	.text "the same group that came for you."
	.byte WaitForA
	.byte Right_Slot
	.byte ScrollText
	.text "Argh, those curs!"
	.byte WaitForA

	.byte Left_Slot
	.byte ScrollText
	.text "It is a small town, with an older population."
	.byte NewLine
	.text "The local militia could not repel them."
	.byte WaitForA

	.byte ScrollText
	.text "The bandit leader seems to have cornered the"
	.byte NewLine
	.text "reeve and his family in their manor. I have"
	.byte NewLine
	.text "no doubt they'll begin ransacking homes next."
	.byte WaitForA
	.byte ScrollText
	.text "I've brought a local from the militia with me."
	.byte NewLine
	.text "She can assist us in taking back control."
	.byte WaitForA
	.byte ScrollText
	.text "..."
	.byte WaitForA
	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word tanya_portrait
	.byte ScrollText
	.text "Oh,... hello. I'm Imani. Thanks for, uh, helping"
	.byte NewLine
	.text "us out."
	.byte WaitForA
	.byte ScrollText
	.text "I have a bow. My daddy taught me how to shoot."
	.byte NewLine
	.text "I'm real good."
	.byte WaitForA
	.byte Right_Slot
	.byte ScrollText
	.text "That's... that's great, Imani."
	.byte NewLine
	.text "Could you point us in the direction of the"
	.byte NewLine
	.text "manor?"
	.byte WaitForA
	.byte ScrollText
	.text "We need to move quickly to prevent more harm"
	.byte NewLine
	.text "from coming to your town."
	.byte WaitForA
	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word eyvel_portrait
	.byte ScrollText
	.text "No doubt they've seen us out here, by now. I'm"
	.byte NewLine
	.text "sure they're preparing for our counterattack."
	.byte WaitForA
	.byte ScrollText
	.text "Be on the lookout for goons coming in to ransack"
	.byte NewLine
	.text "the homes. That'll probably be their next move"
	.byte NewLine
	.text "while we're busy dealing with the leader."
	.byte WaitForA
	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word osian_portrait
	.byte ScrollText
	.text "And if we can get to those homes and warn them,"
	.byte NewLine
	.text "they should be able to safely lock themselves"
	.byte NewLine
	.text "inside."
	.byte WaitForA

	.byte Left_Slot
	.word ClearPortrait
	.word RetractBox
	.byte Right_Slot
	.word ClearPortrait
	.word RetractBox
	.word LoadPortrait
	.word finn_portrait
	.byte ScrollText
	.text "Quite true. All the more reason to quit"
	.byte NewLine
	.text "dawdling."
	.byte NewLine
	.text "Come, let's move!"
	.byte WaitForA

























.byte EndText

dialogueChapter02Ending1

.byte Left_Slot
.word LoadPortrait
.word leif_portrait2
.text "...It was a hard-fought victory,"
.byte NewLine
.text "but we've taken control of Kerberos' Gate."
.byte WaitForA

.word PlayMusic
.byte $3B
.byte ScrollText

.byte Right_Slot
.word LoadPortrait
.word raydrik_portrait
.text "Nicely done. I'm impressed, truly." 
.byte NewLine
.text "Such a shame to spoil your moment,"
.byte NewLine
.text "but I must ask you to drop your weapons."
.byte WaitForA
.byte ScrollText
.text "Otherwise, I'll have to do something very ugly"
.byte NewLine
.text "to this very pretty young woman."
.byte WaitForA
.byte ScrollText

.word LoadPortrait
.word nanna_portrait

.byte Left_Slot
.byte ScrollText
.text "Nanna?!"
.byte WaitForA
.byte ScrollText

.byte Right_Slot
.word LoadPortrait
.word raydrik_portrait

.byte Left_Slot
.text "...Raydrik, you soulless parasite..."
.byte WaitForA
.byte ScrollText

.byte Right_Slot
.word LoadPortrait
.word nanna_portrait
.text "Run, Lord Leif!"
.byte NewLine
.text "Don't worry about me!"
.byte WaitForA

.byte Left_Slot
.text "Damn...!"
.byte WaitForA
.byte ScrollText

.byte Right_Slot
.byte ScrollText
.word LoadPortrait
.word raydrik_portrait

.byte Left_Slot
.text "Fine... Fine, I said!"
.byte NewLine
.text "I'm putting my weapons down,"
.byte NewLine
.text "so keep your hands off Nanna!"
.byte WaitForA

.byte Right_Slot
.text "Hah! See, the young pup knows how to heel!"
.byte NewLine  
.text "Men, move in and chain the good Prince Leif!"
.byte NewLine
.text "Then fan out and seize the rest of his forces!"
.byte WaitForA

.byte EndText

dialogueChapter02Ending2

.byte Right_Slot
.word LoadPortrait
.word eyvel_portrait

.text "Damn...! Little Leif got himself captured?"
.byte NewLine
.text "Well, two can play at that game."
.byte WaitForA
.byte ScrollText
.text "I'm goin' in and waving the white flag—"
.byte NewLine
.text "no doubt they'll arrest me too. I'll do what I can"
.byte NewLine
.text "to protect the Little Lord from the inside."
.byte WaitForA
.byte ScrollText
.text "The rest of you, hightail it outta here"
.byte NewLine
.text "and make ready to rescue him!"
.byte WaitForA

.byte EndText

dialogueChapter02Ending3

.byte Right_Slot
.word LoadPortrait
.word finn_portrait

.text "I suppose this was inevitable..."
.byte NewLine
.text "We...have no choice but to retreat..."
.byte WaitForA
.byte ScrollText
.text "Hold out for as long as you can, Lord Leif!"
.byte NewLine
.text "On my honor, I will come for you!"
.byte WaitForA

.byte EndText

dialogueChapter02Ending4

.byte Right_Slot
.word LoadPortrait
.word halvan_portrait

.text "Well... We lasted until now."
.byte NewLine
.text "No one can say we didn't give it our all..."
.byte WaitForA

.byte EndText

dialogueChapter02Ending5

.byte Right_Slot
.word LoadPortrait
.word osian_portrait

.text "Dammit, Leif..."
.byte NewLine
.text "Nothing to be done about it now, I guess."
.byte WaitForA
.byte ScrollText
.text "We're comin' after you,"
.byte NewLine
.text "so don't you dare go dying first, you hear?!"
.byte WaitForA

.byte EndText

dialogueChapter02Ending6

.byte Right_Slot
.word LoadPortrait
.word safie_portrait

.text "Gods above, watch over the prince..."
.byte WaitForA

.byte EndText

dialogueChapter02Ending7

.byte Right_Slot
.word LoadPortrait
.word dagdar_portrait

.text "Damn it all, the prince let 'imself be captured?"
.byte NewLine
.text "Can't much stand it meself, but fer now, I've no"
.byte NewLine
.text "choice but to head back to Mount Violdrake."
.byte WaitForA
.byte ScrollText
.text "This ain't the end, though: I'll round up"
.byte NewLine
.text "me whole crew and we'll storm Munster!"
.byte WaitForA

.byte EndText

dialogueChapter02CairpreHouseCairpre

.byte Right_Slot
.word LoadPortrait
.word bishop_portrait

.text "Master Cairpre! Thank the gods you're all right!"
.byte NewLine
.text "I was sick with worry..."
.byte WaitForA
.byte ScrollText
.text "The young master is a nobleman's ward,"
.byte NewLine
.text "and was coming to our village as a messenger,"
.byte NewLine
.text "but got mistaken for one of our own children!"
.byte WaitForA
.byte ScrollText
.text "You have my deepest thanks,"
.byte NewLine
.text "but I've little else to give..."
.byte WaitForA
.byte ScrollText
.text "Still, I imagine rescuing a child of Thracian"
.byte NewLine
.text "nobility ought to pay off sooner or later."
.byte WaitForA

.byte EndText

dialogueChapter02CairpreHouseOther

.byte Right_Slot
.word LoadPortrait
.word bishop_portrait

.text "Master Cairpre, taken by those savages..."
.byte NewLine
.text "Argh, a pox on them all! What am I to do...?"
.byte WaitForA

.byte EndText

dialogueChapter02LucciaHouseLuccia

.byte Right_Slot
.word LoadPortrait
.word oldlady3_portrait

.text "Luccia! Oh, me own girl, hale and hardy!"
.byte NewLine
.text "Thought me heart would give out from worry,"
.byte NewLine
.text "it would!"
.byte WaitForA
.byte ScrollText
.text "I can't begin to say how grateful I am"
.byte NewLine
.text "to ye, stranger."
.byte NewLine
.text "Don't have much in the way of thanks, but..."
.byte WaitForA
.byte ScrollText
.text "Mayhap this old parchment could be of some"
.byte NewLine
.text "good to you? We been puzzlin' over it fer years,"
.byte NewLine
.text "but what it does is beyond our ken."
.byte WaitForA
.byte ScrollText
.text "All we know is that merely holdin' it fills ye"
.byte NewLine
.text "with tremendous vim and vigor, amongst"
.byte NewLine
.text "other things. Hope it helps ye, I surely do."
.byte WaitForA

.byte EndText

dialogueChapter02LucciaHouseOther

.byte Right_Slot
.word LoadPortrait
.word oldlady3_portrait

.text "Me... Me daughter..."
.byte NewLine
.text "Please, good folk! Yer armed and fit fer battle!"
.byte NewLine
.text "Bring me girl, Luccia, back! I beg of ye!"
.byte WaitForA

.byte EndText

dialogueChapter02JubelHouseJubel

.byte Right_Slot
.word LoadPortrait
.word younglady_portrait

.text "Holy Heim! Jubel, yer safe!"
.byte NewLine
.text "You...gave me a real scare there..."
.byte NewLine
.text "I'm so glad to see you again."
.byte WaitForA
.byte ScrollText
.text "Whatever yer reasons, stranger,"
.byte NewLine
.text "thank you fer helpin'. Truly."
.byte WaitForA
.byte ScrollText
.text "Now listen, me older brother is an Imperial"
.byte NewLine
.text "soldier, but if'n you ever meet him, tell him"
.byte NewLine
.text "what the Empire done to our youngest kin."
.byte WaitForA
.byte ScrollText
.text "His name's Dalsin. Ain't a doubt in me mind"
.byte NewLine
.text "he'd help you, so don't go forgettin' it!"
.byte WaitForA

.byte EndText

dialogueChapter02JubelHouseOther

.byte Right_Slot
.word LoadPortrait
.word younglady_portrait

.text "Me kid brother, Jubel,"
.byte NewLine
.text "was taken to Kerberos' Gate..."
.byte WaitForA
.byte ScrollText
.text "Please, stranger! He's just a wee lad,"
.byte NewLine
.text "and you've the arms an' army to give"
.byte NewLine
.text "them Imperial dastards what-for!"
.byte WaitForA

.byte EndText

dialogueChapter02RomeoHouseRomeo

.byte Right_Slot
.word LoadPortrait
.word oldlady_portrait

.text "Hm? Oh, it can't be! Romeo, safe and sound..."
.byte NewLine
.text "From the depths of me heart, I thank ye."
.byte WaitForA
.byte ScrollText
.text "Fer bringing me boy back single-handed,"
.byte NewLine
.text "I'd like ye to have this."
.byte WaitForA
.byte ScrollText
.text "This here ring's been handed down"
.byte NewLine
.text "in me family fer as long as I can remember."
.byte NewLine
.text "It's enchanted, it is. Take it, I insist."
.byte WaitForA

.byte EndText

dialogueChapter02RomeoHouseOther

.byte Right_Slot
.word LoadPortrait
.word oldlady_portrait

.text "Please, I beseech ye! Save me boy, Romeo,"
.byte NewLine
.text "from that gods-forsaken fort!"
.byte WaitForA

.byte EndText