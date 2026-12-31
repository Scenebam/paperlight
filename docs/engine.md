# Inside the engine

File names are inside `paperlight/`. To draw new people for the library, see `paperlight/cast/README.md`.

## What is here

| File | What it does |
| --- | --- |
| `film.py` | the order of work: pictures, paper, voice, filming on every core, sound |
| `direct.py` | where things lie, when they land, what the camera looks at, for each kind of shot |
| `acts.py`, `scenery.py` | what things do to each other; the places and printed tables they do it on |
| `moves.py` | prints the moves, grounds, number shots, money stops and library pictures a plan can use |
| `lens.py`, `shaders/` | sheets that bend and roll, soft shadows that widen with height, focus, film colour |
| `money.py` | which pile each payment leaves and joins, coins, and pictures for kinds of stop |
| `travel.py` | named money movements: relay, split, gather and loop |
| `chart.py`, `figure.py` | a value over time, as things on graph paper; one number that changes, on a pad |
| `tally.py` | paper number displays, including a working balance, falling block towers and a sprung gauge |
| `stock.py` | paper, torn edges, cutouts, typed records, stamps, clippings, relief maps and street plans |
| `art.py` | the pictures a plan asks for, and surveyed streets for close maps |
| `voice.py` | narration, when each cue is spoken, paper sounds, music |

## The picture library

`library/` holds finished pictures any film can use for nothing. `library/index.json` maps each name to:

- `subject`: what it shows, in words. `medium`: `engraving`, `photo` or `painted`. `era`: when it could be set.
- `files`: the picture, then its moving positions if it has any. `moves` says what they do. `whole` marks positions that change most of the picture (a book opening), which are shown exactly as drawn; otherwise only the part that moved is taken from each. `outcomes`, where a thing can end in more than one way, names the lists of `moves` to use as `poses` (`full`, `spent`, `empty`); with none asked for it stays as it is.
- `does`: plain verbs the picture shows (`sign`, `count`, `arrest`). `who`: the roles the person in it can stand for, empty when nobody is in it, with `many` for a group. `with`: the objects in it. `place`: where it is.
- `group`: pictures with the same group show the same person or thing doing something else.

An asset uses one with `"library": "<name>"`; its other fields stay as usual, and `same_as` works on it. An asset whose `subject` and `medium` are word for word those of an entry gets it without asking. A name that is not there stops the film.

An entry whose licence asks for a credit also has `artist`, `license_url` and `changed` (what was done to the picture); a film that uses it gets them in `credits.json`.

Someone in the library stands for a role, never for a named person. Use only hands, backs, covered faces, distant old crowds and drawn people, so that nobody real is shown as a thief or a victim.

An asset that uses a stand-in photo can have a `caption` in the plan, a short printed label on the lower edge of the picture, such as "Jungle in Cambodia, not Busang". It stays with the picture through `same_as`; `""` leaves it off.

To add a picture: a complete, uncropped subject on flat pure green (`#00FF00`), JPEG quality 94 without colour subsampling, with an entry in the index. `art.bank(plan, folder)` adds everything a finished film used.

## Movement without new pictures

`move.py` finds the joints of a drawn person (MediaPipe's pose model, `person.task`, Apache 2.0) and bends the drawing a little at the neck and one elbow. It is used for any picture that has no moving positions of its own. Pictures with several people, no visible face or no person are left as they are.

## Speed

Measured on eight cores, 1920x1080 at 24 frames a second, with narration, paper and sound included:
58.8 seconds of film took 217 seconds with its pictures ready. Making nine pictures added 18 seconds.
The 51-second lighthouse example took 3 minutes 13 seconds on four cores at 1280x720, planning and narration included.

Street plans come from OpenStreetMap's shared Overpass servers, which are sometimes busy. The answer is kept in the `--art` folder;
if none arrives within a minute the film uses the wider relief map and says so.

