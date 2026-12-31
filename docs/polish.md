# Polish

Wording and look, nothing that blocks play. Phase 7 is done only when every line is ticked or ruled out.

- [x] Status bar and pause menu: "yen" now sits one space after six digits (999999, seen in the pause menu); "Money" moved left to make room (`mn09_01base.iba`, `mn09_01base2.iba`).
- [x] Tutorial 15_1: compared with the original; the Status thumbnail is as unreadable there as here, and the card list reads. Left as is.
- [x] Book covers with a visible repair around the title (`gyaruge-`, `earieru`, `sizunosanntokono`, `rinngu-rinnku`, `twuittiseru`, `kurenaihakurenai`, `nekomimito-sann`, `natuki`, `egcombat`, `mizutama`): looked at beside the originals, left as they are. The cart holds no art behind the Japanese lettering, so only painting by hand would improve them. The white wedge on `sizunosanntokono` is the cover's own, rebuilt.
- [x] Erase boxes: `rectcover.spill` (difference 24) flagged 72 redraws outside the book art and map textures; each was looked at beside its original and none shows a leftover stroke.
- [x] `gfx/survey.tsv`: no `none` or `unused` row was added after the phase 6 review.
- [x] Special Moves screen: "EP Cost" narrowed by 3 pixels.
- [x] Settings: each of the four difficulties was selected in game; the lit word covers the dim one.
- [x] Title screen: the glow under "SPECIAL" is now tiled from the clean glow to its left instead of blended into streaks.
- [x] Casino: looked at beside the originals; the bursts read as in the original. Left as is.
- [x] Sonohara gate: both plate textures looked at. The look on the 3D model is on the phase 8 list in `docs/status.md`.
- [x] Chapter 5 wall plates: the texture reads EX, C, A, LI, BO, L, G. The look in game is on the phase 8 list.
- [x] Chapter 6 floor: the seven tiles of the Japanese answer (て の り た い が ー) now carry P, A, L, M, T, O, P, checked tile by tile on the textures. The look on the model is on the phase 8 list.

## Wording

Minor suggestions from the story pass, not applied (now -> suggested). Apply with `batches.py fix`, then run the story pass on the changed chapters again.

