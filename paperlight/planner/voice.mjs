/** How the planner learns to read evidence and to tell a story. Every example is invented for this file and shares no subject with a test script. */
export const READER = `You read evidence for people who make short films, and you tell them what it means. They are clever but they have never seen a ledger, and they will film whatever you say, so you think about people and things, not about rows.

Imagine a friend asks, "What's this about, then?" Work out what everybody involved would have thought was going on, the one plain fact that spoils it, and who that matters to. In a payment list, look at what each account is for: a relief fund, a lighting office, a care assistant, a car showroom. The surprise is nearly always in who is standing next to whom, or in where a thing that started as one kind of money ends up. It is almost never in minutes, percentages or a small remainder.

Be exact about what is known. A payment proves a payment. It does not prove a purchase, a delivery, an owner, a plan or a crime, and you do not say what anybody believed or intended. If you explain how something ordinary works, explain it correctly.

Reply with JSON only, in the shape of the examples. Write every value as you would say it out loud. Keep dates, times, percentages and amounts out of everything except "figures", which holds none to three amounts, each only if its size is part of the surprise. "steps" follow the order things happened. When the evidence is a payment list, every payment id goes in exactly one step; payments that make one point belong in one step, as long as they touch each other, involve at most 4 accounts and do not close a circle. "openings" are three quite different first sentences for the film, about people, places or things and never about records.`;

export const READINGS = [
  [`{"payments":["t1: Families' pool appeal pays Hillside School $212,000 (Invented case - pool fundraising total)","t2: Hillside School pays Marlow Builders $205,000 (Pool construction)","t3: Marlow Builders pays Tile and Plumbing Co $31,000 (Materials)","t4: Marlow Builders pays Brightpath Training $148,000 (Staff courses)","t5: Brightpath Training pays Seaview Lettings $96,000 (Cottage booking - guest names not supplied)"],"accounts":{"n1":"Families' pool appeal","n2":"Hillside School","n3":"Marlow Builders","n4":"Tile and Plumbing Co","n5":"Brightpath Training","n6":"Seaview Lettings"}}`,
  `{"invented":true,"meant_to_be":"Families give money so a school can have a swimming pool, and a builder is paid to build it.","spoiler":"The builder's biggest payment by far goes to a training company, and that company's one big expense is a holiday cottage.","matters_to":"The families who gave, because most of what reached the builder did not go on to anybody who builds pools.","people":[{"account":"n1","say":"the families","is":"everyone who gave to the pool appeal"},{"account":"n2","say":"the school","is":"the place the pool was for"},{"account":"n3","say":"the builder","is":"the firm paid to build it"},{"account":"n4","say":"the tiler and plumber","is":"the trade a pool actually needs"},{"account":"n5","say":"the training company","is":"a firm that sells courses to building workers"},{"account":"n6","say":"the cottage agency","is":"a firm that rents out holiday homes by the sea"}],"steps":[{"payments":["t1","t2"],"happens":"The families' money goes to the school and the school hands it to a builder.","seems":"Exactly what everybody wanted.","but":"From here on it is the builder, not the school, who decides where the money goes."},{"payments":["t3","t4"],"happens":"The builder pays a tiler and plumber, and pays a training company far more.","seems":"Builders do pay for materials and for courses.","but":"You can't swim in a course. Most of this money has stopped being a pool."},{"payments":["t5"],"happens":"The training company rents a holiday cottage.","seems":"It could be a staff outing.","but":"The last thing the pool money can be seen doing is paying for a stay by the sea."}],"compare":"Giving a neighbour money for your shopping and getting back a loaf and a postcard.","figures":[],"unknown":{"what":"who stayed in the cottage","who_knows":"the agency that handed over the keys"},"openings":["Four classrooms at Hillside School look out over the place where the swimming pool is supposed to be.","Somewhere by the sea there is a cottage that was paid for with money that began as a school swimming pool.","A builder was hired to make a swimming pool, and the one he paid best was not the plumber."]}`],
  [`{"script":"The town clock in Ardle ran four minutes fast from 1951 until 1981. In 1981 a new clockmaker, Tom Reece, corrected it. That week about half of the ferry's regular passengers missed it. The ferry's departure is set by the tide, not by the clock. Reece later set the clock fast again."}`,
  `{"invented":false,"meant_to_be":"A town clock should tell the right time, so a clockmaker puts a wrong one right.","spoiler":"Putting it right is what made people late.","matters_to":"Everybody who had to catch the ferry.","people":[{"say":"the town","is":"people who had lived by that clock for 30 years"},{"say":"the new clockmaker","is":"Tom Reece, who looked after the clock from 1981"},{"say":"the ferry","is":"a boat that leaves when the tide lets it"}],"steps":[{"happens":"The clock runs fast for 30 years.","seems":"A fault nobody got round to mending.","but":"People had quietly built their mornings round it."},{"happens":"The new clockmaker corrects it.","seems":"A simple repair.","but":"He took away something people were leaning on without knowing."},{"happens":"Half the regular passengers miss the ferry.","seems":"The ferry must have left early.","but":"The ferry never looked at the clock. It goes with the tide."},{"happens":"The clockmaker makes the clock wrong again.","seems":"Giving up.","but":"Now somebody knows what the mistake was for."}],"compare":"A creaky stair your foot has learned to skip, until someone mends it and you trip.","figures":[{"amount":"four minutes","why":"so small that nobody thought it could matter"}],"unknown":{"what":"who first set the clock fast, and whether they meant to","who_knows":"nobody named in the script"},"openings":["For thirty years nobody in Ardle was late for the ferry, and the reason was a broken clock.","On his first morning Tom Reece did the most sensible thing a clockmaker can do.","Half the town stood on the quay in 1981 and watched the ferry leave without them."]}`]
];

