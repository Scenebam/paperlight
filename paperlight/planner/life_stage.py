"""Stories of ordinary life: who is in them, what they do, where, and what they feel, staged with paper people, animals and things.
The director may ask for these shots, and where it does not, the script's own words are enough: every scene here is read out of the words alone, so it costs nothing. Words shown on the table are copied from the scene. The figures stand for the narrator and for unnamed or privately named people, never for a real person known by a full name."""
import re

import number_stage

PEOPLE = ("man", "woman", "boy", "girl", "old man", "old woman", "baby")
BEASTS = ("dog", "cat", "horse", "donkey", "cow", "sheep", "goat", "pig", "fox", "wolf", "bear", "lion", "elephant", "deer", "rabbit", "mouse", "tiger", "monkey", "camel", "giraffe", "zebra", "squirrel", "panda", "hippo", "ant"); BIRDS = ("bird", "crow", "dove", "eagle", "owl", "chicken", "duck", "seagull", "butterfly", "bee", "penguin"); FISH = ("fish", "shark", "whale", "dolphin", "turtle")
ANIMALS = (*BEASTS, *BIRDS, *FISH); LIVING = (*PEOPLE, *ANIMALS)
THINGS = ("tree", "pine", "bush", "flower", "sprout", "house", "shop", "school", "church", "building", "castle", "hospital", "lighthouse", "tent", "bridge", "windmill", "car", "van", "bus", "truck", "bicycle", "train", "boat", "ship", "plane", "rocket", "bed", "chair", "table", "sofa", "bench", "desk", "door", "window", "wardrobe", "fridge", "stove", "lamp", "candle", "clock", "mirror", "television", "piano", "guitar", "radio", "phone", "computer", "camera", "key", "letter", "book", "box", "chest", "suitcase", "bag", "gift", "cup", "bowl", "bread", "cake", "bottle", "apple", "jar", "ball", "bear toy", "kite", "balloon toy", "umbrella", "snowman", "fire", "ring", "photo", "map", "heart", "crown", "sword", "ladder", "well", "fence", "rock", "mountain", "moon", "sun", "star", "cloud", "world", "shoes", "coin", "net", "grave", "trophy", "flag", "broom", "shovel", "hammer", "axe", "basket", "bucket", "lantern", "hat", "drum", "violin", "bell", "telescope", "brush", "pen", "scissors", "rope", "feather", "leaf", "seed", "egg", "nest", "beehive", "cage", "cradle", "wheelchair", "counter", "stairs", "barn", "tractor", "cart", "sledge", "swing", "fountain", "statue", "anchor", "newspaper", "medicine", "mask", "volcano", "cave")
LOOKS = (*LIVING, *THINGS)
WEARS = ("chef", "doctor", "police", "soldier", "farmer", "sailor", "worker", "king", "queen", "nurse", "wizard", "priest", "pilot", "hood", "scarf", "cap", "hat", "suit", "bride", "explorer", "astronaut", "teacher")
INHAND = {"key", "letter", "book", "phone", "cup", "bread", "apple", "flower", "umbrella", "balloon toy", "kite", "guitar", "sword", "suitcase", "bag", "net", "candle", "photo", "map", "gift", "box", "cake", "bottle", "camera", "coin", "ring", "heart", "star", "trophy", "bear toy", "crown", "radio", "bowl", "jar", "ball", "shoes", "broom", "shovel", "hammer", "axe", "basket", "bucket", "lantern", "hat", "drum", "violin", "bell", "brush", "pen", "scissors", "rope", "feather", "leaf", "seed", "egg", "nest", "newspaper", "medicine", "mask"}
DOES = ("enter", "leave", "walk", "run", "chase", "follow", "drive", "fly", "swim", "ride", "hug", "give", "take", "hands", "talk", "pet", "open", "break", "burn", "glow", "grow", "shrink", "appear", "vanish", "rise", "set", "shake", "fall", "jump", "spin", "turn", "push", "pull", "sit", "sleep", "lie", "kneel", "wait", "read", "write", "phone", "eat", "work", "dig", "play", "dance", "sing", "wave", "cheer", "laugh", "smile", "cry", "sulk", "pray", "think", "wonder", "shrug", "shout", "point", "reach", "look_up", "look_down", "carry", "tremble", "listen", "crouch")
BY = ("walk", "run", "bicycle", "horse", "camel", "elephant", "car", "van", "bus", "truck", "train", "boat", "ship", "plane")
SKIES = ("sunrise", "day", "sunset", "dusk", "night", "moon", "stars", "aurora", "meteor", "eclipse", "rainbow", "storm")
OPENS = ("chest", "box", "gift", "suitcase", "letter", "book", "door", "wardrobe", "window", "fridge")
PLACES = {"tower", "shop", "deck", "kitchen", "bedroom", "classroom", "park", "farm", "mountains", "snowfield", "road", "beach", "lake", "cafe", "church", "attic", "garden", "theatre", "space", "undersea"}
SHOTS = {"play", "journey", "together", "changed", "thoughts", "climb", "heavens", "grow", "rooms", "unlock", "zoom", "small", "threads", "album", "letter"}
FLAT = {"zoom", "threads", "album", "letter"}   # these lie on a table; the others stand in a place
TIMES = {"play": 99, "journey": 2, "thoughts": 2, "heavens": 2, "together": 2, "letter": 2}   # how often in one film; the others are a surprise only once
GENTLE = {"heavens", "album", "letter", "threads", "rooms"}   # how a death may be told: by what is left, never by playing it

BRIEF = """
STORIES OF ORDINARY LIFE (experiences, families, journeys, animals, places; paper figures act them out. They need no cast and no picture)
Give "life": {what the shot needs}. Every "cue" and "label" is copied from this scene; a label has one to five words. "look" is one of: %s; or a thing: %s. A person may have "wears": %s. Give the same "name" to the same person all through the film; the narrator is "I".
- play: a scene acted out. "cast": one to five of {"name", "look", "wears", "label" (only when first met), "hidden": true (a black outline until their first cue)}, "things": up to four of {"name", "look"}, "acts": one to five, in the order told, of {"who", "do", "to", "with": a thing in the hand, "says": exact words quoted here, "mood": calm|happy|sad|wonder, "cue"}. do: %s.
- journey: "who", "by": %s, "stops": one to six of {"label", "look", "cue"} that go by.
- together: people come from both sides and gather. "people": two to eight of {"look", "wears", "label", "cue"}, "middle": {"look"}, "do": cheer|hands|dance|wave|pray|mourn|sit|gather.
- changed: a pop-up book folds one place away and raises what came after. "then", "now": each {"label", "things": one to four looks}, "cue": the words on which it turns.
- thoughts: clouds over somebody's head. "who", "mind": dream|memory|wish|fear, "things": one to four of {"look", "label", "cue"}.
- climb: "who", "steps": two to five of {"label", "cue"} they rise by; "fall_cue": the words on which they tumble down, if they do.
- heavens: the whole sky turns. "skies": one to five of {"what": %s, "label", "cue"}, "who": up to four who watch.
- grow: "what": tree|flower|life|her life (from a baby to old age), "stages": two to five of {"label", "cue"}.
- rooms: a doll's house lit room by room. "rooms": two to six of {"label", "look", "do", "cue"}.
- unlock: a shut thing shakes and leaks light, then opens on "cue". "what": %s, "inside": {"label", "look"}. Best when the story has made us wonder.
- zoom: one world inside a greater one. "levels": two to five of {"label", "look", "cue"}, smallest first. small: "who" before "against": {"label", "look" or "wave"}, which rises on "cue".
- threads: lives as threads. "lives": two to four of {"label"}, "events": one to five of {"what": meet|part|cross|knot|end, "label", "who": [labels], "cue"}.
- album: photographs dropped on a table. "photos": one to six of {"look", "with": [looks], "label", "missing", "cue"}. letter: "lines": one to five of {"text": exact words that were written, "cue"}, "sign".
A death is never played: use heavens, album, letter, threads or rooms. Places for "ground": %s, or any other place.
Keep people wondering: hide a face, leave a door shut or a letter unread until the words settle it.
""" % (", ".join(LIVING), ", ".join(THINGS), "|".join(WEARS), "|".join(DOES), "|".join(BY), "|".join(SKIES), "|".join(OPENS), ", ".join(sorted(PLACES)))



# A tale is directed by somebody who reads it as one. The pictures of the investigations are not even mentioned, so none can wander in.
STORY = """You direct a short narrated film acted on a small paper stage by folded-paper people, animals and things. You get the script cut into scenes. Someone who hears nothing should still follow it, and feel it.

FIRST UNDERSTAND IT. Read the whole script before you direct a line. For every scene settle, and write down in one short sentence as "means", what is really going on: who is there (also whoever "he", "she", "they" and "it" stand for), what it costs or gives them, and what the viewer should feel or wonder. Then stage that meaning, not the single words.

RULES
- Everybody who does something in a scene, or to whom it is done, is on stage under the same "name" as before. Whoever is only waited for, remembered or feared is not there: show the empty place, the thing they left, or a thought.
- "ground" is where the scene really happens, given for every scene. Follow the story: who sweeps the shop floor is in the shop again, who climbs the lighthouse is in the tower, sailors at work are on the deck, a boat that comes home comes to the harbor. Hold a place while the story stays there. There are: %s.
- Acts tell the scene in the order of its words: a deed, then what it does to the other. When one gives, the other takes, or looks, or cries. Two or three acts, each on its own word. Nobody just stands there while the words say what they do.
- What is only wanted, feared, planned or refused is not done on stage: show it in "thoughts", or the hand that stops.
- Weather is a "setting", never one of the "things". What broke, burnt or went out stays so in later scenes; what came out of it is there now.
- What is held is given as "with" and is not also in "things". A young animal has "young": true. "hidden" is only for somebody whose name or face the story keeps back. "label" is a name or who somebody is ("Tomas", "her father"), only the first time.
- Whoever the scene speaks of as being there is all there: a wife and two daughters are three figures.
- Only things that matter are on stage, and they are the very things the words mean. A likeness ("like a stone", "as high as a house") is never on stage. A light that goes out does "vanish"; the last thing left alone on a stage says more than a crowd.
- One thing the story turns on (a candle, a key, a loaf of bread) comes early, comes back changed, and is there at the end.
- "mood" follows the heart of the scene, also against the words: a joke at a grave is sad.
- "play" is the backbone. Use another shot only where the words truly are that: "climb" for getting higher step by step, "changed" for a place that became another, "together" for people who gather, "thoughts" for what is only in a head, "heavens" where the sky itself is the event. Never bend a scene to fit a shot. At most two of the same kind of play running without a new place, a new person or a new thing.
- Weather and hour: give "setting" {"hour": dawn|day|dusk|night, "weather": rain|storm|snow|wind|dust|fog, "light": lamp|day|window|dusk|noir} when the story has them there, also when an earlier scene said so. Rain that has begun goes on until the story says it stopped.
- Build it: open on the person or thing we should care about, let a question stand, slow down before the turn, and end on the one image that answers the beginning.
- Nothing is made up: no person, sum, sign or word that the script does not give.

Each scene: {"n": its number, "means": one sentence, "changes": what is different at the end of it, "shot", "mood": calm|tense|warm|cold, "ground", "setting" if any, "life": {what the shot needs}}
Direct every scene, in order, and add none.
%s
Where a sum of money or a count is itself the point, once or twice in a film:
%s
Reply with one JSON object only: {"thread": {"id": the thing or person it turns on, "pays_off": "..."}, "scenes": [...]}"""

SHOWN = """THIS IS A STORY.
ITS PEOPLE: ella: girl; grandfather: old man
SCENES
1. "Every Sunday, Ella and her grandfather flew a red kite on the beach."
2. "Then his hands began to shake, and he could not hold the string."
3. "One grey morning his chair by the window was empty."
4. "Ella took the kite down to the sea alone."
5. "The wind pulled hard, and for a moment it felt as if someone was holding on with her.\""""
ANSWER = {"thread": {"id": "kite", "pays_off": "they hold it together at the start; at the end she holds it alone and is not alone"}, "scenes": [
    {"n": 1, "means": "this is their happiest hour, and the kite is what joins them", "changes": "the kite goes up between them", "shot": "play", "mood": "warm", "ground": "beach", "setting": {"hour": "day", "weather": "wind"}, "life": {"cast": [{"name": "Ella", "look": "girl", "label": "Ella"}, {"name": "grandfather", "look": "old man", "label": "her grandfather"}], "things": [{"name": "kite", "look": "kite"}], "acts": [{"who": "kite", "do": "rise", "cue": "flew"}, {"who": "Ella", "do": "cheer", "mood": "happy", "cue": "red kite"}, {"who": "grandfather", "do": "look_up", "mood": "happy", "cue": "on the beach"}]}},
    {"n": 2, "means": "he is growing weak, and she sees it", "changes": "he lets go, and she reaches for him", "shot": "play", "mood": "cold", "ground": "beach", "setting": {"hour": "dusk", "weather": "wind"}, "life": {"cast": [{"name": "grandfather", "look": "old man"}, {"name": "Ella", "look": "girl"}], "things": [], "acts": [{"who": "grandfather", "do": "tremble", "mood": "sad", "cue": "began to shake"}, {"who": "Ella", "do": "hands", "to": "grandfather", "mood": "sad", "cue": "could not hold"}]}},
    {"n": 3, "means": "he has died, and only his chair says so", "changes": "nobody is in the chair", "shot": "play", "mood": "cold", "ground": "home", "setting": {"hour": "dawn", "light": "window"}, "life": {"cast": [{"name": "Ella", "look": "girl"}], "things": [{"name": "chair", "look": "chair"}, {"name": "window", "look": "window"}], "acts": [{"who": "Ella", "do": "enter", "cue": "morning"}, {"who": "Ella", "do": "look_down", "to": "chair", "mood": "sad", "cue": "was empty"}]}},
    {"n": 4, "means": "she does alone what they did together", "changes": "she arrives with the kite in her hand", "shot": "play", "mood": "calm", "ground": "beach", "setting": {"hour": "dawn"}, "life": {"cast": [{"name": "Ella", "look": "girl"}], "things": [], "acts": [{"who": "Ella", "do": "enter", "with": "kite", "mood": "sad", "cue": "took the kite"}, {"who": "Ella", "do": "wait", "with": "kite", "cue": "alone"}]}},
    {"n": 5, "means": "he is with her after all", "changes": "the kite climbs, and she smiles", "shot": "thoughts", "mood": "warm", "ground": "beach", "setting": {"weather": "wind"}, "life": {"who": {"name": "Ella", "look": "girl"}, "mind": "memory", "things": [{"look": "old man", "cue": "someone"}, {"look": "kite", "cue": "holding on"}]}}]}