- [x] I00562: "There's a rumor our school is haunted! Let's go see what it is with our own eyes!" -> "They say there's a ghost at school! Let's go see for ourselves what it really is!"
- [x] I17744: Look. The rest of that scene from before is starting. -> Look. Here comes the rest!
- [x] I17761: All riiight! With this liquor, we can get through that path from before. -> All riiight! With this liquor, we can get past that guy!
- [x] I18363: All right! Here comes the rest! The rest! -> All right! The rest! Show me the rest!
- [x] I18513: Just like Zetsumu, that bunch keeps on growing, too. I mean, people are alive, after all. -> They keep growing, just like Zetsumu~ And hey, they're living, breathing people, right?
- [x] I18659: It seems to involve the secret of a school idol known as Silver Stardust, or "Nuit Etoile". -> It seems to involve the secret of a school idol known as Silver Stardust.
- [x] I19232: The place where we have to protect Silver Stardust's secret is the library. Don't forget. -> Remember, we have to protect Silver Stardust's secret in the library.
- [x] I19682: Is it really okay to beat something an Entertainer created? -> Was it really okay to beat someone an Entertainer created?
- [x] I20555: Is somebody controlled by Zetsumu going to attack him again? -> Another attack by someone under Zetsumu's control?
- [x] I22560 (kept: see docs/story-declined.md): Do boys really want to peek at girls that badly? -> Do boys really want to see girls naked that badly?
- [x] I22446 (kept: see docs/story-declined.md): Ahh... My once-in-a-lifetime chance to get a peek... -> Ahh... My once-in-a-lifetime chance to admire the nude form...
- [x] I24596: I'll thank you to keep those dirty hands off my darling Supreme Throne, Hecate. -> I'll thank you to keep those dirty hands off Hecate, my darling Supreme Throne.
- [x] I25130: I won't hand her over even to my past self facing Touma Kamijou at "that moment." -> I won't hand her over, even to the man facing Touma Kamijou--my past self.
- [x] I25603: Right... I'm all right. I know. -> Yes... I'm all right. I know.
- [x] I25915: The one who's really bad... The one I can't forgive is Zetsumu, for using things like that. -> The one who's really to blame... I can't forgive Zetsumu for using that against us.
- [x] I26842: The real Shuri-san is incredibly strong too, but this one looked just about as strong. -> The real Shuri-san's incredibly strong, and this one looked just as tough.
- [x] I27699: Oh? Boy, you can tell the difference? -> Oh? Can you tell them apart, boy?
- [x] I27995: Oh? Boy, you can tell the difference? -> Oh? Can you tell them apart, boy?
- [x] I28449: This is the place where we had to beat the enemies in a set order, isn't it? -> This is where we had to take turns landing the last hit in a set order, right?
- [x] I28450: Yes. The scrap of paper we picked up was the clue. -> Yes. The memos we picked up gave us the clues.
- [x] I03189: Finding a way up besides the stairs is one option. Let's look around. -> We could try another way up. Let's look around.
- [x] I30279: The world of "Iriya no Sora, UFO no Natsu" is gone. There's no trace of what it used to be. -> The world of "Iriya no Sora, UFO no Natsu" has vanished. It can't be seen as it once was.
- [x] I30528 (kept: see docs/story-declined.md): ...I want to see you. -> ...I want to see him.
- [x] I31536: Then even the end... of my life... of Kizuna's... of our world... has to mean... something... -> Then my life... Kizuna's... even the end of our world... it all has to mean... something...
- [x] I03499 (applied in other words): It's fine. I'm not dumb enough to slip up like that. -> Don't worry, sir. I know better than that.
- [x] I32608 (applied in other words): It's fine. I'm not dumb enough to slip up like that. -> Don't worry, sir. I know better than that.
- [x] I13812: This is the hat I got back then... You could call it something like the soul of a Family executive. -> That's when I got this one... To a Family executive, his hat's like his very soul.
- [x] I13858: I hear you protected that so-called "world" of mine. -> I hear you saved what you call my "world".
- [x] I14160: Well, sure, that's true, but don't say stuff like that. It's bad for my heart. -> Well, sure, that's true, but... Quit giving me heart attacks, will you?
- [x] I14331: Takasu tells me that everyone here is what they call an Entertainer's creation. -> Takasu tells me they're all what they call Entertainers' creations.
- [x] I14760: Oh, it's Zappy... You're the one who came all this way to pick on me. What'd I ever do to you? -> Oh, it's that zappy girl... You came all this way to pick on me? What'd I ever do to you?
- [x] I15389 (kept: see docs/story-declined.md): Now that you mention it... He did say something about having her keep him company in bed. -> Now that you mention it... He did say something about having you keep him company in bed.
- [x] I45572 (applied in other words): You got Master of the Tarot.! -> You got Master of the Tarot.
- [x] I45584 (applied in other words): You got Our Home's Fox Deity.! -> You got Our Home's Fox Deity.
- [x] I45594 (applied in other words): You got Ballad of a Shinigami.! -> You got Ballad of a Shinigami.
- [x] I45692: Whoaaaa! -> Aaaaaah!
- [x] I45694: Why talk to me when you don't need anything? If you do that too much... -> Why the small talk? Keep it up and...
- [x] I45700: Ahaha... (That... What kind of death flag is that?) -> Ahaha... (Wait... What kind of flag was that?)
- [x] M01771: An artificial island turned lawless city. Jun, a girl who lives there, was just like a "cat". Cute, lithe, capricious-- and armed with "claws" that slice through everything-- -> An artificial island turned lawless city. Jun, a girl who lives there, is just like a "cat". Cute, lithe, capricious-- and armed with "claws" that slice through everything--
- [x] M01926: A "pop-up book" comes fluttering down to Fumito, an ordinary high schooler who hates reading. And out of it "really" pops a naked girl!? A literary (?) school comedy! -> A "pop-up book" flutters down to Fumito, an ordinary high schooler who hates reading. And what actually pops out? A naked girl!? A literary (?) school comedy!
- [x] M02941: "I will now perform sh-shurgery." The Medical Arts Club of private Chitosei High. There he met a lively, beautiful girl in a white coat!? A school story from Hazuki Minase arrives! -> "I will now perform sh-shurgery." Who do you meet at private Chitosei High's Medical Arts Club? A lively, beautiful girl in a white coat!? A school story from Hazuki Minase!
- [x] M01302: Ordinary 15-year-old. Since a plane crash 3 years ago, his friend Misao Minakami has followed him like a ghost. -> Ordinary boy, 15. His childhood friend Misao Minakami has trailed him like a ghost since a plane crash 3 years ago.
- [x] I08949 (applied in other words): Chapter 9 Sonohara, Festival Eve\nGo to the scene where Iriya first showed her true face. -> Chapter 9 Sonohara, Festival Eve\nGet your first glimpse of what Iriya's really like.
- [x] I46153 (applied in other words): A card that controls electricity. The key to beating the giant robot. -> A card that controls electricity. One of three needed to stop the giant robot.
- [x] I17920: ......? If she finds out, what do you do? -> ......? If she finds out, what'll you do?
- [x] I19071: The sheet music must be in the mansion. I haven't gone out once since it was entrusted to me! -> The sheet music must be somewhere on the estate. I haven't left since it was entrusted to me!
- [x] I19072: First floor, second floor, balcony, garden: please search every corner! It must be in the mansion! -> First floor, second floor, balcony, garden... Please search everywhere! It must be on the estate!
- [x] I19809 (applied in other words): I don't like it here. -> Hate this place.
- [x] I01520: It's not fun! Why do you keep pressing switches!? -> It's not fun! Why'd you have to press that switch!?
- [x] I01550 (kept: see docs/story-declined.md): The traps should all be disarmed. Let's go down to the bottom and make sure. -> The gas trap should be disarmed. Let's go down to the bottom and make sure.
- [x] I02069: Aw, why not? It's nice to have a mood like this once in a while. -> Aw, come on. It's kinda nice like this for a change.
- [x] I02072: And there's always some bunch who stay overnight to get the work done. -> And some kids even stay overnight to get it all done.
- [x] I02258: A Fuzetsu takes an enclosed space and cuts it off for a time from the world's flow, causality. -> A Fuzetsu temporarily cuts off the space inside it from the flow of cause and effect.
- [x] I02484 (applied in other words): Ring? Wringing necks? Rigor mortis? -> Ring? Ringworm? Wringing necks?
- [x] I02618: This is Shuri-san, so I can't say it won't happen. Let's hurry back underground! -> With Shuri-san? No... Well, I wouldn't rule it out. Let's hurry back underground!
- [x] I28159: Hmm, I bet the Fuzetsu and this world's magic interfered with each other, you know. -> Hmm, I bet the Fuzetsu and this world's magic interfered with each other!
- [x] I28176: There was a clothing store right around where I heard this music, you know! -> There was a clothing store right around where I heard this music!
- [x] I27180: Hear how low that engine sounds? We're near the middle of town, you know! -> Hear how low that engine sounds? We're near the middle of town!
- [x] I27184: This exhaust smell means we're around the sidewalk on the middle road, you know! -> That exhaust smell means we're by the sidewalk on the middle road!
- [x] I02715: How terribly he suffered! How much resolve it took for him to call himself her enemy! -> Do you know how much he suffers!? How much resolve it takes to call himself her enemy!?
- [x] I30008: I see. So this is how she's been protecting him... -> I see. So this is how it protects him...
- [x] I31718: ......... Dokuro-chan... I had so much fun with you... Every single da... -> ......... Dokuro-chan... Being with you every day made me so happ...
- [x] I03386: Now we have all the tablets. -> That's all the tablets in place.
- [x] I14283: Let's see, that Kitamura guy is Taiga Aisaka's... And if he's asking him to cheer her on, then... -> Let's see, Kitamura's the guy Taiga Aisaka... And if Ryuji wants him to cheer her on, then...
- [x] I15900: Is it okay for your health to be drinking while the sun's still this high? -> Isn't it bad for you to be drinking this early in the day?
- [x] M11676: Mows down the enemies ahead with a quick wooden sword. -> Rains down wooden sword blows on foes in her path.
- [x] I00723: Don't let your guard down. Stay alert until we're back where we started. -> Don't let your guard down. Stay alert until we're back in the world we came from.
- [x] I30369: You set the Soul Tablet into the "Iriya no Sora, UFO no Natsu" gravestone. -> You set the Soul Tablet into the gravestone of "Iriya no Sora, UFO no Natsu".

The changed chapters were read again until every one said ok. Minor suggestions from those later readings are not
filed: every reading brings new wording preferences. Their Critical and Important findings were fixed.
