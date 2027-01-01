# Paperlight

Paperlight turns a script into a narrated paper cut-out film. It runs on a normal CPU, so you don't need a GPU.

![Frames from the lighthouse example](docs/example.jpg)

You give it a text file. It works out what each scene should show, reads the script aloud, and films the scenes in 3D as cut paper with real light, shadow and physics. We built it for [SceneBam](https://scenebam.online), where it makes the paper documentaries.

[Here is a finished film](examples/lighthouse.mp4) and [the script it came from](examples/lighthouse.txt). That one was made without any AI model planning the scenes.

## Install

You need Python 3.13. On Debian or Ubuntu:

```bash
sudo apt-get install -y ffmpeg libegl1 libgles2 libegl-mesa0 libgl1-mesa-dri
python3 -m venv .venv && . .venv/bin/activate
sh setup.sh
```

`setup.sh` installs the Python packages and downloads the speech model and word lists.

## Usage

```bash
python -m paperlight examples/lighthouse.txt out/ --shapes 16x9
```

The film ends up in `out/out/16x9/film.mp4`. This one is 51 seconds long and took about three minutes on four cores.

| Option | |
| --- | --- |
| `--shapes 16x9 1x1 9x16` | which shapes to make, all three by default |
| `--voice amara` | any name in [`voices.json`](paperlight/speaker/voices.json), `daniel` by default |
| `--speed 1.1` | reading speed |

### Planning with Claude Haiku

Without a key, the scenes are planned by code alone. That's free and always gives you a film, but it can take a script too literally. If you set a key, Claude Haiku plans the scenes and the result follows the story much better. We cap it at 2 cents a film.

```bash
export ANTHROPIC_API_KEY=your-key
```

[docs/director.md](docs/director.md) covers what gets sent, how the cap works and how to use a gateway.

## How it works

```
script -> planner -> scene plan (JSON) -> speaker -> engine -> film.mp4
```

The planner picks a shot for each part of the script. There are over 50 kinds: people walking and handing things over, money moving between accounts, maps, charts, evidence boards. It can look up people and places on Wikipedia and Wikimedia Commons, and only uses pictures whose licence allows commercial use.

Whatever the model suggests, code checks it. A name, amount or date that isn't in the script gets rejected. If a scene can't be drawn, it becomes a typed page and the rest of the film carries on.

The plan is plain JSON. You can edit it, or skip the planner and [write one yourself](docs/scene-plan.md), then film it:

```bash
python -m paperlight examples/stories/bread.json out/ --shapes 9x16 --voice tom
```

There are five more stories in [`examples/stories`](examples/stories), each with its script and its plan. Claude Haiku planned them and we corrected some of the casting and staging by hand.

[docs/engine.md](docs/engine.md) explains the renderer and the picture library.

## Limitations

- Only tested on Linux with Python 3.13.
- English only.
- Real people are shown as credited photos. The engine won't make puppets of them, and it won't act out a death.
- The narration is synthetic, so please say so when you publish.

## Contributing

Bug reports, new shots and new pictures are all useful. [CONTRIBUTING.md](CONTRIBUTING.md) has the setup and tests.

## License

The code is [Apache 2.0](LICENSE). Pictures, voices, fonts, sounds and models have their own licences, listed in [CREDITS.md](CREDITS.md). When a film uses pictures from the internet it writes a `credits.json` next to them. Street maps use OpenStreetMap data (ODbL).
