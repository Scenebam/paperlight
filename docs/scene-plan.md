# The scene plan

Everything a film can be asked to show. The planner writes these plans; you can also write one by hand and film it:

```bash
python -m paperlight examples/missing-ledger.json out/ --shapes 16x9
```

To look at single moments without filming it all, run `python paperlight/film.py plan.json look.mp4 --art pictures/ --still 3.5,12`. `python paperlight/moves.py` prints everything a plan can ask for. File names below are inside `paperlight/`, except `tests/`.

## The plan (`scene-plan-v1`)

Each beat has `narration`, a `shot`, a `mood` (`calm`, `tense`, `warm`, `cold`), `assets`, and an optional `headline`.
Every `cue` is words copied from the narration; the thing arrives as they are spoken.

`read` is optional and says how the line is spoken: `happy`, `sad`, `worried`, `excited`, `angry`, `calm` and so on. Without it, the words decide.

| Shot | Shows | Extra field |
| --- | --- | --- |
| `hero`, `collage` | one main thing, or several together | |
| `reveal` | the sheet rips open over what it was hiding | |
| `document` | a typed record, with the key line ringed in pen | `assets[].document` |
| `flow` | people and places joined by thread, with goods or notes moving along it; paths may split and meet | `flow` or `money_flow`. A node may give a `kind` (`vault`, `contract`, `pool`, `bridge`, `mixer`, `exchange`, `wallet`, `bank`) in place of an `asset`; a node or edge may give a `unit` such as `ETH`, which is then paid in coins and counted apart |
| `relay` | money passes through a chain of named stops, with an optional cut set aside at each | `relay.stops`: 2–6 stops. Optional `relay.edges`: `{from, to, cue?}` links forming one chain through all stops; without them the stop list sets the order |
| `split` | money fans out from one named pile; the recipient amounts appear when their streams land | `split.source`, `split.targets` (2–6 stops) |
| `gather` | separate sources feed one growing named pile | `gather.sources` (2–6 stops), `gather.target` |
| `loop` | money travels around a closed ring and can siphon off to a side pocket | `loop.stops` (2–5 stops), optional `loop.cycles` (default 2) and `loop.leak` |
| `route` | pins, thread and a traveller on a map, from the whole world down to a few streets | `route` or `geo_route` |
| `scale` | two amounts as two piles of notes in true proportion | `scale` |
| `trend` | a value over time: a pin, a figure and a column of cut paper for each date, thread between them; the sheet rips and drops where it all goes wrong | `trend`: `points` (`when`, `value`, `display`, `cue`; two to eight, or one when another beat carries the same chart on), optional `turn` (index of the point where it breaks), `source` and `between` (`after`: index of the point before the gap, `text`, `cue`: a slip between two points, such as "1 share becomes 10"; with no `cue` it is already there). A point can carry a `note`, a small slip by its figure. A point with no `cue` is already there. Beats that repeat earlier points are one chart at one scale |
| `figure` | one number that changes, on a pad: a higher figure is laid on top, a lower one is found under the sheet that is ripped away; the ones before are pinned above | `figure`: `label`, `steps` (`when`, `value`, `display`, `cue`; two to six), optional `unit` and `source`. A step with no `cue` was there before the beat |
| `share` | parts of one whole as a cut-paper wheel with matching slips; a highlighted wedge pulls farther out | `share`: `parts` (two to six `{label, value, display?, cue?, highlight?}`). Values are nonnegative and at least one is positive. Optional `label`, `unit`, `source` |
| `rank` | categories ranked by value, with proportional torn-paper bars, pinned tips and amount slips | `rank`: `items` (two to seven `{label, value, display?, cue?, highlight?}`). Values are nonnegative. Optional `label`, `unit`, `source` |
| `ratio` | how many out of a sample, as a cascade of red marks and a large ratio slip | `ratio`: integer `hit` and `total` with `0 <= hit <= total` and `total >= 1`. Over 100, the nearest number of tokens on a 10×10 grid is marked while the slip keeps the actual ratio unless `display` is given. Optional `label`, `display`, `cue`, `source` |
| `ledger` | additions and deductions stamped line by line, with a heavy rule above an optional bottom line | `ledger`: `rows` (two to seven `{label, value, display?, cue?}`; values can be negative). Optional `label`, `unit`, `source`, and `total` (`{value, label?, display?, cue?}`) |
| `balance` | two physical paper weights drop onto a beam, with its heavier side tilting down and settling | `balance`: `left` and `right` (`{label, value, display?, cue?}`; nonnegative values). Optional `label`, `unit`, `source` |
| `tower` | slabs fall and bounce into towers of proportional height; a tower can topple and scatter | `tower`: `items` (two to five `{label, value, display?, cue?, collapse?, drop_cue?}`; nonnegative values). `collapse: true` topples a tower after building; `drop_cue` can give the words to wait for instead. Optional `label`, `unit`, `source` |
| `gauge` | a thick paper dial with a sprung pointer and optional danger zone | `gauge`: positive `max`, `steps` (one to five `{value, display?, cue?}`, each from zero to `max`). Optional `redline` (above zero, at most `max`), `label`, `unit`, `source` |
| `measure` | a paper caliper closes around objects scaled to their measured diameters | `measure`: `items` (one to four `{label, value, display?, cue?}`; nonnegative values). Optional `label`, `unit`, `source` |
| `multiply` | one thing, then enough to bury the table | |