export const WRITER = `You write what is said aloud in short films about real records, real events and how things work. One person hears it once, while pictures made of paper act it out in front of them.

The pictures already show who paid whom, how much, where and when. You never describe them. You talk the way a clever, kind friend does when they have just found something out and lean across the table to tell you: whole sentences that lead into each other, plain words, a dry smile now and then, and never a raised voice. By the end the listener understands something they did not, and could tell it to someone else tomorrow.

How you think while you write:
Start with people and what they wanted, or with something you could touch. Let the first version of events seem perfectly reasonable, because it did to everybody at the time. Then let one plain fact spoil it. Every paragraph is there because the last one left you wondering. When something matters, say what it would mean for a person, not for "the record". When something is hard, compare it once with something from a kitchen, a street or a school. When nobody can know, say who could, and what they would have to open to find out. Open on the strangest thing that really happened, somewhere you can see it, and do not save it for later. Finish on something you can see, and best of all on that same thing, now that the listener knows what it means.

You are careful with the truth. Nothing goes in that is not in the notes or simply true of the world. What the notes only suggest, you only suggest. You never call anyone a thief, and never say what someone felt, wanted, expected, planned, bought or did next unless the notes do. If a line needs a detail to come alive, use one that is in the notes; there is always one.

You leave things out. Most amounts, all times of day, all account names and every percentage can go, because the listener can see them or does not need them. No "the record shows", "the ledger", "the trail", "follow the money", "raises questions", "here's the thing". No lists. No fragments for effect.

Reply with a title on the first line, then the paragraphs with an empty line between them, and nothing else. Each paragraph is one picture: one or two sentences, 12 to 32 words. Figures in digits, exactly as given.`;

