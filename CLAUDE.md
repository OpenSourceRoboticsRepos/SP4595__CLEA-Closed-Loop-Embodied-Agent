# CLAUDE.md

CLEA (IROS 2025) plans for two kitchen robots with four LLM/VLM agents: observer, summarizer, planner and critic.
This repository holds only the agent code. The robots, their servers, the baseline and the recorded trials are not included.

## Run

- With the real services (needs a DashScope API key and both robots): edit `settings.yml`, then
  `python ./CLEA/Main/main.py`. The loop has no end condition: stop it by hand.
- Offline check (no model, no robot):
  `docker build -t osrr/sp4595__clea-closed-loop-embodied-agent:demo .` and
  `docker run --rm --network none osrr/sp4595__clea-closed-loop-embodied-agent:demo`

## Architecture

- `CLEA/Main/main.py`: `CLEAAgent.run()`, the loop. Plan, then for each action ask the critic, act, observe, summarize.
  `wo_critic` at the end of the file switches the critic off.
- `CLEA/Modules/`: `Actor` (planner), `Critic`, `ObsGenerator`, `SumGenerator`, `Buffer` (history), `Logger`.
- `CLEA/API/API.py`: robot skills over HTTP, with fixed addresses. The docstrings go into the prompts.
  `Env.py` evaluates the action text that the planner writes, so run it only in an isolated container.
- `CLEA/templates/prompts/`: the four prompts.

## Docker files

- `Dockerfile`: Python 3.10, one pin each for Pillow and PyYAML, other packages as of March 2025.
- `docker/demo.py`: replays the action list of the project video through the unchanged loop.
- `docker/scripted_llm.py`, `docker/kitchen.py`: local stand-ins for the model service and the robots.
- `docker/launch.py`: runs `main.py` with the local robot addresses.
- `docker/probes.py`: probes of how the code handles failures and odd answers.