Maps are always drawn from surveyed data; a plan that asks for a picture of a map gets the plan's own route map.
In the tally shots, entries without a `cue` are already in place. `display` changes what is printed, not the geometry, token count or motion.
Tally shots stay on the table when a beat names a layered place, so foreground scenery cannot hide the reading.
Three worked plans are in `tests/`.

Travel stops require a unique `id` and a visible `label`. Optional fields are `kind` (the same money kinds as for `flow`), `asset` (an asset id or subject), `unit` (cash by default, coins for named tokens), `value`, `display` (exact amount wording), and `cue`. A relay uses the outgoing stop's cue unless its edge has a cue; a loop uses the outgoing cue on its first lap. For split and gather, the branch stop supplies the cue and value; the same unit is drawn at the same scale across branches. A relay stop's optional `cut` and a loop's optional `leak` each take `{label, value?, display?, cue?}`; a leak also needs `from`, an existing stop id. The leak is taken once, on the first lap. Use `python paperlight/moves.py` for the planner catalog.

## Movement, places, colours and scene changes

All optional, all taken from what the script says. Anything the engine does not know is left out with a printed warning. `tests/cooper-1971.json` uses most of them.

**`act`** on a beat: one, or a list, of `{"verb", "from", "to", "cue"}`, where `from` and `to` are ids of assets in that beat. It happens on the cue, and the beat waits for it to finish.

- Alone: `fly`, `drive`, `walk`, `fall`, `sink`, `rise`, `shake`, `spin`, `rock` (sways and settles), `tip` (leans over and stays), `open`, `break`, `drain`, `pile`, `cross_out`. `fly`, `drive`, `walk` and `rise` bring the asset in when its own `cue` is the same moment. `fly`, `drive`, `walk`, `fall`, `drain` and `pile` may name a `to`.
- Between two: `pass`, `send`, `take`, `join`, `part`, `block`, `wrap`, `chase`, `circle`. In `pass` and `send`, `what` is the thing handed over: an asset id, or `"money"` for banknotes. Without it `from` itself goes to `to`.

**`ground`** on a beat, or on the plan for every beat. A printed table: `sea-chart`, `case-file`, `newsprint`, `ledger`, `blueprint`, `field-notes`, `plain`. A place in layers of torn paper: `sky`, `night`, `sea`, `hills`, `forest`, `city`, `city-night`, `trading-floor`, `server-room`, `courtroom`, `vault`, `office`, `harbor`, `warehouse`, `lab`, `desert`; things stand in it, and it streams past what flies, drives or falls. Maps, `reveal` and boards of three or more accounts keep their own table.

**`colors`** on a beat: the table's paper first, then up to two papers laid on it, by name (`stock.TINTS`). A place keeps its own colours.

**`transition`** on a beat, for how it is entered: `carry` (an asset whose `same_as` is in the beat before stays in view while the page turns), `tear`, `turn`, `return` (slides off), `later` (leaves of a calendar), `cut` (cut into strips). Without one the page turns or tears.

## Investigation shots

For documentary and forensic stories: money followed, schemes built and brought down, records read. Each is a `shot` with its data under the same name; `cases.py` holds the list, the number of rows each takes and what is checked. `case_kit.py` is the table, camera and labels they share.