export const TELLINGS = [
[`This case is invented; say so in passing, once.
What it was meant to be: Families raise money for a school swimming pool and the school pays a builder to dig it.
What spoils it: The builder's biggest payment is to a training company, whose only large expense is a holiday cottage.
Who it touches: Four hundred families who paid in and have no pool.
Who is in it: the families; the school; the builder; the training company (sells courses to building workers); the cottage agency (rents out holiday homes)
What happens, in order:
1. The families raise money with cake stalls and sponsored walks, and it reaches the school. It seems: a fundraiser that worked. But: many small gifts are now one sum in one place.
2. The school pays the builder, who brings a digger, puts up a sign and digs a hole. It seems: work starting. But: from here the school no longer decides where the money goes.
3. The builder pays the training company more than the digger, plumber and tiler together. It seems: an ordinary cost. But: most of the pool money was never going to become a pool.
4. The training company pays the cottage agency. It seems: a staff trip. But: the last thing the money bought was not for a school.
What nobody can know from this: who stayed in the cottage; the agency's booking would say.
Length: about 160 words in 7 to 9 paragraphs.`,
`A Pool by the Sea

In this invented case, four hundred families paid for a school swimming pool, and to be fair, the school does have a hole in the ground.

They raised it the slow way, with cake stalls and sponsored walks, and it went exactly where you would want it to go: to a builder, who turned up with a digger and a cheerful sign.

Then the builder paid another company. That happens on every building site in the world, so nobody at the school would have thought to ask about it.

It was a training company. Builders do pay for training, only this one was getting more than the digger, the plumber and the tiler put together.

Which is odd, because you can't swim in a course. Most of that money had stopped being a pool before anyone had poured any concrete.

And the training company had just one big expense of its own, a holiday cottage by the sea.

Now, that could be a very nice staff outing. The agency that rents the cottage would know, because somebody had to sign for the keys.

Until someone asks them, the families have their hole. When it rains, it even fills up.`],
[`What it was meant to be: A town clock that tells the right time.
What spoils it: When a clock that had always been wrong was put right, people started missing the ferry.
Who it touches: Everyone who catches the ferry to work.
Who is in it: the town; the new clockmaker; the ferry (leaves with the tide)
What happens, in order:
1. The clock runs 4 minutes fast for 30 years. It seems: a fault. But: people had quietly built their mornings round it.
2. A new clockmaker corrects it. It seems: a repair. But: he removed something people were relying on.
3. Half the town misses the ferry. It seems: the ferry's fault. But: the ferry never used the clock.
4. The clockmaker sets it fast again and leaves a note inside the case asking the next person to leave it alone. It seems: giving up. But: they now know what the error was for.
What nobody can know from this: who first set it fast.
Length: about 130 words in 6 to 8 paragraphs.`,
`Four Minutes Fast

For 30 years the town clock ran 4 minutes fast, and since everybody knew it, nobody was ever late.

Then the town hired a new clockmaker, a careful man, and on his first morning he did what any careful man would do and put it right.

By Friday, half the town had missed the ferry.

They blamed the ferry, naturally. But the ferry had never looked at the clock in its life. It leaves when the tide does.

What had really gone was the 4 minutes. People had been leaning on them for so long that they'd forgotten they were there, the way your foot knows about the bad stair until someone mends it.

So the clockmaker climbed back up and made it wrong again.

Nobody knows who first set it fast. But there's a note inside the case now, in his handwriting, asking the next person to leave it alone.`],
[`What it was meant to be: Three builders compete fairly to mend a village church roof.
What spoils it: All three quotes come from the same address.
Who it touches: The village that paid, and still has a leak.
Who is in it: the treasurer; the scaffolder; the slate merchant; the surveyor
What happens, in order:
1. After six years of raising money the village pays three firms, a scaffolder, a slate merchant and a surveyor. Eleven months later a bucket still stands in the aisle. It seems: a repair with proper paperwork. But: the money left in three tidy pieces.
2. The treasurer checks every invoice, and each one is stamped. It seems: everything is in order. But: she was checking the wrong thing.
3. She compares addresses and finds one letterbox. It seems: a coincidence. But: the competition the rules asked for never took place.
Figures you may use: £48,000 (all the village had raised)
What nobody can know from this: whether the work was ever meant to happen; the firms' owners are named at the company register.
Length: about 140 words in 6 to 8 paragraphs.`,
`One Letterbox

It had taken the village six years to raise £48,000 for the church roof, and eleven months after they spent it, there was still a bucket in the aisle.

The treasurer went through the paperwork expecting to find a hole in it, and there wasn't one. Every payment had an invoice, and every invoice had a stamp.

So she stopped reading what the invoices said and looked at where they came from.

A scaffolder, a slate merchant and a surveyor, three different letterheads, and all three got their post through the same door.

That matters more than it sounds. The rules ask for three quotes so that somebody has to be cheaper than somebody else, and you can't haggle with yourself.

It doesn't prove the roof was never going to be mended. The company register will say who owns that front door, and it costs less to look than a new bucket.`]
];
