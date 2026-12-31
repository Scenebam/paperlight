# The director

Paperlight plans a film in one of two ways.

| | With an AI director | Without one |
| --- | --- | --- |
| Who decides what each scene shows | Claude Haiku, checked by the planner's code | the planner's code alone |
| Cost | at most 2 cents a film, paid to your own provider | nothing |
| Result | follows the story: who is there, where they are, what they do | always a film, but places and actions can be too literal |

**Use the director for anything you mean to publish.** No key comes with Paperlight; you bring your own.

## Turn it on

With a key from [Anthropic](https://platform.claude.com/):

```bash
export ANTHROPIC_API_KEY=your-key
python -m paperlight examples/lighthouse.txt out/
```

Or through a Neon AI gateway, which is used first when both are set:

```bash
export NEON_AI_GATEWAY_BASE_URL=https://your-gateway
export NEON_AI_GATEWAY_TOKEN=your-token
```

If a key is set, it is used. To plan without it, unset it.

## What the model does, and what it does not

The model reads the script and proposes scenes. Code in `paperlight/planner/` then checks every one: a name, amount, date or message that the script
does not say is refused, and the model is asked again or the scene is staged another way. The model never draws, animates or speaks. Your script is sent to the provider whose key you set.

The limit is `MOST_CENTS` in `paperlight/make.py`. A call that could pass it is not sent. Answers are kept beside the plan, so the same reading is never paid for twice.

## Another model

The one place that calls a model is `post` in `paperlight/planner/direct.py`. It takes an Anthropic Messages request and returns the response. Paperlight has only been
tuned with Claude Haiku; set `MODEL` and the two prices beside it together, because the spending limit is worked out from them.