| shot | what is seen | data |
| --- | --- | --- |
| `trail` | one sum carried from holder to holder | `stops` (2 to 7: `label`, `kind`, `display`, `cue`), `by`: plane, coin, bundle, van, boat; `way`: wind, stairs, ring, rows |
| `burst` | one wallet splits its money to very many, and may gather it again | `from`, `count`, `to`, `cue`, `into` |
| `globe` | money crosses a turning earth | `stops` (2 to 6: `place`, `lat`, `lon`, `cue`) |
| `seize` | a cage comes down on it, and what got away is seen to | `held`, `by`, `cue`, `lost` |
| `chute` | coins roll through the stages of a scheme | `steps` (2 to 5), `result` |
| `pyramid` | levels of people, each lifting those above, and the fall | `levels` (2 to 5: `label`, `count`), `fall_cue` |
| `balloon` | a value blown up until it pops or leaks | `steps` (1 to 5: `value`), `ends`, `end_cue`, `after` |
| `cards` | a house of cards built of what it rested on | `items` (2 to 5), `fall_cue` |
| `rug` | the ground pulled from under a crowd | `on`, `cue`, `taken`, `left`, `people` |
| `nest` | a company inside a company | `layers` (2 to 5), `inside` |
| `match` | a torn record whose halves fit | `left`, `right`, `pairs` (1 to 4), `cue`, `verdict` |
| `roll` | payments read under a magnifying glass | `rows` (1 to 7: `from`, `to`, `amount`, `when`, `flag`) |
| `board` | clues pinned up and tied together | `center`, `clues` (2 to 7), `link`: hub, chain |
| `chat` | messages as they are read out | `messages` (1 to 5: `from`, `text`) |
| `calendar` | leaves torn off between dates | `days` (1 to 5: `label`, `what`) |

They stand in any place or lie on any table. Further places: `boardroom`, `stage`, `evidence-room`, `mining-hall`, `island`, `penthouse`, `newsroom`, `interview-room`, `marina`, `parliament`, `casino`, `subway`, `mailroom`; further tables: `corkboard`, `cutting-mat`, `world-map`, `printout`, `banknote-paper`. A page may also leave by `shatter`, `flip`, `fold` or `drain`.

The planner's side is `planner/case_stage.py`: it turns the director's choice into these records, and refuses any name, amount, date or message the scene does not say.

## Real people and real papers

`asset.person`: a real person's name. Their portrait comes from Wikipedia or Commons through Paperlight's own `clippings.py`, only with a licence
that allows commercial use, and is cut out on this machine; if the cut loses part of them, the whole photograph is laid down. Their picture is never redrawn or made to move.
`asset.when`: with `person`, the year of the scene, such as `"2014"`. The photograph taken nearest that year in which they are alone is used, so a founder ages through the story; `credits.json` says when it was `taken`. If none is dated, their usual portrait is used.
`asset.archive`: `"File:Exact name.jpg"` on Commons, or words its title must hold; use it with `"kind": "print"` for a document or photograph. With `person`, it picks which photograph. With `"kind": "cutout"` and no `person`, the object is cut out of its photograph; if that fails the whole photograph is laid down.
Both cost nothing. `credits.json` in the `--art` folder says whose each picture is and under what licence. `tests/real-people.json` uses them.

## Ordinary life

Shots for experiences, families, journeys, animals and places. Jointed paper people (seven figures, twenty-two outfits), animals and things act on the table: they walk round each other, sit on what is there, and hold what they use. `cutouts.py` draws them, `puppets.py` poses them, `stage.py` keeps them apart, `life.py` and `wonders.py` hold the shots, `homes.py` the places. A person keeps the same `seed` (clothes, skin, hair) all film.

| Shot | What it shows | Data |
| --- | --- | --- |
| `play` | a scene acted out | `cast` (1 to 5), `things` (0 to 4), `acts` (1 to 6: `who`, `do`, `to`, `with`, `says`, `mood`, `cue`) |
| `journey` | somebody travels past what is named | `who`, `by`, `stops` (1 to 6) |
| `together` | people come from both sides and gather | `people` (2 to 8), `middle`, `do`, `end_cue` |
| `changed` | a pop-up page folds one place away and raises the next | `then`, `now` (`label`, `things`), `cue` |
| `thoughts` | a dream, memory, wish or fear over a head | `who`, `mind`, `things` (1 to 4) |
| `climb` | steps risen, and perhaps a fall | `who`, `steps` (2 to 5), `fall_cue` |
| `heavens` | the whole sky turns on a wheel | `skies` (1 to 5), `who` (0 to 4) |
| `grow` | a tree, a flower or a life, stage by stage | `what`, `stages` (2 to 5) |
| `rooms` | a doll's house lit room by room | `rooms` (2 to 6) |
| `unlock` | a shut thing leaks light, then opens | `what`, `inside`, `cue`, `quiet` |
| `zoom` | one world inside a greater one | `levels` (2 to 5), `way` |
| `small` | somebody before something vast | `who`, `against`, `cue` |
| `threads` | lives that meet, knot and part | `lives` (2 to 4), `events` (1 to 5) |
| `album` | photographs dropped on a table | `photos` (1 to 6) |
| `letter` | words written line by line | `lines` (1 to 5), `sign` |