def table(text): return {w: k.strip() for row in text.strip().split(";") for ws, k in [row.split(">")] for w in ws.split()}


KIN = table("grandmother grandma granny nana gran nan great-grandmother > old woman; grandfather grandpa granddad gramps great-grandfather > old man; mother mom mum mummy mama mommy wife aunt auntie woman lady sister girlfriend stepmother widow godmother > woman; father dad daddy papa husband uncle man brother boyfriend guy gentleman fellow stepfather widower godfather > man; boy son lad nephew schoolboy grandson > boy; girl daughter niece schoolgirl granddaughter > girl; baby newborn infant toddler > baby; child kid pupil schoolchild youngster > child; toy >")
KIN.pop("toy")
JOBS = table("doctor surgeon physician dentist vet > doctor; nurse midwife > nurse; teacher professor headmaster headmistress tutor > teacher; police policeman policewoman cop officer guard > police; soldier general sergeant > soldier; farmer shepherd rancher gardener > farmer; sailor fisherman captain > sailor; worker builder miner mechanic plumber carpenter driver postman mailman handyman cleaner > worker; king prince emperor > king; queen princess empress > queen; chef cook baker waiter butcher barista > chef; priest pastor vicar monk bishop rabbi imam > priest; pilot > pilot; wizard magician > wizard; thief burglar robber > hood; boss manager lawyer banker clerk businessman landlord groom > suit; bride > bride; traveller traveler tourist hiker explorer climber > explorer; astronaut > astronaut; stranger > hat")
GROUPS = table("children kids pupils students schoolchildren > girl,boy,girl; parents couple > woman,man; friends classmates teammates > woman,man,boy; neighbours neighbors people crowd everyone everybody villagers guests townspeople passers-by strangers islanders passengers locals audience nobody anybody anyone > woman,man,old man,girl,old woman; family relatives cousins > old woman,man,woman,boy; brothers sons boys > boy,boy; sisters daughters girls > girl,girl; men > man,man; women > woman,woman")
CREATURES = {**{k: k for k in ANIMALS}, **table("puppy hound mutt > dog; kitten tomcat > cat; pony mare foal > horse; calf bull ox > cow; lamb ewe ram > sheep; cub > bear; bunny hare > rabbit; rat > mouse; hen rooster cockerel chick > chicken; gull > seagull; raven magpie > crow; pigeon > dove; hawk falcon > eagle; robin sparrow swallow starling songbird parrot canary > bird; salmon goldfish trout > fish; tortoise > turtle; moth > butterfly; stag doe > deer; bees bumblebee honeybee > bee; penguins > penguin; giraffes > giraffe; hippopotamus > hippo; ants > ant; ape chimpanzee > monkey")}
OBJECTS = {**{k: k for k in THINGS if " " not in k}, **table("""envelope note message postcard telegram > letter; home cottage cabin farmhouse hut > house; bakery store market bookshop > shop; coffee tea mug teacup glass > cup; soup porridge > bowl; freezer refrigerator > fridge; cupboard closet > wardrobe; lorry pickup > truck; bike > bicycle; aeroplane airplane aircraft jet > plane; sapling seedling shoot > sprout; oak branch branches orchard roots > tree; fir > pine; rose tulip daisy sunflower bouquet blossom > flower; money dollars cash coins pounds savings > coin; stone boulder pebble > rock; hill peak > mountain; photograph picture painting portrait snapshot > photo; medal prize award > trophy; teddy doll toy > bear toy; balloon > balloon toy; oven cooker > stove; notebook diary novel journal > book; backpack handbag purse satchel > bag; present parcel package > gift; trunk > chest; laptop > computer; telephone mobile smartphone > phone; canoe sailboat rowboat dinghy raft kayak > boat; ferry liner > ship; torch lamplight bulb > lamp; bonfire flames flame > fire; earth globe planet > world; boots sneakers slippers > shoes; tv > television; couch armchair > sofa; theatre theater station library museum factory tower hotel apartment skyscraper block flat > building; temple chapel cathedral mosque > church; fiddle cello > violin; locket necklace bracelet > ring; watch alarm > clock; loaf sandwich toast > bread; suitcase luggage > suitcase; stool > chair; gate > door; forest woods forests > pine; tomb gravestone > grave; motorbike motorcycle > bicycle; taxi cab > car; wine beer milk > bottle; pill pills tablets > medicine; staircase stairway steps stair > stairs; sleigh sled toboggan > sledge; wagon wheelbarrow > cart; pail > bucket; spade > shovel; hatchet > axe; cap helmet bonnet > hat; hive beehives hives > beehive; paintbrush > brush; pencil quill > pen; cot crib > cradle; sculpture monument > statue; barns stable shed > barn; eggs > egg; seeds > seed; leaves > leaf; feathers > feather; cord string > rope; cavern > cave; crate > box""")}
ALIKE = {"mountains": "mountain", "hats": "hat"}
GROUNDS = [(k, re.compile(rf"\b(?:{p})\b", re.I)) for k, p in (("tower", "(?:in|inside|up|into) (?:the|his|her|an? \\w+|an?) (?:lighthouse|tower)|lamp room"), ("deck", "on deck|on board|aboard|the mast|the crew"), ("shop", "bakery|(?:his|her|the|their|our|my|a) (?:\\w+ )?(?:shop|store)|counter|bookshop"), ("kitchen", "kitchen|stove|oven"), ("bedroom", "bedroom|in bed|bedside|my bed|(?:her|his|my|our) room|pillow|bunk"), ("classroom", "classroom|in class|lesson|at school|the teacher|homework"), ("attic", "attic|loft|basement|cellar|wardrobe|behind the wall"), ("undersea", "underwater|pacific|atlantic|ocean floor|seabed|coral|reef|beneath the waves|dived?|deep sea"), ("space", "in space|orbit|spaceship|spacecraft|galaxy|astronaut"), ("beach", "beach|sand|shore|seaside|seashore|by the sea"), ("harbor", "harbou?r|docks?|fishing boats?|quay|pier"), ("lake", "lakes?|pond|river ?bank|river"), ("snowfield", "snow\\w*|blizzard|glacier|frozen|sledge?"), ("mountains", "mountains?|summit|peak|cliff|valley"), ("cafe", "caf[eé]|coffee shop|restaurant|diner"), ("church", "church|wedding|funeral|altar|temple|chapel"), ("theatre", "theatre|theater|concert|on stage|audience|orchestra"), ("garden", "garden|orchard|backyard|flower ?beds?"), ("farm", "farm\\w*|barn|fields?|tractor|harvest"), ("park", "park|playground|swings?"), ("hospital", "hospital|ward|clinic|surgery"), ("airport", "airport|runway|departure"), ("subway", "subway|underground station|metro|train station|platform"), ("office", "office|my job|my boss|desk job"), ("market", "market"), ("forest", "forests?|woods|jungle"), ("desert", "desert|dunes?"), ("island", "island"), ("village", "village"), ("road", "road|highway|motorway|drove|hitchhik\\w*"), ("street", "street|pavement|sidewalk|city|town|corner shop"), ("sea", "at sea|the sea|ocean|the waves|sail(?:ed|ing)"), ("home", "home|house|(?:swept|mopped|scrubbed|on) the floor|living room|sofa|window ?sill|apartment|hallway|upstairs|front door"))]
OUTDOORS = {"deck", "park", "farm", "mountains", "snowfield", "road", "beach", "lake", "garden", "harbor", "market", "forest", "desert", "island", "village", "street", "sea", "hills", "city", "marina"}
SKY = [(k, re.compile(rf"\b(?:{p})\b", re.I)) for k, p in (("sunrise", "sunrise|dawn|sun (?:rose|came up|was rising)|first light|daybreak"), ("sunset", "sunset|sun (?:set|went down|was setting|was going down)|dusk|nightfall"), ("aurora", "northern lights|aurora|green light|sky was (?:moving|dancing)|lights danced"), ("stars", "stars|starry|constellations?|milky way"), ("moon", "moon(?:light|lit)?|full moon"), ("meteor", "shooting stars?|meteors?|comet|falling star"), ("eclipse", "eclipse"), ("rainbow", "rainbow"), ("storm", "storm|thunder[a-z]*|lightning"), ("day", "sun came out|sun was shining|clear blue sky"), ("night", "that night|one night|at midnight|all night|the night was"))]
MIND = [("dream", r"dream(?:ed|t|s|ing)?(?! job| house)"), ("wish", r"wish(?:ed|es)?|hoped?|longed|wanted to be|imagin\w+|pictured"), ("fear", r"afraid|scared|terrified|feared|frightened|nightmares?|worried"), ("memory", r"remember(?:ed|s)?|missed|recall(?:ed|s)?|thought (?:of|about)|never forg[eo]t|memory|memories")]
MIND = [(k, re.compile(rf"\b(?:{p})\b", re.I)) for k, p in MIND]
SAD = re.compile(r"\b(?:cr(?:y|ied|ying)|wept|tears|sad\w*|lonely|alone|grief|griev\w+|heartbroken|lost|miss(?:ed|ing)|goodbye|never (?:came|saw|again)|sorry|afraid|empty|died|funeral|quit|rejected|failed)\b", re.I); GLAD = re.compile(r"\b(?:happ\w+|laugh\w*|smil\w+|love[ds]?|joy\w*|married|won|proud|best day|danc\w+|celebrat\w+|beautiful|hugg?\w*|birthday|delighted|cheer\w*)\b", re.I); AWE = re.compile(r"\b(?:never seen|suddenly|strange\w*|secret|mystery|amaz\w+|wonder\w*|could not believe|couldn't believe|impossible|shaking|gasp\w*|froze|stared|nobody knew|no one knew)\b", re.I)
DO = table("""give hand offer pass bring send present deliver lend throw > give; tell say ask whisper explain answer reply talk speak promise warn call_out greet chat beg admit > talk; sit > sit; sleep doze nap > sleep; read > read; write draw sign paint scribble > write; run rush hurry sprint race dash flee escape > run; come arrive enter return join visit appear_in > enter; leave go_away quit depart > leave; walk go wander march stroll step cross climb hike travel move head follow_path > walk; stand wait stay remain linger > wait; cry weep sob mourn > cry; laugh giggle > laugh; smile grin > smile; sing hum > sing; dance > dance; hug embrace kiss hold_tight cuddle comfort > hug; eat drink taste bite sip > eat; cook work build dig fix repair sew make bake wash clean water plant paint_over practise practice mend sweep > work; open unlock unwrap > open; break smash crack snap shatter tear > break; burn > burn; grow > grow; fall collapse slip trip tumble > fall; jump leap hop > jump; watch see notice spot stare look gaze > look; wave > wave; pray > pray; play > play; shout yell scream roar bark howl > shout; tremble shiver > tremble; chase hunt > chase; follow > follow; fly > fly; swim dive float > swim; ride > ride; drive steer > drive; carry drag lift hold keep wear > carry; find discover pick take grab steal catch buy receive get collect > take; think wonder decide know realise realize believe forget remember study guess > think; listen hear > listen; push > push; pull > pull; turn > turn; knock reach touch point > reach; kneel > kneel; shine glow light sparkle > glow; vanish disappear melt fade > vanish; appear emerge > appear; celebrate win cheer clap applaud > cheer; shake > shake; stop freeze arrive_at > wait; phone ring call > phone; use > work; pet stroke feed groom > pet; meet marry > hands; shrug refuse > shrug; hide > crouch; pack > work; miss > sulk; smell sniff > wonder; help save rescue greet > hands; learn > read; wake > sit""")
ALONE = {"glow", "vanish", "appear", "shake", "fall", "break", "burn", "grow", "rise", "set", "turn", "spin", "open"}   # what a thing can do by itself
ROOM = re.compile(r"\b(kitchen|bedroom|bathroom|attic|cellar|basement|living room|hallway|garage|upstairs|downstairs|study|nursery|dining room|roof)\b", re.I)
AFTER = re.compile(r"\b(?:(?:\w+ )?(?:years?|decades?) later|grew up|years passed|for years|today|nowadays|these days|by the time I was (?:\w+ty|\d\d)|my (?:job|wife|husband|boss|career)|I (?:quit|drove|married))\b", re.I)
YOUNG = re.compile(r"\b(?:when I was (?:a (?:little |small |young )?(?:child|kid|boy|girl)|little|small|young|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|\d|1[0-4])\b)|my (?:childhood|primary school|school teacher)|as a (?:child|kid|boy|girl)|I was (?:only |just )?(?:five|six|seven|eight|nine|ten|eleven|twelve|thirteen|[5-9]|1[0-4])(?: years old)?\b)", re.I)
FACTS = re.compile(r"\b(?:police|investigators?|detectives?|suspects?|transactions?|wallets|froze the accounts?|charged (?:in|with)|(?:January|February|March|April|May|June|July|August|September|October|November|December) (?:1[5-9]|20)\d\d|courts?|fraud\w*|scam\w*|compan(?:y|ies)|corporat\w+|millions?|billions?|trillion|banks?|investors?|crypto\w*|bitcoin|arrest\w*|CEO|governments?|president|minister|senat\w+|stolen|heist|robbery|murder\w*|killers?|FBI|CIA|lawsuits?|bankrupt\w*|shareholders?|stocks?|prosecut\w+|convicted|sentenced|prison|hack\w*|startup|founded|founder|valued|regulators?|smuggl\w+|cartel|terror\w*|war crimes?|election|scientists?|researchers?|percent|inflation|economy|empire|dynasty|invented|epidemic|outbreak|cholera|disease|evidence|officials?|theft|museum|drought)\b|%", re.I)
MINE = re.compile(r"\b(?:I|my|me|we|our|us|I'm|I'd|I've)\b")
HE, SHE = {"he", "him", "his", "himself"}, {"she", "her", "hers", "herself"}; THEY = {"they", "them", "their"}
HABITAT = table("lighthouse > island; ship boat > harbor; tree bush sprout kite > park; house church windmill well castle fence > village; building shop bus > street; car truck van bicycle > road; tent > forest; snowman sledge > snowfield; barn tractor beehive > farm; volcano > mountains; fountain swing statue > park; cave > hills; mountain > mountains; rocket > space; plane > airport; train > subway; bridge > village; grave > hills; pine > forest")
SPOKEN = re.compile(r"[\"“][^\"“”]*[\"”]|(?<=[,:] )(?<=(?:said|says|sked|told|ered|lied|rote|read|uted)[,:] )(?-i:[A-Z])[^\"“”.?!]*|(?:(?<=[.?!] )|^)[^\"“”.?!,]{2,70}(?=, (?:he|she|[a-z]+ [a-z]+|(?-i:[A-Z])[a-z]+) (?:said|asked|told|whispered|replied|shouted|answered)\b)", re.I)
FAMILY = {k for k in KIN if k not in ("man", "woman", "lady", "guy", "gentleman", "fellow", "boy", "girl", "lad", "baby", "newborn", "infant", "toddler", "child", "kid", "pupil", "schoolchild", "youngster", "schoolboy", "schoolgirl", "son", "daughter")}
MEN = set("james john robert michael william david richard joseph thomas charles daniel matthew anthony mark paul steven andrew joshua kevin brian george peter tom tomas ben sam jack harry henry oliver leo max luke adam alex eric frank fred arthur albert ali omar ahmed ibrahim musa emeka chidi tunde kofi kwame juan jose carlos pedro luis marco paolo pierre hans ivan raj arjun ravi wei hiroshi kenji noah liam ethan jacob simon martin philip patrick edward walter victor oscar felix hugo finn".split())
WOMEN = set("mary patricia jennifer linda elizabeth barbara susan jessica sarah karen nancy lisa betty margaret sandra ashley emily kim donna ruth helen rachel alice grace rose lily ellen ann anne jane joan beth kate claire esther miriam hannah abigail zoe chloe agnes iris violet hazel ingrid astrid yasmin fatou ngozi amara chioma mei yuki sakura carmen pilar dolores".split())
VIOLENT = re.compile(r"\b(?:restrain\w*|attack\w*|shot|shoot\w*|stab\w*|rob(?:bed|bers?|bery)?|kill\w*|tied|beat(?:en|ing)?|threat\w*|st[eo]l\w*|theft|thie\w+|kidnap\w*|tortur\w*|murder\w*|rap(?:e|ed|ist)|abus\w+|gun\w*|bomb\w*)\b", re.I)   # no paper person plays this in a true report
BODY = {"hand", "hands", "arm", "arms", "shoulder", "neck"}
STANDS = {"sea": "ship", "ocean": "ship", "snow": "snowman", "home": "house", "music": "piano", "song": "guitar", "flying": "plane", "money": "coin", "love": "heart", "space": "rocket", "future": "star", "childhood": "ball", "war": "sword", "time": "clock", "city": "building", "world": "world"}   # what is seen when somebody thinks of it
QUOTE = re.compile(r"[\"“]([^\"“”]{2,68})[\"”]")