The planner's side is `planner/life_stage.py`: it reads who, what and where out of the script itself. A death is never acted, and a real person known by a full name is never a puppet.

## Moving parts, changes and plotted cases

These are plan fields. `tests/cholera-1854.json` uses all of them.

**Moving parts.** `asset.poses`: one to three short sentences, each saying how one part has moved from the first picture ("the hand holding the pen has moved to the right along the line"). Each becomes an edit of that picture, only the moved part is used, and the poses play in a loop, for things that repeat: writing, walking, counting. For something that happens once, such as a door opening, add `"poses_play": "once"`. The last position then waits for `poses_cue`, if given: words from that beat's narration ("there was nothing left"). Cutouts only. `asset.motion` still moves the whole piece: `buzz`, `ride` or `spin` (a lone wheel, gear or coin).

**One stop on its own.** A `flow` with one node and no `edges` shows what that stop holds. Give the node `value`, `display`, `unit` and a `cue`: its coins arrive on the cue: onto the shelves of a `vault`, whose door stands open, under the sheet of a `contract`, into a `pool` or `mixer`, and beside anything else. Payments between stops use the same doors. A later beat with the same `id` starts from that amount. With `value` 0 the coins leave on the cue, the old amount is crossed out, and a `vault` is left with bare shelves. A stop found empty that was never seen full shows no amount.

**Payments of no stated size.** Leave `value` out of the edge. Part of what the payer holds moves, or a plain pile when nothing is known, and no figure is made up for either side. When the script gives only what coins were worth, give the edge their own `unit` and that `display` ("$3.6 billion"): coins move, and those words are written at the one who gets them. Beats whose accounts never meet are filmed on separate boards.

**Never an empty page.** The camera's path is checked against the layout before filming (`frame.py`). Where it would show nearly bare paper, or cut off a thing that opens or changes, it is drawn back to what is there. A film's report lists any stretch that is still nearly empty under `nearly_empty`. A movement that brings in the first thing of a scene sets off early and is there by its word.

**The same thing again.** `asset.same_as`: `"asset"` or `"beat/asset"` from an earlier beat. It reuses that picture, so leave out `subject`, `medium` and `kind`. Two assets with the same `subject`, `medium` and `kind` are treated this way without being told.

**A thing that changes.** Add `change` to a `same_as` asset: one sentence saying what is different now. With `change_cue` (words from that beat's narration) it starts as it was and changes on those words; a part that was taken away lifts off and is laid on the table. Without `change_cue` it is already changed. Later beats point `same_as` at the changed asset.

**The same person doing something else.** Add `doing` to a `same_as` asset: "walks right carrying a box, full figure from the side". They are redrawn from the first picture ever made of them, so the first `subject` should pin down age, build, skin, hair, glasses, every garment and shoes. Use `doing` for people and `change` for objects.

**One world.** Top-level `world`: `time`, `place` and `look`, three short strings added to every new picture.

**Staying at the same table.** All optional, for stories that need it:

- Money beats that share an account `id` are filmed on one board: accounts keep their place, colour and what they have left. `"board": "separate"` at the top of the plan turns this off. Such a plan cannot use `closer`, and its `overview` shows the cast. When a later money beat gives an account a new asset (`doing` or `change`), it is seen to change on the board.
- Shot `closer` with `"closer": {"node": "<id>", "cue": "...", "crowd": true}` leans in on one account. `crowd` stirs other people's notes into its pile.
- Shot `overview` pulls back over the money board, or over the cast so far when there is none. A long trail is walked back to its start instead.
- A `hero` beat whose asset has `same_as` and `change_cue` goes back to where that thing already lies.

`closer` and `overview` need no assets. `film.needs(plan)` lists the earlier beats each beat's frames depend on, for refilming only what changed.

**Cases on a map.** Shot `cluster` with `points`: `places` as `[lat, lon, how many]`, `cue` for when they start landing, `near` (`lat`, `lon`, `cue` and an optional `place` label) for what they gather around, and `source`. The first asset stands beside the map, tied to `near`. A later `cluster` beat with `"points": {"same_as": "<beat id>", "near": {...}}` finds them already lying there. Use only published places, never invented ones.