def at(text, words):
    words = str(words or "").strip(" .,;:!?\"“”"); m = re.search(rf"(?<!\w){re.escape(words)}(?!\w)", text, re.I) if words else None; return m.start() if m else -1


def cased(words): words = str(words).strip(" .,;:!?\"“”"); return words[:1].upper() + words[1:]


def hash_of(s):
    h = 2166136261
    for c in str(s): h = (h ^ ord(c)) * 16777619 & 0xffffffff
    return h


class Story:
    """Reads the whole script once: who is in it, and for every scene who is there, where it is and how it feels. The same person looks the same from start to end."""
    def __init__(self, texts, nlp, wn, people=(), real=0):
        self.texts, self.docs, self.wn = texts, [nlp(t) for t in texts], wn; self.script = " ".join(texts); self.full = {w.lower() for p in people if len(p.split()) > 1 for w in p.split()} | {w.lower() for d in self.docs for e in d.ents if e.label_ == "PERSON" for w in [q for q in e.text.replace("'s", "").split() if q[:1].isupper() and q.lower() not in KIN] if len([q for q in e.text.replace("'s", "").split() if q[:1].isupper() and q.lower() not in KIN]) > 1}; self.key = hash_of(self.script); self.cast = {}; self.refs = [{} for _ in texts]; self.skin = self.key % 6
        self.ages = self.aged(); self.ordinary = self.is_ordinary(people, real); self.last = {"m": None, "f": None, "all": None, "it": None}; self.new = [set() for _ in texts]; self.read()
        self.grounds = self.where(); self.watch = [[] for _ in texts]

    def is_ordinary(self, people, real):
        """Whether this is somebody's life or a tale, and not a report on the world."""
        n = len(self.texts); told = SPOKEN.sub(" ", self.script); mine = len(MINE.findall(told)); facts = len(FACTS.findall(told)); self.folk = self.first_names()
        names = {e.text for d in self.docs for e in d.ents if (e.label_ in ("ORG", "PRODUCT", "EVENT", "LAW") or e.label_ == "PERSON" and len(e.text.split()) > 1) and not {w.lower() for w in e.text.split()} <= self.folk | {"the"}}
        beasts = sum(t.lemma_.lower() in CREATURES for d in self.docs for t in d); self.teller = mine >= max(2, n * .3)
        if self.teller: return facts <= n * .7 and len(names) <= n * .7
        if real or self.full: return False
        homely = sum(t.lemma_.lower() in KIN or t.lemma_.lower() in CREATURES or t.lemma_.lower() in GROUPS or t.lower_ in GROUPS or t.lemma_.lower() in JOBS for d in self.docs for t in d); lived = sum(t.lower_ in self.folk | HE | SHE for d in self.docs for t in d)
        return facts <= n * .15 and len(names) <= n * .12 and homely + lived * .5 >= n * .35 or facts <= 1 and not names and beasts >= max(2, n * .22) or facts <= n * .3 and len(names) <= n * .2 and homely and homely + lived >= n   # somebody may owe a bank money and still be one baker with one shop

    def first_names(self):
        """People known by one name alone: the word stands for somebody who does something, or is a name people have."""
        out = set()
        for d in self.docs:
            for t in d:
                low = t.lower_
                if t.pos_ != "PROPN" or not t.is_alpha or t.text.isupper() or low in KIN or low in JOBS or low in self.full or t.ent_type_ in ("GPE", "LOC", "FAC", "DATE", "NORP", "TIME") and low not in MEN | WOMEN: continue
                if t.is_sent_start and low not in MEN | WOMEN and self.wn.synsets(low, "n") and not any(q.text == t.text and not q.is_sent_start for x in self.docs for q in x): continue   # "Moss grew over the names"
                if any(q.pos_ == "PROPN" and abs(q.i - t.i) == 1 for q in d): continue
                if t.ent_type_ == "PERSON" or low in MEN | WOMEN or t.dep_ == "nsubj" and t.head.pos_ == "VERB" and re.search(r"\b(?:he|she|his|her|him)\b", self.script, re.I) and t.ent_type_ != "ORG": out.add(low)
        return out

    def aged(self):
        young, out = False, []
        first = next((i for i, t in enumerate(self.texts) if YOUNG.search(t)), None)
        for i, t in enumerate(self.texts):
            if YOUNG.search(t): young = True
            elif AFTER.search(t): young = False
            out.append(young or first is not None and i < first and not AFTER.search(t) and i > 0)
        return out

    def adult(self, noun):
        """A man or a woman, for a word that does not say which."""
        return ("man", "woman")[hash_of(noun) % 2]

    def person(self, key, look, wears=None, name=None):
        """One of the people of this story, dressed for good the first time they are met."""
        if key not in self.cast:
            n = len(self.cast); kin = look.startswith("old") or key in KIN or key == "I"; self.cast[key] = {"look": look, "wears": wears, "seed": (self.key + 4 * n) % 9 + 9 * (self.skin if kin else (self.skin + n) % 6) + 54 * ((self.key // 7 + (0 if kin else n)) % 5), "name": name or key}
        return key

    def look_of(self, key, i):
        """How they are at this point: the narrator grows up."""
        a = dict(self.cast[key]); 
        if key == "I": a["look"] = {"man": "boy", "woman": "girl"}[a["look"]] if self.ages[i] else a["look"]
        return {k: v for k, v in a.items() if v is not None}

    def gender(self, i, t):
        """He or she, by the next word that says so."""
        for j in range(i, min(i + 3, len(self.docs))):
            for q in self.docs[j]:
                if j == i and q.i <= t.i: continue
                if q.lower_ in HE: return "man"
                if q.lower_ in SHE: return "woman"
                if j == i and q.i > t.i and q.lemma_.lower() in KIN: break
        return None

    def read(self):
        me = "man" if re.search(r"\bI was (?:a|the only) (?:little |small |young )?(?:boy|man|father)\b|\bas a boy\b", self.script, re.I) else "woman" if re.search(r"\bI was (?:a|the only) (?:little |small |young )?(?:girl|woman|mother)\b|\bas a girl\b|\bpregnant\b", self.script, re.I) else self.adult(self.script)
        self.named, self.trade, self.alias, self.same = {}, {}, {}, {}; gone = set(); self.spoken = [[m.span() for m in SPOKEN.finditer(t)] for t in self.texts]
        for d in self.docs:   # "an old man named Tomas"
            for t in d:
                if t.pos_ == "PROPN" and t.dep_ in ("oprd", "attr", "appos", "dobj", "ccomp"):
                    h = t.head; h = h.head if h.lemma_.lower() in ("name", "call") and h.dep_ in ("acl", "relcl") else h
                    if h.pos_ == "NOUN" and (h.lemma_.lower() in KIN or h.lemma_.lower() in JOBS or h.lemma_.lower() in CREATURES): self.named[t.text.lower()] = (h, d)
        for d in self.docs:   # "my father was a baker", "Bella was a small brown dog"
            for t in d:
                if t.dep_ == "attr" and t.head.lemma_ == "be" and not any(c.dep_ == "neg" for c in t.head.children) and (s := next((c for c in t.head.children if c.dep_ == "nsubj"), None)) is not None:
                    own = t.lemma_.lower()
                    if s.pos_ == "PROPN" and (own in CREATURES or own in KIN or own in JOBS): self.named[s.text.lower()] = (t, d); self.trade[t.doc.text, t.i] = s
                    elif s.pos_ == "NOUN" and (own in KIN or own in JOBS) and s.lemma_.lower() not in KIN and s.lemma_.lower() not in OBJECTS: self.same[t.doc.text, s.i] = t   # "the last keeper was a woman named Agnes"
                    elif own in JOBS and (s.lemma_.lower() in KIN or s.lower_ in ("i", "he", "she")): self.trade[t.doc.text, t.i] = s
        for i, d in enumerate(self.docs):
            for t in d:
                if any(a <= t.idx < z for a, z in self.spoken[i]) or t.pos_ in ("NOUN", "PROPN") and re.search(r"\b(?:as \w+ as|like)(?: an?| the)? (?:\w+ )?$", d.text[:t.idx], re.I): continue   # what is only said, or only likened to
                low, lem = t.lower_, t.lemma_.lower(); found = None
                if low in ("i", "me", "myself", "we", "us") and not self.teller and self.ordinary: found = [self.last["all"]] if self.last["all"] else None   # somebody in the story is speaking
                elif low in ("i", "me", "myself") or low in ("we", "us"): found = [self.person("I", me)]; found += [self.last["with"]] if low in ("we", "us") and self.last.get("with") and self.last["with"] not in gone else []
                elif low in ("my", "our"): continue
                elif low in HE | SHE | THEY and t.dep_ != "poss":
                    many = [k for k in self.last.get("many") or [] if k != "I" and k not in gone]; k = (many if len(many) > 1 else [self.person("workers 1", "man", "worker"), self.person("workers 2", "man", "worker")] if re.search(r"\b(?:built|pulled|knocked|tore|took|closed|shut|cut|opened|painted|dug|locked)\b", d.text, re.I) else many) if low in THEY and self.last.get("many") else self.last["m" if low in HE else "f" if low in SHE else "many"] if low not in THEY or self.last.get("many") else self.last["all"]; found = k if isinstance(k, list) else [k] if k else None
                elif low == "it" and self.last["it"] and not (self.last["it"] in self.cast and t.head.lemma_ in ("be", "say", "read") or t.head.lemma_ in ("say", "read")) and not re.match(r"it (?:was|is|had been|started to|began to) (?:rain|snow|cold|hot|dark|late|early|night|morning)", d[t.i:].text, re.I): found = [self.last["it"]]
                elif t.pos_ in ("NOUN", "PROPN", "PRON") and (t.dep_ not in ("compound", "npadvmod") or lem in CREATURES or t.dep_ == "npadvmod" and lem in KIN): found = self.meet(i, t, low, lem)
                if found: self.refs[i][t.i] = found
            pair = list(dict.fromkeys(k for ks in self.refs[i].values() for k in ks if k in self.cast and not re.search(r" \d$", k)))
            pair = [k for k in pair if k not in gone]
            if len(pair) > 1: self.last["many"] = pair[:3]
            if (t := self.dies(i)) is not None: gone |= {k for q in (*t.children, t.head) for k in self.refs[i].get(q.i, []) if k in self.cast and k != "I"}   # they are not among "us" any more

    def meet(self, i, t, low, lem):
        """Who or what a noun is, on this stage. None when there is no paper for it."""
        old = any(c.lower_ in ("old", "elderly", "aged") for c in t.children); small = any(c.lower_ in ("little", "young", "small") for c in t.children); mine = next((c.lower_ for c in t.children if c.dep_ == "poss"), "")
        if low in self.full: return None
        def one(key, look, wears=None):
            k = self.person(key, look, wears)
            if look in ANIMALS: self.last["it"] = self.last["all"] = k; self.new[i].add(k); return [k]
            g = "m" if self.cast[k]["look"] in ("man", "boy", "old man") else "f"; self.last.update({g: k, "all": k}); self.new[i].add(k) if not any(k in v for r in self.refs[:i] for v in r.values()) else None
            if k != "I": self.last["with"] = k if mine in ("my", "our") or k == self.last.get("with") else self.last.get("with")
            return [k]
        if (d := (t.doc.text, t.i)) in self.trade:   # not somebody else
            of = self.trade[d]; keys = self.refs[i].get(of.i)
            if keys and lem in JOBS and keys[0] in self.cast: self.cast[keys[0]]["wears"] = JOBS[lem]
            return keys
        if t.dep_ == "pobj" and t.head.lower_ == "as" or low in ("nobody", "anybody", "anyone") and "subj" not in t.dep_: return None   # "as a child" is still the same person; "I knew nobody" shows nobody
        if d in self.same: return self.meet(i, self.same[d], self.same[d].lower_, self.same[d].lemma_.lower())
        if low in GROUPS or lem in GROUPS and t.tag_ in ("NNS", "NNPS", "NN") and lem not in KIN: rows = GROUPS.get(low) or GROUPS[lem]; keys = [self.person(f"{low} {n + 1}", q) for n, q in enumerate(rows.split(","))]; self.last["many"] = keys; return keys
        if low in ("street", "town", "village", "school") and any(c.lower_ in ("whole", "entire", "all") for c in t.children): keys = [self.person(f"people {n + 1}", q) for n, q in enumerate(GROUPS["people"].split(","))]; self.last["many"] = keys; return keys
        if t.pos_ == "PROPN" and low in self.named: h, _ = self.named[low]; own = h.lemma_.lower()
        elif t.pos_ == "PROPN" and lem not in KIN and low not in KIN:
            if t.ent_type_ != "PERSON" and low not in self.folk or not self.ordinary: return None
            return one(low, self.called(low) or self.gender(i, t) or self.adult(low))
        else: h, own = t, lem
        name = next((q for q, (x, _) in self.named.items() if x is t or x.text == h.text and x.sent.text == h.sent.text), None)
        said = self.called(name) if name else None
        if name and own in KIN: self.alias[own] = name
        if own in KIN and not name and own in self.alias and mine: name = self.alias[own]
        if own in KIN:
            look = KIN[own]
            if look == "child": look = {"man": "boy", "woman": "girl"}[self.gender(i, t) or self.adult(own + self.script[:9])]
            old = old or any(c.lower_ in ("old", "elderly") for c in h.children); look = f"old {look}" if old and look in ("man", "woman") else {"man": "boy", "woman": "girl"}.get(look, look) if small and own in ("man", "woman", "brother", "sister") else look
            if own in ("daughter", "son") and (AFTER.search(self.texts[i]) or t.head.lemma_ in ("marry", "work", "drive", "water")): look = {"daughter": "woman", "son": "man"}[own]
            whose = next((c.lemma_.lower() for c in t.children if c.dep_ == "poss" and c.lemma_.lower() in {**KIN, **JOBS}), ""); return one(name or (f"{whose} {own}".strip()), look)
        if t.pos_ == "NOUN" and (own in ("partner", "mate", "chick", "young", "offspring", "pup", "hatchling", "cub", "calf", "foal", "leader", "twin") or own in KIN and mine in ("his", "her", "its", "their") and not any(a["look"] in PEOPLE for a in self.cast.values())) and own not in ("man", "woman") and (k := next((a["look"] for a in reversed(list(self.cast.values())) if a["look"] in ANIMALS), None)) and not (own in CREATURES and own in ("chick", "cub", "calf", "foal") and CREATURES[own] != k and own != "chick"): return one(own, k)   # a penguin's partner is a penguin
        if own in ("queen", "worker", "soldier", "guard", "drone") and (k := next((q for q in ("bee", "ant") if re.search(rf"\b(?:{q}s?|hives?)\b", self.script, re.I)), None)): return [self.person(own, k)]   # the queen of a hive is a bee
        if own in JOBS and t.tag_ == "NNS": keys = [self.person(f"{low} {n}", q, JOBS[own]) for n, q in ((1, "man"), (2, "woman"))]; self.last["many"] = keys; return keys
        if own in JOBS: g = said or self.gender(i, t) or {"king": "man", "queen": "woman", "bride": "woman"}.get(own) or self.adult(own); return one(name or own, f"old {g}" if old else g, JOBS[own])
        if own in CREATURES and t.pos_ != "ADJ": k = self.person(name or own, CREATURES[own]); self.last["it"] = self.last["all"] = k; self.new[i].add(k); return [k] if t.tag_ not in ("NNS",) else [k, self.person(f"{own} 2", CREATURES[own])]
        if own in ("note", "record") and re.search(r"\b(?:s[aiu]ng\w*|songs?|music|piano|played|melody)\b", self.texts[i], re.I): return None   # a note that is sung
        look = ALIKE.get(low) or OBJECTS.get(low) or OBJECTS.get(own)
        if look and t.head.lower_ in ("in", "at", "on") and self.ground_of(self.texts[i][t.idx:t.idx + len(t.text)]) and look in ("house", "school", "church", "hospital", "shop", "mountain", "pine"): return None   # that is where it happens
        if own in ("engine", "motor"): look = next((k for ks in reversed([ks for r in self.refs[:i + 1] for ks in r.values()]) for k in ks if k in BY and k in THINGS), "car")
        if own in ("city", "council", "government", "town", "authorities") and t.dep_ == "nsubj" and self.ordinary: return one("the " + own, self.adult(own), "suit")
        if look:   # what a sentence is about is what "it" will mean; a thing only named beside it is not
            if look not in ("sun", "moon", "star", "cloud", "coin") and (t.dep_ in ("nsubj", "nsubjpass", "dobj", "attr", "conj") or not self.last["it"]): self.last["it"] = look
            return [look]
        if self.ordinary and (s := self.wn.synsets(own, "n")) and s[0].lexname() == "noun.person" and t.pos_ == "NOUN": return one(own, self.gender(i, t) or self.adult(own)) if t.tag_ == "NN" else None
        return None

    def called(self, name):
        n = re.escape(name)
        if m := re.search(rf"\b(?:(Mr|Sir|Uncle|Grandpa|King|Prince)|Mrs|Ms|Miss|Madam|Aunt|Auntie|Grandma|Queen|Princess)\b\.? (?:[A-Z][\w'-]+ )?{n}\b", self.script, re.I): return "man" if m[1] else "woman"
        if m := re.search(rf"\b(?:When|While|After|Before|As|Once|Because|If|Although) {n} [^,.!?]*, (he|she)\b", self.script, re.I): return "man" if m[1].lower() == "he" else "woman"   # "When Baba was seven, he planted a seed"
        return "man" if name in MEN else "woman" if name in WOMEN or name.endswith(("a", "ie", "elle", "ette")) else None

    def ground_of(self, words): return next((k for k, p in GROUNDS if p.search(words)), None)

    def where(self):
        """The place of every scene: the last one that was named, until another is."""
        out, now = [], None; self.said_here = []
        for i, (t, d) in enumerate(zip(self.texts, self.docs)):
            t = re.sub(r"\b(?:beside|above|outside|near|behind|past|opposite|over) (?:the|a|an|our|my) (?:\w+ )?(?:bakery|restaurant|caf[eé]|church|hospital|office|school|kitchen|shop|house)\b", lambda m: "-" * len(m[0]), t, flags=re.I); spots = [q for q in d if q.dep_ == "pobj" and q.head.lower_ in ("in", "at", "on", "to", "into", "behind", "through", "over", "beside", "inside", "along", "above", "by", "under", "from")]; close = [k for q in spots if q.pos_ != "PROPN" and (k := self.ground_of(t[q.left_edge.idx if q.left_edge.i > q.i - 4 else q.idx:q.idx + len(q.text)]))]; back = re.search(r"\b(?:went|came|go|come|got|drove|walked) (?:back )?home\b", t, re.I)
            here = "home" if back else close[0] if close else self.ground_of(re.sub(r"\b(?:named|called) \w+", "", t)); now = here or now; self.said_here.append(bool(here)); out.append(now)
        return [k or next((q for q in out if q), None) for k in out]

    def ground(self, i):
        """Where this scene is; nobody is left in the same corner of a home for a whole film."""
        g = self.grounds[i] or ("home" if self.ordinary else "street"); hero = self.hero(); kind = self.cast[hero]["look"] if hero in self.cast else hero
        if kind in FISH and g in ("home", "sea", "undersea", "beach"):   # what lives in water is seen in it, and people meet it from the shore
            there = {k for ks in self.refs[i].values() for k in ks}; return "beach" if any(self.cast.get(k, {}).get("look") in PEOPLE for k in there) else ("undersea", "undersea", "sea")[i % 3] if not there or hero in there else g if g != "home" else "sea"
        if self.grounds[i] is None and kind in ("horse", "donkey", "cow", "sheep", "goat", "pig", "chicken", "duck"): return "farm"
        if self.grounds[i] is None and kind in ("fox", "wolf", "bear", "deer", "tiger", "monkey", "owl", "elephant", "lion"): return "forest" if kind not in ("elephant", "lion") else "desert"
        big = next((k for ks in self.refs[i].values() for k in ks if k in HABITAT and k not in ("sprout", "bush", "snowman", "kite")), None)
        if big and g not in OUTDOORS and g not in ("undersea", "space", "airport", "subway"): return HABITAT[big]   # no lighthouse stands in a living room
        if self.grounds[i] is None:
            there = [k for ks in self.refs[i].values() for k in ks if k in HABITAT] or [k for k in [hero] if k in HABITAT]
            if there: return HABITAT[there[0]]
        run = 0
        while i - run - 1 >= 0 and self.grounds[i - run - 1] == self.grounds[i] and not self.said_here[i - run]: run += 1   # how long since the place was named
        return {"home": ("home", "home", "bedroom", "kitchen", "garden", "kitchen"), "village": ("village", "village", "farm"), "sea": ("sea", "sea", "beach"), "street": ("street", "street", "park")}.get(g, (g,) * 6)[run % (6 if g == "home" else 3)] if self.ordinary else g

    def dies(self, i):
        """Whether a living being's death is told here: an engine may die on an empty road."""
        for t in self.docs[i]:
            if t.lemma_.lower() in ("die", "drown", "kill", "murder", "perish") and t.pos_ == "VERB":
                who = [q for q in t.children if q.dep_ in ("nsubj", "nsubjpass", "dobj")] or ([t.head] if t.dep_ == "relcl" else [])
                if not who or any(self.alive(self.refs[i].get(q.i)) or q.lower_ in ("he", "she", "they", "who", "people") for q in who): return t
            if t.lemma_.lower() in ("funeral", "death", "suicide") or t.lower_ == "dead" and t.head.lemma_ == "be": return t
            if t.lemma_ == "pass" and any(c.lower_ == "away" for c in t.children): return t
        return None

    def alive(self, keys): return bool(keys) and any(k in self.cast for k in keys)

    def mood(self, i): t = self.texts[i]; return "sad" if SAD.search(t) and not GLAD.search(t) else "happy" if GLAD.search(t) else "wonder" if AWE.search(t) else "calm"

    # --- who does what

    def deeds(self, i):
        """What is done here, in order: who, what, to whom, with what, and on which word."""
        d, out = self.docs[i], []; refs = self.refs[i]; subj = {}; carry = getattr(self, "subject", {}).get(i - 1) if d[0].lower_ in ("and", "but", "then", "or") or d[0].pos_ == "VERB" else None
        for v in d:
            if v.pos_ not in ("VERB", "AUX") or v.dep_ in ("aux", "auxpass", "amod", "compound") or any(a <= v.idx < z for a, z in self.spoken[i]): continue
            who = next((c for c in v.children if c.dep_ in ("nsubj", "nsubjpass")), None); passive = who is not None and who.dep_ == "nsubjpass"
            if who is None: subj[v.i] = subj.get(v.head.i) if v.dep_ in ("conj", "advcl", "xcomp", "acl", "ccomp") else ([v.head] if v.dep_ in ("relcl", "acl") else None)
            elif who.lower_ in ("who", "that", "which") and v.dep_ == "relcl": subj[v.i] = [v.head]
            else: subj[v.i] = [who, *(c for c in who.children if c.dep_ == "conj")]
            mine = [k for s in subj.get(v.i) or [] for k in refs.get(s.i, [])] or (carry or [] if not subj.get(v.i) else []); no = any(c.dep_ == "neg" for c in v.children) or bool(re.search(r"\b(?:never|nobody|no one|not)\b", d[v.left_edge.i:v.i].text, re.I))
            if v.dep_ in ("ccomp", "xcomp") and any(q["v"].i == v.head.i and q["low"] == "no" for q in out): continue   # what nobody said is not seen
            if no and any(k in self.cast for k in mine) and v.dep_ in ("ROOT", "conj") and v.pos_ == "VERB": out.append({"v": v, "keys": mine, "do": "shrug", "got": [], "aim": None, "to": None, "more": "", "low": "no", "passive": False}); continue
            if no or any(c.dep_ == "aux" and c.lower_ in ("would", "could", "might", "may", "will", "should", "can") for c in v.children): continue
            if v.dep_ in ("xcomp", "advcl", "ccomp") and v.head.lemma_ in ("want", "plan", "decide", "hope", "promise", "refuse", "tell", "ask", "wish", "need", "dream", "like", "know", "think"): continue
            if v.dep_ == "relcl" and v.head.pos_ in ("NOUN", "PRON") and v.head.lower_ not in ("who",) and who is not None and who.lower_ not in ("who", "that"): continue   # "the key she gave me" is no deed of now
            low = v.lemma_.lower()
            if low == "want" and (x := next((c for c in v.children if c.dep_ == "xcomp"), None)) is not None and who is not None: out.append({"v": v, "keys": [k for s in subj[v.i] for k in refs.get(s.i, [])], "do": "point", "got": [k for c in x.children if c.dep_ == "dobj" for k in refs.get(c.i, [])], "aim": None, "to": None, "more": "", "low": low, "passive": False}); continue
            more = next((c.lower_ for c in v.children if c.dep_ == "prt" or c.dep_ == "advmod" and c.lower_ in ("up", "down", "away", "out", "back")), ""); keys = mine; obj = next((c for c in v.children if c.dep_ == "dobj"), None); got = [k for k in refs.get(obj.i, [])] if obj is not None else []
            aim = next((k for c in v.children if c.dep_ == "dative" for q in (c, *c.children) for k in refs.get(q.i, [])), None); to = next((k for p in v.children if p.dep_ == "prep" and p.lower_ in ("to", "at", "with", "into", "toward", "towards", "beside", "after", "on", "in", "for") for q in p.children if q.dep_ == "pobj" for k in refs.get(q.i, [])), None); do = DO.get(f"{low}_{more}") or DO.get(low)
            if low == "learn" and any(c.dep_ == "xcomp" for c in v.children): continue
            if low == "fall" and any(c.lower_ == "asleep" for c in v.children): do = "sleep"
            if low in ("shake", "nod", "bow") and obj is not None and obj.lemma_ == "head": do = "shrug"
            if low in ("take", "have") and obj is not None and obj.lemma_ in ("bite", "sip", "breakfast", "lunch", "dinner"): do = "eat"
            if passive: got, keys, obj = keys, [k for p in v.children if p.dep_ == "agent" for q in p.children for k in refs.get(q.i, [])], who
            if do is None and (s := self.wn.synsets(low, "v")): do = {"verb.motion": "walk", "verb.communication": "talk", "verb.perception": "look", "verb.consumption": "eat", "verb.creation": "work", "verb.contact": "reach", "verb.cognition": "think", "verb.possession": "take", "verb.competition": "play"}.get(s[0].lexname())
            if low in ("die", "stop", "break") and keys and keys[0] not in self.cast: do = "shake"
            if low in ("have", "own", "keep") and do != "eat" and keys and got and got[0] in INHAND: do = "carry"
            if do is None or low in ("be", "seem", "become", "start", "begin", "try", "manage") or low in ("get", "turn") and not got and (low == "get" or keys and keys[0] in self.cast): continue
            touch = next((c for c in v.subtree if c.lower_ in BODY and c.dep_ in ("dobj", "pobj") and c.head in (v, *v.children)), None); whose = touch is not None and next((k for c in touch.children if c.dep_ == "poss" for k in (["I"] if c.lower_ == "my" and "I" in self.cast else refs.get(c.i) or [self.last_of(i, c)])), None)
            if whose and keys and whose not in keys: do, got, aim = ("hug" if touch.lower_.startswith(("arm", "neck")) else "hands"), [whose], whose   # into her arms, by my hand
            out.append({"v": v, "keys": keys, "do": do, "got": got, "aim": aim, "to": to, "more": more, "low": low, "passive": passive})
        return out

    def last_of(self, i, t):
        """Whom his or her means here."""
        kind = {"man", "boy", "old man"} if t.lower_ in HE else {"woman", "girl", "old woman"}
        return next((k for j in range(i, -1, -1) for n, ks in reversed(list(self.refs[j].items())) if j < i or n < t.i for k in ks if k in self.cast and k != "I" and self.cast[k]["look"] in kind), None)

    def acted(self, i):
        """The scene as a play: the cast, the things, and what they do."""
        text = self.texts[i]; cast, things, acts = [], [], []
        def bring(k, late=False):
            if k in self.cast: 
                if k not in cast and len(cast) < 5: cast.append(k)
                return k in cast
            if k not in things and len(things) < 4: things.append(k)
            return k in things
        deeds = self.deeds(i); self.subject = {**getattr(self, "subject", {}), i: next(([k for k in q["keys"] if k in self.cast] for q in deeds if any(k in self.cast for k in q["keys"])), None)}
        for q in deeds:
            v, do, keys, got = q["v"], q["do"], q["keys"], q["got"]; cue = v.text; people = [k for k in keys if k in self.cast]; lead = people[0] if people else None
            if not lead:   # a thing does it
                k = (keys or (got if q["passive"] or do in ALONE else []) or [None])[0]
                if k is None or k in self.cast: 
                    if k is None: continue
                if do in ("enter", "walk", "run", "drive", "leave") and k in ("car", "van", "bus", "truck", "bicycle", "train", "boat", "ship", "plane"): act = "leave" if do == "leave" else "enter"
                elif k == "sun": act = "rise" if q["more"] in ("up", "out") or do != "leave" else "set"
                else: act = do if do in ALONE else {"work": "appear", "take": "appear", "enter": "appear", "give": "appear", "carry": "appear", "leave": "vanish", "run": "shake", "shout": "shake", "phone": "shake", "wait": "shake"}.get(do)
                if act and bring(k): acts.append({"who": k, "do": act, "cue": cue})
                continue
            for k in people[1:4]: bring(k)
            if not bring(lead): continue
            a = {"who": lead, "do": do, "cue": cue}; thing = next((k for k in got if k not in self.cast), None); other = next((k for k in [q["aim"], *got, q["to"]] if k in self.cast and k != lead), None)
            if thing and q["low"] in ("sell", "lose", "throw", "drop", "abandon", "leave", "buy", "build", "make", "create") and not other and bring(thing):
                acts += [{"who": lead, "do": "work" if q["low"] in ("build", "make", "create") else "wave" if q["low"] == "sell" else "look_down" if q["low"] != "buy" else "smile", "to": thing, "cue": cue}, {"who": thing, "do": "appear" if q["low"] in ("buy", "build", "make", "create") else "vanish", "cue": cue}]; continue
            if thing and q["more"] == "down" and q["low"] in ("pull", "tear", "knock", "cut", "burn", "break", "blow") and bring(thing): acts += [{"who": lead, "do": "point", "to": thing, "cue": cue}, {"who": thing, "do": "burn" if q["low"] == "burn" else "fall", "cue": "down"}]; continue
            if other and self.cast[lead]["look"] in ANIMALS and do in ("hug", "hands", "jump") and self.cast[other]["look"] in PEOPLE and bring(other): acts.append({"who": other, "do": "pet", "to": lead, "cue": cue}); continue
            if other and do in ("pull", "push", "carry", "work") and self.cast[other]["look"] in PEOPLE and q["low"] in ("pull", "lift", "catch", "help", "carry", "hold", "save", "comfort"): do = a["do"] = "hands"
            if do == "give":
                if other and bring(other): a["to"] = other; a["with"] = thing if thing in INHAND else "gift" if not thing else None; 
                if "to" not in a or a.get("with") is None: a["do"] = "carry" if thing in INHAND else "wait"; a["with"] = thing if thing in INHAND else None; a.pop("to", None)
            elif do == "take":
                if thing and bring(thing): a["to"] = thing; a["do"] = "take" if thing in INHAND else "point" if thing in ("house", "building", "church", "mountain", "castle") else "reach"
                elif other and bring(other): a.update(do="hands", to=other) if self.cast[other]["look"] in PEOPLE else a.update(do="pet", to=other)
                else: a["do"] = "wonder"
            elif do in ("talk", "hug", "hands", "pet", "chase", "follow"):
                if other and bring(other): a["to"] = other; a["do"] = "pet" if self.cast[other]["look"] not in PEOPLE and do in ("hug", "hands", "talk") else do
                else: a["do"] = {"talk": "talk", "hug": "smile", "hands": "smile", "pet": "work", "chase": "run", "follow": "walk"}[do]
            elif do == "carry":
                if thing in INHAND and self.cast[lead]["look"] in PEOPLE: a["with"] = thing
                elif thing and bring(thing): a.update(do="reach", to=thing)
                elif other and bring(other): a.update(do="hug", to=other)
                else: a["do"] = "wait"
            elif do in ("open", "break", "burn", "push", "pull"):
                if thing and bring(thing): a["to"] = thing
                else: a["do"] = "work"
            elif do in ("sit", "sleep", "wait") and self.cast[lead]["look"] in PEOPLE and (q["to"] in ("chair", "sofa", "bench", "bed") or do == "sleep" and q["to"] is None): a["to"] = q["to"] or "bed"; bring(a["to"]) or a.pop("to")
            elif do in ("ride", "drive"):
                ride = next((k for k in (thing, q["to"]) if k and (k in ("bicycle", "car", "van", "bus", "truck", "train", "boat", "ship", "plane") or self.cast.get(k, {}).get("look") in ("horse", "camel", "elephant"))), None) or "car"; bring(ride); a.update(do="ride", to=ride) if ride in things + cast else a.update(do="walk")
            elif do == "look":
                up = q["more"] == "up" or thing in ("sun", "moon", "star", "cloud", "mountain") or re.search(r"\b(?:sky|stars?|ceiling)\b", text, re.I); a["do"] = "look_up" if up else "look_down" if q["more"] == "down" else "wonder"
                if not up and (k := next((k for k in got if k != lead), None)) and bring(k): a["to"] = k
            elif do in ("eat", "read", "write", "work", "phone", "play"):
                if thing in INHAND and do != "work": a["with"] = thing
                elif thing and bring(thing): a["to"] = thing
            elif do in ("glow", "vanish", "appear", "shake", "turn", "swim", "fly") and self.cast[lead]["look"] in PEOPLE: 
                if do == "shake" or do == "turn" and thing: a["do"] = "tremble" if do == "shake" else "reach"
                elif do == "vanish": a["do"] = "leave"
                elif do != "turn": a["do"] = "enter" if do == "appear" else "walk" if do == "fly" else "smile" if do == "glow" else "wave"
            elif do == "grow" and self.cast[lead]["look"] in PEOPLE: a["do"] = "wait"
            elif do in ("enter", "walk") and self.cast[lead]["look"] in ANIMALS: a["do"] = "enter"
            elif do == "walk" and (k := q["to"]) and k not in self.cast and bring(k): a["to"] = k
            elif do == "point" and (k := next((k for k in got if k != lead), None)) and bring(k): a["to"] = k
            if a["do"] in ("run", "enter", "walk", "sit", "dance", "laugh", "cry", "cheer", "listen", "wait", "eat", "work", "swim", "sing", "leave", "dig", "sleep") and "with" not in a: acts += [{"who": k, "do": a["do"], **({"to": a["to"]} if "to" in a and a["do"] in ("work", "eat") else {}), "cue": cue} for k in people[1:3] if k in cast]   # they do it together
            acts.append({k: v for k, v in a.items() if v is not None})
        if m := re.search(r"\b(?:would not|wouldn't|did not|didn't|refused to) start\b", text, re.I):   # it coughs, and stays where it is
            k = next((k for ks in self.refs[i].values() for k in ks if k in BY and k in THINGS), None)
            if k and bring(k): acts.append({"who": k, "do": "shake", "cue": "start"})
        if m := re.search(r"\blights? (?:went|came|goes|comes|flicker\w*|was|were) ?on?\b", text, re.I):
            k = next((k for ks in self.refs[i].values() for k in ks if k in ("window", "lamp", "house", "lighthouse")), "lamp")
            if bring(k): acts.append({"who": k, "do": "glow", "cue": m[0].split()[0]})
        if self.ordinary and (m := re.search(r"\b(?:who(?:ever)? (?:had |was |could )?(?:lit|did|made|left|wrote|sent|took|lived|put|done|was)|someone|somebody|a (?:figure|shape|shadow))\b", text, re.I)) and len(cast) < 4 and not any(q["dep"] for q in [{"dep": m[0].lower().startswith("who") and re.search(r"\b(?:man|woman|boy|girl|friend|dog|person|people|\w+er|father|mother) $", text[:m.start()], re.I)}]):   # somebody nobody has seen yet stays a black outline
            self.person("somebody", self.adult("somebody"), "hood"); cast.append("somebody")
        for n, keys in self.refs[i].items():   # whoever and whatever else is there
            t = self.docs[i][n]
            if t.dep_ in ("poss",) or re.search(r"\b(?:no|without|never|not)\s+(?:\w+\s+)?$", text[:t.idx], re.I): continue
            for k in keys[:3]: bring(k)
        return cast, things, acts


def first_word(doc, after=-1):
    """A word of this scene with some weight, to start on."""
    return next((t.text for t in doc if t.idx > after and t.pos_ in ("NOUN", "VERB", "ADJ", "PROPN", "ADV") and len(t.text) > 2 and doc.text.lower().find(t.lower_) == t.idx), doc[0].text)


def phrase(t, most=5):
    """A noun with what belongs to it, as short as it can stand on a card."""
    from built import phrase as short
    try: return short(t, most)
    except Exception: return t.text


def scenes(st, i):
    """(shot, what it needs) for this scene, what its words call for most first. A play is always there at the end, when anybody or anything can be shown."""
    text, d, refs = st.texts[i], st.docs[i], st.refs[i]; cast, things, acts = st.acted(i); lead = next((k for k in cast if k == "I"), None) or (cast[0] if cast else None) or ("I" if "I" in st.cast else st.last_with(i)); who = lambda k: {"name": k, **{q: v for q, v in st.look_of(k, i).items() if q != "name"}}; card = lambda t: {"label": cased(phrase(t)), "cue": t.text}; looks = lambda t: next((st.look_of(k, i)["look"] if k in st.cast else k for k in refs.get(t.i, []) if k in LOOKS or k in st.cast), None)
    watching = [who(k) for k in cast if st.cast[k]["look"] not in FISH][:3] or ([who(lead)] if lead else []); quoted = QUOTE.findall(text); gone = st.dies(i); nouns = [t for t in d if t.pos_ in ("NOUN", "PROPN") and t.dep_ != "compound"]
    skies = sorted(((m.start(), k, m[0]) for k, p in SKY if (m := p.search(text)) and not re.search(r"\b(?:no|without)\s+$", text[:m.start()], re.I)), key=lambda q: q[0])
    if gone is not None:
        yield "heavens", {"skies": [{"what": "sunset", "cue": gone.text}, {"what": "stars"}], "who": []}
        dead = next((k for q in (*gone.children, gone.head) for k in refs.get(q.i, []) if k in st.cast), None)
        if dead: yield "album", {"photos": [{"look": st.look_of(dead, i)["look"], "seed": st.cast[dead]["seed"], "cue": first_word(d)}]}
        return
    wrote = re.search(r"\b(?:letters?|notes?|diary|postcard|wrote|written|message|read)\b", text, re.I)
    if wrote and quoted and sum(map(len, quoted)) > 9: yield "letter", {"lines": [{"text": q, "cue": " ".join(q.split()[:3]).strip(".,;:!?")} for q in quoted[:5]]}
    if skies and (len(skies) > 1 or re.search(r"\bsky|northern|look(?:ed|ing)? up|watch\w*|storm|(?:green|strange|red|blue) light", text, re.I) or not acts and not cast or any(k in ("day", "sunrise", "sunset", "aurora", "meteor", "eclipse", "rainbow") for _, k, _ in skies)) and not (i and len(skies) == 1 and re.search(r"\bsky\b|" + dict((k, p.pattern) for k, p in SKY)[skies[0][1]], st.texts[i - 1], re.I)): yield "heavens", {"skies": [{"what": k, **({"cue": w.split()[-1]} if w else {})} for _, k, w in ([(0, skies[0][1], "")] if len(skies) == 1 and skies[0][1] != "day" else [(0, "storm" if re.search(r"\b(?:rain\w*|storm\w*)\b", " ".join(st.texts[max(0, i - 3):i + 1]), re.I) else "sunrise", ""), *skies] if [q[1] for q in skies] == ["day"] else skies)[:4]], "who": watching}
    shut = re.search(r"\b(?:open(?:ed|s)?|unlock(?:ed|s)?|unwrapp?ed|key turned|inside (?:was|were|there|lay|it))\b", text, re.I)
    if shut:
        near = [(j, t, k) for j in (i, i - 1, i - 2) if j >= 0 for t in reversed(list(st.docs[j])) for k in st.refs[j].get(t.i, []) if k in OPENS]; mine = {t.i for j, t, _ in near if j == i}; within = shut[0].lower().startswith("inside")
        inside = next((t for t in nouns if t.idx > shut.start() and (t.i not in mine or within) and t.dep_ in (("nsubj", "attr") if within else ("nsubj", "attr", "dobj", "pobj"))), None); inside = next((t for t in nouns if within and inside is not None and t.i >= inside.i and t.dep_ in ("nsubj", "attr", "conj") and looks(t)), inside); kept = next((k for j, t, k in near if not (j == i and inside is not None and t.i >= inside.i)), None)
        if inside is not None and kept: yield "unlock", {"what": kept, "inside": {"label": cased(phrase(inside)), **({"look": looks(inside)} if looks(inside) and looks(inside) != kept else {}), **({"seed": st.cast[k]["seed"]} if (k := next((k for k in refs.get(inside.i, []) if k in st.cast), None)) else {})}, "cue": inside.text}
    if len(rooms := list(dict.fromkeys(m[1].lower() for m in ROOM.finditer(text)))) > 1: yield "rooms", {"rooms": [{"label": cased(r), "cue": r, **({"look": st.look_of(k, i)["look"]} if (k := next((k for n, ks in refs.items() for k in ks if k in st.cast and d[n].sent == next(t for t in d if t.idx >= at(text, r)).sent), None)) else {})} for r in rooms[:6]]}
    grown = next((t for t in d if t.lemma_.lower() in ("grow", "bloom", "sprout", "blossom")), None); plant = next((k for j in range(i, -1, -1) for ks in st.refs[j].values() for k in ks if k in ("tree", "sprout", "flower", "pine", "bush")), None)
    when = [m for m in re.finditer(r"\b(?:in )?((?:1[5-9]|20)\d\d|(?:year after year|winter|spring|summer|autumn|one day|today|(?:\w+ )?(?:days?|weeks?|months?|years?) later))\b", text, re.I)]
    if plant and (len(when) > 1 or grown is not None and plant):
        stages = [{"label": cased(m[1]), "cue": m[1].split()[-1]} for m in when[:4]]; parts = [t for t in nouns if t.lemma_.lower() in ("seed", "leaf", "root", "branch", "blossom", "trunk", "fruit", "flower", "tree")]; stages = stages if len(stages) > 1 else [card(t) for t in parts[:4]] if len(parts) > 1 else [*stages, *(card(t) for t in parts[:1])]
        if len({q["label"].lower() for q in stages}) > 1: yield "grow", {"what": "flower" if plant == "flower" else "tree", "stages": sorted(stages, key=lambda q: at(text, q["cue"]))}
    going = next((t for t in d if t.lemma_.lower() in ("drive", "travel", "walk", "ride", "sail", "fly", "cycle", "hike", "journey", "wander", "run", "cross", "march") and t.pos_ == "VERB" and not any(c.dep_ == "neg" for c in t.children)), None)
    if going is not None and lead:
        passed = [q for p in d if p.lower_ in ("past", "through", "across", "over", "to", "into", "along", "around") and p.dep_ in ("prep", "conj") or p.lower_ == "past" for q in p.subtree if p in going.subtree and q.pos_ in ("NOUN", "PROPN") and q.dep_ in ("pobj", "conj", "dobj") and q.i > p.i and q.lemma_.lower() not in ("day", "night", "hour", "year", "week", "morning", "time", "mile")]; passed = list(dict.fromkeys(passed))
        if passed and (len(passed) > 1 or re.search(r"\b(?:days?|hours|miles|weeks|all night|north|south|east|west|for hours|kilomet\w+)\b", text, re.I)):
            ride = next((k for j in range(i, max(i - 4, -1), -1) for ks in st.refs[j].values() for k in ks if k in BY), None); lem = going.lemma_.lower(); by = {"drive": ride if ride in ("car", "van", "bus", "truck") else "car", "sail": ride if ride in ("boat", "ship") else "boat", "fly": "plane", "cycle": "bicycle", "ride": ride or "bicycle", "run": "run"}.get(lem, "walk")
            yield "journey", {"who": who(lead), "by": by, "stops": [{**card(t), **({"look": looks(t)} if looks(t) else {})} for t in passed[:6]]}
    mind = next(((k, m) for k, p in MIND if (m := p.search(text))), None)
    if mind and lead and not re.search(r"\b(?:not|never|n't)\s+$", text[:mind[1].start()]):
        about = [t for t in nouns if t.idx > mind[1].end() and (looks(t) or t.dep_ in ("dobj", "pobj", "conj", "attr"))][:3]; dreamer = next((k for q in st.deeds(i) if q["v"].idx <= mind[1].start() + 2 for k in q["keys"] if k in st.cast), lead)
        if about: yield "thoughts", {"who": who(dreamer), "mind": mind[0], "things": [{**card(t), **({"look": k} if (k := looks(t) or STANDS.get(t.lemma_.lower())) else {})} for t in about]}
    crowd = [k for ks in refs.values() for k in ks if k in st.cast and re.search(r" \d$", k)]; joined = re.search(r"\b(?:held hands|gather\w*|celebrat\w+|danc\w+|together|came (?:out|from|to)|joined|cheer\w*|party|wedding|birthday|sang|clapp\w+|prayed|married)\b", text, re.I); social = list(dict.fromkeys([*crowd, *cast]))
    if joined and len(social) > 2: how = "hands" if "hands" in joined[0].lower() or re.search(r"\bhand in hand\b|held hands", text, re.I) else "dance" if "danc" in joined[0].lower() else "pray" if "pray" in joined[0].lower() else "cheer" if re.search(r"celebrat|cheer|party|birthday|clapp|wedding|married", joined[0], re.I) else "gather"; mid = next((k for k in things if k not in ("coin",)), None) or (plant and re.search(r"\bit\b", text) and "tree") or None; yield "together", {"people": [who(k) for k in social[:7]], **({"middle": {"look": mid}} if mid else {}), "do": how, "end_cue": joined[0].split()[-1]}
    turned = re.search(r"\b(?:used to be|once stood|became|turned into|replaced by|where .+ (?:stood|was))\b", text, re.I)
    if turned:
        a = [t for t in nouns if t.idx < turned.start()][-1:]; z = [t for t in nouns if t.idx > turned.end()][:1]
        if a and z and looks(a[0]) and looks(z[0]) and looks(a[0]) not in LIVING: yield "changed", {"then": {**card(a[0]), "things": [looks(a[0])]}, "now": {**card(z[0]), "things": [looks(z[0])]}, "cue": z[0].text}
    seen = re.search(r"\b(?:photos?|photographs?|album|pictures? of)\b", text, re.I); shown = [k for n, ks in refs.items() for k in ks if seen and d[n].idx > seen.end() and k in cast and st.cast[k]["look"] in PEOPLE]
    if shown: yield "album", {"photos": [{"look": st.look_of(k, i)["look"], "seed": st.cast[k]["seed"], "wears": st.cast[k]["wears"], "cue": next((d[n].text for n, ks in refs.items() if k in ks), first_word(d))} for k in dict.fromkeys(shown)][:5]}
    tiny = re.search(r"\b(?:so small|tiny|towered|gigantic|enormous|huge|giant|taller than|bigger than|how small)\b", text, re.I); big = next((k for j in range(i, max(i - 4, -1), -1) for ks in st.refs[j].values() for k in ks if k in ("mountain", "tree", "building", "church", "ship", "whale", "elephant", "castle", "lighthouse", "world", "pine") or st.cast.get(k, {}).get("look") in ("whale", "elephant", "bear")), None)
    wave = re.search(r"\bwaves?\b", text, re.I)
    if tiny and lead and (big or wave): yield "small", {"who": who(lead), "against": {"label": cased(tiny[0]), "look": "wave" if wave else st.cast.get(big, {}).get("look") or big}, "cue": tiny[0].split()[-1]}
    if re.search(r"\b(?:married|fell in love|met again|never saw (?:him|her|them|each other) again|parted|said goodbye|found each other|lost touch)\b", text, re.I):
        two = list(dict.fromkeys([*( ["I"] if re.search(r"\b(?:I|we)\b", text) and "I" in st.cast else []), *(k for k in cast if k != "I"), *([st.last_with(i)] if st.last_with(i) else [])]))[:2]; m = re.search(r"\b(?:married|fell in love|met again|never saw (?:him|her|them|each other) again|parted|said goodbye|found each other|lost touch)\b", text, re.I)
        if len(two) == 2: yield "threads", {"lives": [{"label": "Me" if k == "I" else cased(re.sub(r" \d$", "", k))} for k in two], "events": [{"label": cased(m[0]), "what": "part" if re.search(r"never|part|goodbye|lost", m[0], re.I) else "knot" if m[0].lower() == "married" else "meet", "cue": m[0].split()[-1]}]}
    if made := played(st, i, cast, things, acts, lead): yield "play", made


def played(st, i, cast, things, acts, lead):
    text, d = st.texts[i], st.docs[i]
    if not cast and not things:
        if not st.ordinary: return None
        blow = re.search(r"\b(?:winds?|storm|thunder)\b", text, re.I); sail = next((k for j in range(i, -1, -1) for ks in st.refs[j].values() for k in ks if k in ("boat", "ship")), None) if st.ground(i) in ("sea", "harbor") else None
        if lead and (not blow or MINE.search(text)): cast = [lead]; things, acts = ([sail], [{"who": sail, "do": "shake", "cue": blow[0]}, {"who": lead, "do": "tremble", "cue": blow[0]}]) if blow and sail else ([], [{"who": lead, "do": "tremble", "cue": blow[0]}] if blow else [])
        elif not blow and (hero := st.hero()): cast, things = ([hero], []) if hero in st.cast else ([], [hero])
        else: things = ["tree" if st.ground(i) in OUTDOORS else "lamp"]; acts = [{"who": things[0], "do": "shake" if things[0] == "tree" else "glow", "cue": (re.search(r"\bwinds?|storm|thunder\b", text, re.I) or [first_word(d)])[0]}]   # nobody is there: the place itself
    mood = st.mood(i); quoted = QUOTE.findall(text); wide = {"car", "van", "bus", "truck", "house", "building", "church", "school", "castle", "ship", "plane", "train"}; things = [k for k in things if k not in wide][:4 if len(cast) < 3 else 2] + [k for k in things if k in wide][:1]; used = {*cast, *things}
    ground = st.ground(i); things = [k for k in things if not (k in ("fire",) and ground in ("bedroom",))]
    acts = [{k: v for k, v in a.items()} for a in acts if a["who"] in used and a.get("to", a["who"]) in used][:5]
    if not acts:
        first = (cast or things)[0]; person = first in st.cast
        if person: look = st.cast[first]["look"]; near = next((k for k in things if k not in st.cast and k not in ("sun", "moon", "star", "cloud", "coin")), None); acts = [{"who": first, "do": "tremble" if MIND[2][1].search(text) else {"sad": "sulk", "happy": "smile", "wonder": "wonder"}.get(mood) or ("wonder" if near else ("think", "look_up", "walk", "listen")[(st.key + i) % 4]) if look in PEOPLE else ("enter", "look_up", "turn", "listen")[i % 4], "cue": first_word(d), **({"to": near} if near else {})}]
        else: acts = [{"who": k, "do": "appear" if k not in ("sun", "moon") else "rise", "cue": next((d[n].text for n, ks in st.refs[i].items() if k in ks), first_word(d))} for k in things[:3]]
    if quoted and (said := next((a for a in acts if a["do"] == "talk"), None)): said["says"] = quoted[0]
    if len(cast) == 1 and not things and acts[-1]["do"] == "leave": acts[-1]["do"] = "walk"   # an empty stage says nothing: we go along with them
    held = {a.get("with") for a in acts}; aim = {a.get("to") for a in acts} | {a["who"] for a in acts}; things = [k for k in things if k not in held or k in aim]   # what is in a hand is not also on the floor
    rows = []
    for k in cast:
        a = {"name": k, **{q: v for q, v in st.look_of(k, i).items() if q != "name"}}; word = re.sub(r" \d$", "", k)
        if k in st.new[i] and k != "I" and not re.search(r" \d$", k) and at(text, word) >= 0 and (word in st.named or k in FAMILY or any(t.lower_ == word and t.pos_ == "PROPN" for t in d)): a["label"] = cased(word)
        if k == "somebody": a["hidden"] = True
        rows.append(a)
    if not rows: rows, things = [{"name": things[0], "look": things[0]}], things[1:]
    return {"cast": rows, "things": [{"name": k, "look": k} for k in things], "acts": acts}


def hero(self):
    """Whoever or whatever this story keeps coming back to."""
    count = {}
    for row in self.refs:
        for k in {k for ks in row.values() for k in ks}: count[k] = count.get(k, 0) + 1
    k = max(count, key=count.get, default=None); return k if k and count[k] > 1 and not re.search(r" \d$", k) else None


Story.hero = hero


def last_with(self, i): return next((k for j in range(i, -1, -1) for ks in reversed(list(self.refs[j].values())) for k in reversed(ks) if k in self.cast and k != "I" and self.cast[k]["look"] in PEOPLE and not re.search(r" \d$", k) and k != "somebody"), None)


Story.last_with = last_with


# --- what a director sent, or what was read above, made into the engine's own record

def calmed(text, skies):
    """A storm that passes was there first, and what comes after it is what we end on."""
    if not re.search(r"\b(?:storm|rain|clouds?|thunder)\w* (?:had |has |finally |at last |slowly )*(?:pass|clear|stopp|end|di(?:ed|es)|lift|broke|was over|was gone|blew)", text, re.I): return skies
    late = [q for q in skies if q.get("what") != "storm"]; return [{"what": "storm"}, *late] if late else [{"what": "storm"}, {"what": "day"}]


def stage(text, shot, given, st=None, i=0):
    """The record for the engine, or a sentence saying what is wrong. Small slips are put right; what the words do not say is sent back."""
    if not isinstance(given, dict): return None, f"{shot} needs \"life\", with what it shows"
    bad = []; last = [-1]
    def look(q, where, must=False):
        v = str(q.get("look") or "").lower().strip(); v = CREATURES.get(v) or KIN.get(v) or (v if v in LOOKS else OBJECTS.get(v)) or v; v = "woman" if v == "child" else v
        if v in JOBS and v not in LOOKS: q.setdefault("wears", JOBS[v]); v = "man"
        if v in LOOKS: return own if v in THINGS and (own := str(q.get("name") or "").lower().strip()) in THINGS else v   # a violin is a violin, whatever was picked for it
        if must or v: bad.append(f"{shot}: there is no paper figure \"{q.get('look')}\" for {where}")
        return None
    def label(q, must=False):
        v = str(q.get("label") or "").strip(" .,;:!?\"“”")
        if not v: bad.append(f"{shot} needs a label from this scene's words in every row") if must else None; return None
        if at(text, v) < 0 and v != "Me": bad.append(f"{shot}: \"{v}\" is not said in this scene"); return None
        if len(v) > 40 or len(v.split()) > 7: bad.append(f"{shot}: \"{v}\" is too long for a card"); return None
        return cased(v)
    def cue(q, key="cue", order=True):
        v = str(q.get(key) or "").strip(" .,;:!?\"“”"); p = at(text, v)
        if p < 0 or order and p < last[0]: return {}
        if order: last[0] = p
        return {key: " ".join(text[p:p + len(v)].split()[:5])}
    def somebody(q, where="who"):
        q = dict(q) if isinstance(q, dict) else {"name": q} if isinstance(q, str) else {}; name = str(q.get("name") or q.get("look") or "").strip()[:40]; known = st.known(name) if st and name else None
        if known: k = st.look_of(known, i); q = {"look": k["look"], "wears": q.get("wears") or k.get("wears"), "seed": k["seed"], "name": name}; v = q["look"]
        else:
            v = look(q, where, True)
            if v and st and name and v in LIVING: st.person(name.lower() if name != "I" else "I", v, q.get("wears") if q.get("wears") in WEARS else None); q["seed"] = st.cast[name.lower() if name != "I" else "I"]["seed"]
        if name and st and set(name.lower().split()) & st.full and v in PEOPLE: bad.append(f"{shot}: {name} is a real person and is never played by a paper figure")
        if q.get("wears") == "worker" and st and st.ordinary and not any(JOBS.get(w) == "worker" for w in re.findall(r"[a-z]+", f"{st.script} {name}".lower())): q.pop("wears")   # not everybody who works wears a helmet
        return {k: x for k, x in {"name": name or v, "look": v, "wears": q.get("wears") if q.get("wears") in WEARS and v in PEOPLE else None, "seed": q.get("seed")}.items() if x is not None}
    def name_card(q):
        """A card says who somebody is, not what they do."""
        if not q.get("label"): return {}
        v = str(q["label"]).strip(" .,;:!?\"“”"); own = set(re.findall(r"\w+", str(q.get("name") or "").lower())); said = re.findall(r"\w+", v); known = own & {w.lower() for w in said} or any(w.lower() in KIN or w.lower() in JOBS or w.lower() in CREATURES or w[:1].isupper() and w.lower() in (st.folk if st else ()) for w in said)
        return {"label": x} if known and at(text, v) >= 0 and not re.match(r"(?:in|on|at|with|asleep|awake|who|that|from)\b", v, re.I) and len(said) <= 5 and (x := label(q)) else {}
    young = lambda q: {"young": True} if q.get("young") and q.get("look") in ANIMALS or q.get("look") in ANIMALS and re.search(r"\b(?:chick|cub|pup|puppy|kitten|baby|young|calf|foal|lamb|duckling|little one|hatchling)\b", f"{q.get('name')}", re.I) else {}
    rows = lambda key, most, least=1: ([q for q in given.get(key) or [] if isinstance(q, dict)][:most] if len([q for q in given.get(key) or [] if isinstance(q, dict)]) >= least else bad.append(f"{shot} needs {least} to {most} {key}") or [])
    made = {}
    if shot == "play":
        cast = [{**(c := somebody(q, "the cast")), **young({**q, "look": c.get("look")}), **name_card(q), **({"hidden": True, **({"cue": str(q["cue"])} if at(text, q.get("cue")) >= 0 else {})} if q.get("hidden") and not any(isinstance(a, dict) and a.get("who") in (q.get("name"), q.get("look")) and a.get("do") in ("sleep", "lie") for a in given.get("acts") or []) else {})} for q in rows("cast", 5)]; things = [{"name": str(q.get("name") or v)[:40], "look": v} for q in [q for q in given.get("things") or [] if isinstance(q, dict)][:4] if not (str(q.get("look")).lower() == "cloud" and str(q.get("name")).lower() in ("rain", "storm", "snow", "wind", "fog", "thunder", "weather", "mist")) and (v := look(q, "its things", True))]; names = {q["name"].lower(): q for q in [*cast, *things]}; acts = []
        by = lambda v: None if not v else str(v).lower() if str(v).lower() in names else next((n for n, q in names.items() if q["look"] == str(v).lower()), None)   # a name first: "man" is the one called so, not the first man there
        air = {"rain", "storm", "snow", "wind", "fog", "thunder", "weather", "mist"}; sky = lambda a: str(a.get("who")).lower() in air and str(a.get("who")).lower() not in names   # weather falls by itself, it is nobody's part
        for a in rows("acts", 6):
            if sky(a): continue
            who, to = by(a.get("who")), by(a.get("to"))
            if not who or a.get("do") not in DOES: bad.append(f"play: {a.get('who')!r} is not in its cast" if not who else f"play: nobody can {a.get('do')!r}"); continue
            says = str(a.get("says") or "").strip(" \"“”"); says = says.rstrip(",;:") if says and len(says) <= 70 and at(text, says) >= 0 else None; held = str(a.get("with")).lower(); held = held if held in INHAND else OBJECTS.get(held, a.get("with")); do = a["do"]
            if names[who]["look"] in LIVING and do in ("shrink", "grow", "burn", "set"): a = {**a, "do": {"shrink": "sulk", "grow": "look_up", "burn": "tremble", "set": "lie"}[do] if names[who]["look"] in PEOPLE else {"shrink": "lie", "grow": "look_up", "burn": "tremble", "set": "lie"}[do]}
            if held in THINGS and names[who]["look"] in ANIMALS:   # no paw holds an egg: it lies beside them
                if not any(q["look"] == held for q in things) and len(things) < 4: things.append({"name": held, "look": held}); names.setdefault(held, things[-1])
                minds = {"minds": held} if do in ("wait", "sit", "sleep", "lie", "crouch", "look_down", "tremble", "listen", "enter", "carry") else {}; held = None
            else: minds = {}
            if do == "drive" and names[who]["look"] in PEOPLE: ride = next((q["name"] for q in things if q["look"] in BY), None); a = {**a, "do": "ride" if ride else "walk"}; to = ride.lower() if ride else to
            acts.append({"who": names[who]["name"], "do": a["do"], **minds, **({"to": names[to]["name"]} if to and to != who else {}), **({"with": held} if held in INHAND else {}), **({"says": says} if says else {}), **({"mood": a["mood"]} if a.get("mood") in ("calm", "happy", "sad", "wonder", "shut") else {}), **cue(a)})
        for a in list(acts):   # what needs another has another
            if a["do"] in ("give", "hug", "hands", "pet", "follow", "chase") and "to" not in a: a["do"] = {"give": "carry", "hug": "smile", "hands": "smile", "pet": "work", "follow": "walk", "chase": "run"}[a["do"]]
            if a["do"] in ("hug", "hands", "talk", "pet", "give") and "to" in a and next((q["look"] for q in things if q["name"] == a["to"]), None): a["do"] = "work" if a["do"] == "pet" else "reach"   # a window is not hugged
            if a["do"] == "smile" and a.get("with"): a["do"] = "carry"
            if a["do"] == "give" and "with" not in a: a["with"] = "gift"
        hidden = [q for q in cast if q.get("hidden") and "cue" not in q]
        for q in hidden: c = next((a["cue"] for a in acts if a["who"] == q["name"] and "cue" in a), None); q.update({"cue": c} if c else {})
        if not acts and not bad: bad.append("play needs acts")
        hands = {a["with"] for a in acts if a.get("with") and a["do"] != "take"}; things = [q for q in things if not (q["look"] in hands and not any(a.get("to") == q["name"] and a.get("with") != q["look"] or a["who"] == q["name"] and a["do"] in ("break", "vanish", "fall", "burn", "open") for a in acts))]; gone = {q["name"] for q in [*cast, *things]}; acts = [a for a in acts if a["who"] in gone]; acts = [{k: v for k, v in a.items() if k != "to" or v in gone} for a in acts]   # what is in a hand is not also on a table
        made = {"cast": cast, "things": things, "acts": acts}; bad.append("play needs acts by somebody who is there") if not acts and not bad else None
    elif shot == "journey": made = {"who": somebody(given.get("who")), "by": given.get("by") if given.get("by") in BY else "walk", "stops": [{**({"label": v} if (v := label(q, True)) else {}), **({"look": v} if (v := look(q, "a stop")) else {}), **cue(q)} for q in rows("stops", 6)]}
    elif shot == "together": made = {"people": [{**{k: v for k, v in somebody(q, "its people").items() if k != "name"}, **name_card(q), **cue(q)} for q in rows("people", 8, 2)], **({"do": given["do"]} if given.get("do") in ("cheer", "hands", "dance", "wave", "pray", "mourn", "sit", "gather") else {}), **cue(given, "end_cue", False)}; m = given.get("middle"); made.update({"middle": {"look": v}} if isinstance(m, dict) and (v := look(m, "the middle")) else {})
    elif shot == "changed":
        for k in ("then", "now"): q = given.get(k) if isinstance(given.get(k), dict) else {}; made[k] = {"label": label(q, True), "things": [v for x in (q.get("things") or [])[:4] if (v := look({"look": x if isinstance(x, str) else (x or {}).get("look")}, k))]}
        made.update(cue(given)); bad.append("changed needs a cue: the words on which it turns") if "cue" not in made else None
        if not bad and not (made["then"]["things"] and made["now"]["things"]): bad.append("changed needs things that stood there, then and now")
    elif shot == "thoughts":
        made = {"who": somebody(given.get("who")), "mind": given.get("mind") if given.get("mind") in ("dream", "memory", "wish", "fear") else "memory", "things": [{**({"look": v} if (v := look(q, "a thought")) else {}), **({"label": v} if (v := label(q)) else {}), **cue(q)} for q in rows("things", 4)]}
        if any("look" not in q and "label" not in q for q in made["things"]): bad.append("thoughts needs a look or a label for each")
    elif shot == "climb": made = {"who": somebody(given.get("who")), "steps": [{**({"label": v} if (v := label(q, True)) else {}), **cue(q)} for q in rows("steps", 5, 2)], **cue(given, "fall_cue")}
    elif shot == "heavens":
        made = {"skies": [{"what": q["what"], **({"label": v} if (v := label(q)) else {}), **cue(q)} for q in calmed(text, rows("skies", 5)) if q.get("what") in SKIES], "who": [{k: v for k, v in somebody(q, "who").items() if k != "name"} for q in (given.get("who") if isinstance(given.get("who"), list) else [])[:4]]}; bad.append(f"heavens needs skies: {', '.join(SKIES)}") if not made["skies"] else None
    elif shot == "grow": made = {"what": given.get("what") if given.get("what") in ("tree", "flower", "life", "her life") else "tree", "stages": [{**({"label": v} if (v := label(q, True)) else {}), **cue(q)} for q in rows("stages", 5, 2)]}
    elif shot == "rooms": made = {"rooms": [{**({"label": v} if (v := label(q, True)) else {}), **({"look": v} if (v := look(q, "a room")) else {}), **({"do": q["do"]} if q.get("do") in DOES else {}), **cue(q)} for q in rows("rooms", 6, 2)]}
    elif shot == "unlock":
        q = given.get("inside") if isinstance(given.get("inside"), dict) else {}; made = {"what": given.get("what") if given.get("what") in OPENS else OBJECTS.get(str(given.get("what")).lower(), "chest"), "inside": {"label": label(q, True), **({"look": v, **({"seed": q["seed"]} if isinstance(q.get("seed"), int) else {})} if (v := look(q, "inside")) else {})}, **cue(given)}; made["what"] = made["what"] if made["what"] in OPENS else "chest"
        if "cue" not in made: bad.append("unlock needs a cue: the words on which it opens")
    elif shot == "zoom": made = {"levels": [{**({"label": v} if (v := label(q, True)) else {}), **({"look": v} if (v := look(q, "a level")) else {}), **cue(q)} for q in rows("levels", 5, 2)]}
    elif shot == "small":
        q = given.get("against") if isinstance(given.get("against"), dict) else {}; made = {"who": somebody(given.get("who")), "against": {"label": label(q, True), "look": "wave" if q.get("look") == "wave" else look(q, "against", True)}, **cue(given)}
    elif shot == "threads":
        lives = [{"label": v} for q in rows("lives", 4, 2) if (v := cased(str(q.get("label") or ""))[:40])]; names = {q["label"].lower(): q["label"] for q in lives}; made = {"lives": lives, "events": [{"what": q["what"] if q.get("what") in ("meet", "part", "cross", "knot", "end") else "meet", **({"label": v} if (v := label(q, True)) else {}), **({"who": w} if (w := [names[str(x).lower()] for x in q.get("who") or [] if str(x).lower() in names]) else {}), **cue(q)} for q in rows("events", 5)]}
    elif shot == "album": made = {"photos": [{"look": look(q, "a photograph", True), "with": [v for x in (q.get("with") or [])[:2] if (v := look({"look": x}, "a photograph"))], **({"label": v} if (v := label(q)) else {}), **({"wears": q["wears"]} if q.get("wears") in WEARS else {}), **({"seed": q["seed"]} if isinstance(q.get("seed"), int) else {}), **({"missing": True} if q.get("missing") and not (st and st.ordinary and not re.search(r"\b(?:nobody|no one|never|missing|lost|unknown|gone|torn|without)\b", text, re.I)) else {}), **cue(q)} for q in rows("photos", 6)]}
    elif shot == "letter":
        for q in rows("lines", 5):
            v = str(q.get("text") or "").strip(" \"“”").rstrip(",;:")
            if at(text, v) < 0 or not v or len(v) > 110: bad.append(f"letter: \"{v[:50]}\" is not what this scene says was written"); continue
            made.setdefault("lines", []).append({"text": cased(v) if not v[:1].isupper() else v, **cue({"cue": " ".join(v.split()[:3])})})
        if at(text, given.get("sign")) >= 0: made["sign"] = cased(given["sign"])
    return (None, bad[0]) if bad else (made, None)


def known(self, name):
    """Which of the people already met is meant."""
    low = name.lower(); low = "I" if low in ("i", "me", "narrator", "the narrator") else re.sub(r"^(?:my|the|a|an|his|her|our) ", "", low); return low if low in self.cast else next((k for k in self.cast if k.split()[-1] == low.split()[-1:][0]), None) if low.split() else None


Story.known = known


BREAKS = re.compile(r"\W+(?:(?:had|has|suddenly|finally|then|slowly|at last)\s+)*(crack(?:s|ed)|breaks?|broke|shatter(?:s|ed)|burst|splits?|snap(?:s|ped)|hatch(?:es|ed))\b(?! by\b)", re.I)
WAKES = {"enter", "leave", "walk", "run", "talk", "smile", "wave", "hug", "jump", "stand", "look_up", "sit", "eat", "laugh", "cry", "dance", "cheer", "give", "take", "read", "work", "play", "follow", "chase", "ride", "kneel", "reach", "carry"}
GROWN = re.compile(r"\b(?:grew up|(?:was|is|had) grown(?: up)?|all grown up|became a (?:man|woman))\b", re.I); LONG = re.compile(r"\b(?:ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|seventy|many|1\d|[2-7]\d)(?:[- ]\w+)? years (?:later|after|passed|went by)|\bdecades? (?:later|passed)|\ball those years\b", re.I)


def carry_on(made, beats, texts, i, text):
    """What was so at the end of the last scene is still so: who slept sleeps on, who grew up is grown, and what the words break is broken."""
    cast = made.get("cast") or made.get("people") or []; before = " ".join(texts[:i + 1])
    if GROWN.search(before) and not re.search(r"\bI grew up\b", before):
        for q in cast: q["look"] = {"boy": "man", "girl": "woman"}.get(q.get("look"), q.get("look")) if not re.search(r"\b(?:(?:little|small|young|new|another|a) (?:boy|girl)|son|daughter|child|children|kids?)\b", text, re.I) else q.get("look")
    for q in cast:
        if q.get("look") in ("boy", "girl") and LONG.search(text) and "name" in q and any(x.get("name") == q["name"] for b in beats if b.get("shot") == "play" for x in b["play"]["cast"]) or q.get("name") and any(b.get("shot") == "play" and any(x["name"] == q["name"] and x["look"] == {"boy": "man", "girl": "woman"}.get(q["look"]) for x in b["play"]["cast"]) for b in beats): q["look"] = {"boy": "man", "girl": "woman"}.get(q["look"], q["look"])
        if q.get("name") and re.search(rf"\b{re.escape(q['name'])}\b[^.!?]{{0,24}}\b(?:grew|grown|became|was getting) (?:very )?old\b(?! enough)", before, re.I): q["look"] = {"man": "old man", "woman": "old woman"}.get(q["look"], q["look"])
    for q in [*cast, *([made["who"]] if isinstance(made.get("who"), dict) else [])]:   # one's clothes are one's own from scene to scene
        worn = [x.get("wears") for b in beats if b.get("shot") == "play" for x in b["play"]["cast"] if x["name"] == q.get("name")]
        if worn and "wears" not in q and worn[-1] and q["look"] in PEOPLE: q["wears"] = worn[-1]
    if "acts" not in made: return
    alone = [a for a in made["acts"] if a["who"] in {q["name"] for q in cast} or a["do"] in ALONE | {"enter", "leave", "drive", "ride", "fly", "walk", "run", "jump", "swim", "follow"}]; made["acts"] = alone or made["acts"]   # a rope does not sit
    for a in made["acts"]:
        if a["do"] == "lie" and re.search(r"\basleep\b|\bsle(?:pt|eps?)\b", text, re.I): a["do"] = "sleep"
    acted = {str(a.get(k)) for a in made["acts"] for k in ("who", "to", "minds")}; made["things"] = [q for q in made["things"] if q["look"] not in INHAND or q["name"] in acted or any(re.search(rf"\b{re.escape(w)}", text, re.I) for w in (q["look"], q["name"])) or re.search(r"\b(?:it|them|they|this|that)\b", text, re.I)]   # what nobody speaks of or touches is not lying about
    last = beats[-1] if beats and beats[-1].get("shot") == "play" else None
    if last and not re.search(r"\b(?:woke|wakes?|awoke|got up|sat up|later|next (?:day|morning|week|month|year))\b", text, re.I):
        for q in cast:
            did = [a["do"] for a in last["play"]["acts"] if a["who"] == q["name"]]; now = [a["do"] for a in made["acts"] if a["who"] == q["name"]]
            was = did[-1] if did and did[-1] in ("sleep", "lie") else next((x.get("was") for x in last["play"]["cast"] if x["name"] == q["name"]), None) if not did else None
            if was and not (now and now[0] in WAKES): q["was"] = was
    for q in made["things"]:
        m = re.search(rf"\b{re.escape(q['name'])}(?={BREAKS.pattern})", text, re.I) or re.search(rf"\b{re.escape(q['look'])}(?={BREAKS.pattern})", text, re.I)
        if m and not any(a["do"] == "break" for a in made["acts"]):
            made["acts"] = [a for a in made["acts"] if a["who"] != q["name"]]; act = {"who": q["name"], "do": "break", "cue": BREAKS.match(text, m.end()).group(1)}; made["acts"].append(act); made["acts"].sort(key=lambda a: at(text, a["cue"]) if a.get("cue") else -1)
    span = next((q["name"] for q in made["things"] if q["look"] == "bridge"), None)
    if span and re.search(r"\bcross\w*|\b(?:over|across) (?:it|the|that|this)\b|\bcarr(?:y|ies|ied)\b", text, re.I):
        for a in made["acts"]:
            if a["do"] in ("walk", "run", "enter", "leave", "wait") and any(a["who"] == q["name"] for q in cast) and ("to" not in a or a["to"] == span): a.update({"do": "run" if a["do"] == "run" else "walk", "to": span})


def aboard(ground, made):
    """On board a ship one does not see the ship: when something happens to it, it is seen from outside, and alone."""
    if ground == "undersea" and not re.search(r"wreck|sank|sunk|sink", " ".join(str(a.get("cue")) for a in made["acts"]), re.I) and any(q["look"] not in ("boat", "ship") for q in made["cast"]): made["things"] = [q for q in made["things"] if q["look"] not in ("boat", "ship")]; [a.pop("to") for a in made["acts"] if a.get("to") and a["to"] not in {q["name"] for q in [*made["cast"], *made["things"]]}]
    if ground != "deck" or not made.get("things"): return ground
    ship = [q["name"] for q in made["things"] if q["look"] in ("boat", "ship")]; does = [a for a in made["acts"] if a["who"] in ship]
    if does: made["cast"] = [q for q in made["things"] if q["name"] in ship]; made["things"] = []; made["acts"] = does; return "sea"
    made["things"] = [q for q in made["things"] if q["name"] not in ship]; [a.pop("to") for a in made["acts"] if a.get("to") in ship]; return ground


def stays_broken(made, beats, text):
    """What has been broken in an earlier scene is not whole again, unless these words speak of it."""
    lost = {q["look"] for b in beats if b.get("shot") == "play" for a in b["play"]["acts"] if a["do"] in ("break", "burn", "vanish") for q in b["play"]["things"] if q["name"] == a["who"] and a["do"] != "vanish" or q["name"] == a.get("to") and a["do"] in ("break", "burn")}
    gone = {q["name"] for q in made["things"] if q["look"] in lost and not re.search(rf"\b(?:{re.escape(q['look'])}|{re.escape(q['name'])})", text, re.I)}
    if gone and not any(a["who"] in gone for a in made["acts"]): made["things"] = [q for q in made["things"] if q["name"] not in gone]; [a.pop(k) for a in made["acts"] for k in ("to", "minds") if a.get(k) in gone]


def dry(ground, made, text):
    """Nobody stands on the open sea: they are on a deck, or on the shore, unless they swim, sail or drown in it."""
    who = [q["look"] for q in [*(made.get("cast") or []), *(made.get("people") or []), *([made["who"]] if isinstance(made.get("who"), dict) else made.get("who") or [])] if q.get("look") in LIVING and q["look"] not in FISH and q["look"] not in BIRDS]
    if ground in ("harbor", "marina", "beach") and made.get("by") in ("boat", "ship"): return "sea"
    if ground in ("sea", "deck") and who and not made.get("by") and not any(a.get("do") in ("ride", "drive") for a in made.get("acts") or []) and re.search(r"\b(?:into|under|in) the (?:\w+ )?(?:sea|water|waves|ocean|deep)\b|\b(?:dived?|sank|sinking|drown\w*|swam|swims?|swimming)\b", text, re.I): return "undersea"
    if "skies" in made and ground not in ("sea", "deck", "harbor", "beach") and re.search(r"\b(?:sea|ocean|waves)\b", text, re.I): return "sea"
    if ground != "sea" or not who or any(a.get("do") in ("swim", "ride", "drive", "fall") for a in made.get("acts") or []) or made.get("by") in ("boat", "ship"): return ground
    if re.search(r"\b(?:aboard|on board|on deck|on (?:the|his|her|their|a) (?:\w+ )?(?:ship|boat|deck|raft))\b", text, re.I): return "deck"
    return "deck" if re.search(r"\b(?:ships?|boats?|sail\w*|aboard|deck|mast|crew|captain|sailors?|on board|net|nets|waves?)\b", text, re.I) and not re.search(r"\b(?:shore|beach|waited|watched)\b", text, re.I) else "beach"


def open_air(ground): return ground if ground in OUTDOORS else "hills"


def setting(text, ground):
    """The hour and the weather these words tell of; the engine only needs to be told that they do."""
    found = {k: next((v for v, w in words.items() if re.search(rf"\b(?:{w})\b", text, re.I)), None) for k, words in number_stage.SAID.items()}; found = {k: v for k, v in found.items() if v}
    if ground not in OUTDOORS: found.pop("weather", None)
    return number_stage.setting(text, found)


MOOD = {"sad": "cold", "happy": "warm", "wonder": "tense", "calm": "calm"}


def scene_of(st, i, n):
    """The nth way of showing scene i (from 1) with paper figures, as the director would have written it."""
    story = getattr(st.look, "story", None)
    if story is None: return None
    ways = []; plain = not story.ordinary
    if plain and (VIOLENT.search(story.texts[i - 1]) or story.dies(i - 1) is not None): return None   # a report shows the record of it
    for shot, given in scenes(story, i - 1):
        if plain and shot == "play" and not (any(q["keys"] or q["got"] for q in story.deeds(i - 1)) and given["acts"][0]["who"] in story.cast): continue   # in a report they only stand in when the words say what somebody does
        if shot in [q for q, _ in ways]: continue
        record, wrong = stage(story.texts[i - 1], shot, given, story, i - 1)
        if record and not wrong: ways.append((shot, given))
    if n >= len(ways): return None
    shot, given = ways[n]; ground = story.ground(i - 1)
    return {"n": i, "changes": story.texts[i - 1][:150], "shot": shot, "mood": MOOD[story.mood(i - 1)], "cast": [], "act": [], "life": given, **({"ground": ground} if shot not in FLAT else {}), **({"setting": s} if shot not in FLAT and (s := setting(story.texts[i - 1], ground)) else {})}


WAYS = [lambda st, i, text, n=n: scene_of(st, i, n) for n in range(4)]


IDLE = {"wait", "think", "look_up", "look_down", "listen", "wonder", "sit", "smile", "sulk", "talk", "shrug", "tremble"}


def doubts(story, beats):
    """What a careful reader would ask the director to look at again, scene by scene. None of it is wrong enough to stop a film."""
    out, last = {}, None; say = lambda i, w: out.setdefault(i, []).append(w)
    for i, b in enumerate(beats, 1):
        shot = b["shot"]; made = b.get(shot) or {}; text = b["narration"]
        if shot not in SHOTS: last = None; continue
        rows = [*(made.get("cast") or []), *(made.get("people") or []), *([made["who"]] if isinstance(made.get("who"), dict) else [])]; there = {story.known(str(q.get("name") or "")) or str(q.get("name") or "").lower() for q in rows}; looks = [q.get("look") for q in rows]
        if shot == "play" and story.dies(i - 1) is None:
            refs = story.refs[i - 1]; doing = [k for q in story.deeds(i - 1) for k in q["keys"] if k in story.cast and q["low"] != "no"]
            lost = [k for k in dict.fromkeys(re.sub(r" \d$", "", k) for k in doing) if not any(k in t or t in k for t in there if t) and not story.cast.get(k, {}).get("look") in looks and k not in ("nobody", "I")]
            if lost and not made["cast"][0].get("hidden"): say(i, f"{' and '.join(lost[:2])} does something here and is not on the stage")
            named = [re.sub(r" \d$", "", k) for t, ks in refs.items() if story.docs[i - 1][t].dep_ in ("dobj", "conj", "attr") and story.docs[i - 1][t].pos_ == "NOUN" for k in ks if k in story.cast]; few = [k for k in dict.fromkeys(named) if k not in lost and not any(k in t or t in k for t in there if t) and sum(story.cast.get(k, story.cast.get(k + " 1", {})).get("look") == v for v in looks) < 1 and k != "nobody"]
            if few: say(i, f"the words also bring {' and '.join(few[:2])}; are they there?")
            acts = made["acts"]; verbs = [q["low"] for q in story.deeds(i - 1) if q["do"] not in IDLE | {"look", "sleep", "hands"} and q["low"] != "no" and any(k in story.cast for k in q["keys"])]
            if verbs and all(a["do"] in IDLE for a in acts): say(i, f"the words tell of a deed ({', '.join(dict.fromkeys(verbs))}) and everybody only stands there; show it done")
            now = (b.get("ground"), tuple(sorted(filter(None, looks))), tuple(a["do"] for a in acts))
            if last and now[1] == last[1] and now[0] == last[0] and set(now[2]) & set(last[2]): say(i, "it looks like the scene before it; show another side of it: a thing, a nearer deed, another place that is true to the words")
            last = now
        else: last = None
        if shot == "heavens" and not any(p.search(text) for _, p in SKY) and not re.search(r"\bsky|\bsun\b|weather|clouds?|wind", text, re.I) and story.dies(i - 1) is None: say(i, "nothing in these words is about the sky; show who or what they are about")
        if shot == "changed" and (made["then"]["things"] == made["now"]["things"] or set(made["now"]["things"]) <= set(LIVING) and set(made["then"]["things"]) <= set(LIVING)): say(i, "changed is for a place that became another place")
    return out


def direction():
    return STORY % (", ".join(sorted(PLACES | OUTDOORS | {"home", "hospital", "office", "subway", "airport", "bank", "prison", "lab", "newsroom"})), BRIEF, number_stage.BRIEF[:number_stage.BRIEF.index("MORE PLACES")].strip())


def scenes_told(story):
    """All that a director of a tale is given: who is in it, what each scene says, and what the words leave open."""
    out = [told(story) + "SCENES"]
    for i, text in enumerate(story.texts, 1):
        out.append(f'{i}. "{text}"'); there = list(dict.fromkeys(re.sub(r" \d$", "", k) for t, ks in sorted(story.refs[i - 1].items()) if story.docs[i - 1][t].pos_ == "PRON" for k in ks if k in story.cast))
        if there: out.append(f"   HE, SHE, IT, THEY: {', '.join(there)}, unless the sense is another")
        if story.dies(i - 1) is not None: out.append("   A DEATH: only heavens, album, letter, threads or rooms")
        if said := number_stage.said(text): out.append("   AMOUNTS: " + "; ".join(said))
    return "\n".join(out)


def told(story):
    """What the director is told of an ordinary story, so that everybody looks the same all the way through."""
    if not story.ordinary: return ""
    who = [f"{k}: {a['look']}" + (f" ({a['wears']})" if a.get("wears") else "") for k, a in story.cast.items() if not re.search(r" \d$", k)][:12]
    return "THIS IS A STORY.\n" + (f"ITS PEOPLE: {'; '.join(who)}" + ("; I is a child until the story says years have gone by" if any(story.ages) else "") + "\n" if who else "") + "\n"
