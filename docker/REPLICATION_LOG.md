---
venue: IROS
year: 2025
repo: SP4595__CLEA-Closed-Loop-Embodied-Agent
url: https://github.com/SP4595/CLEA-Closed-Loop-Embodied-Agent
commit: eea73b6
paper: "CLEA: Closed-Loop Embodied Agent for Enhancing Task Execution in Dynamic Environments"
languages: Python
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, .dockerignore, docker/demo.py, docker/launch.py, docker/kitchen.py, docker/scripted_llm.py, docker/probes.py
base_image: python:3.10-slim-bookworm
gpu_required: "no (the 72B models are called as a remote service)"
data: "none released; the check uses the action list shown in the project video, copied by hand"
demo: "Code check only: the unchanged agent loop replays the video's action list against a simulated kitchen, with scripted answers in place of the language models"
run_command: "docker build -t osrr/sp4595__clea-closed-loop-embodied-agent:demo . && docker run --rm --network none osrr/sp4595__clea-closed-loop-embodied-agent:demo"
result: not_replicable
result_detail: "needs two real robots (RM65-B dual-arm, Kinova Gen3) and Qwen2.5 72B models (paid service); no recorded trials, simulator, baseline or scoring code. Code check with scripted answers: the loop replays the 22 actions and 3 rejections of the project video (2 runs)"
fixes: "requirements.txt pins Pillow and PyYAML twice and cannot be installed: one pin kept; other packages as of March 2025; robot and model addresses set to local servers"
image_size: 412 MB
build_minutes: 1
work_minutes: 9
date: "2026-12-23"
---

## Summary

CLEA controls two kitchen robots with four language-model agents: an observer, a summarizer, a planner, and a critic
that checks each action before it is executed. The paper reports 12 trials per method in a real kitchen.

**Not replicable.** The trials need both robots and two 72B models. The repository has the agent code only: no recorded
trials, images or dialogues, no simulator, no baseline and no scoring code. No number of the paper was reproduced.

As an extra, the released loop was run offline. The model answers were **scripted** and the kitchen was **simulated**, both
written for this replication. The scripted actions are the ones that the authors show in their project video. The loop
replays them correctly. This checks the code, not the method.

The check also found defects in the released code. The main one is that a failed `release_to` is reported to the agent as
done (see Result).

## Repository

- `CLEA/Main/main.py`: the loop. `CLEA/Modules/`: the agents and the history. `CLEA/templates/prompts/`: the prompts.
- `CLEA/API/API.py`: robot skills as HTTP calls to two fixed private addresses (lines 18 and 19).
- `settings.yml`: models `qwen2.5-72b-instruct` and `qwen2.5-vl-72b-instruct` at the DashScope service, placeholder key.
- Apache 2.0 licence. No tests, no Docker files.

## Steps

1. **Paper** (arXiv 2503.00729v1). Target would be Fig. 5: success rate and average score of CLEA, CLEA without critic, and
   the baseline.
2. **Search for recorded data.** The repository, its history (5 commits, one branch, no releases), and the
   [website repository](https://github.com/SP4595/CLEA) have none. The website has a plot of Fig. 5 and a 152 s video. The video lists
   22 executed actions for two goals, and 3 more in red, each followed by a new plan.
3. **Criterion, written before the first run** (`criterion.txt`). The category is `not_replicable` whatever the check gives.
   The check passes if (1) the unchanged `main.py` sends the 22 actions to the robots in order, the 3 red ones never reach
   a robot, and the goals are reached; (2) the critic's feedback is in the next planner prompt; (3) in a control
   where the critic accepts everything, the 3 red actions reach the robots and are refused.
4. **Installation.** The command of the README fails (`requirements_as_released.log`):
   `Cannot install Pillow==11.1.0 and Pillow==9.5.0 because these package versions have conflicting dependencies`. PyYAML is
   also pinned twice. The newer pins work with Python 3.10.
5. **Check.** Passed at the first run and again on the final image (`run1`, `run2`). The two runs print the same results.
6. **Probes** of suspected defects (`probes.log`), not part of the criterion.

No smaller language model was tried. Without the robots, or images of the trials, its answers could not be compared
with anything in the paper.

## Result

Output of the second run:

```
[demo] Answers scripted from the authors' video, simulated kitchen: no LLM, no robot
[demo] tea: 8/8 video actions sent, 2/2 red actions stopped by the critic, goal state True
[demo] tea: critic feedback in the next planner prompt: True
[demo] tea: main.py was still asking for plans after the goal; stopped by this script
[demo] tea control (critic accepts all): 10 actions sent, 2 refused
[demo] burger: 14/14 video actions sent, 1/1 red actions stopped by the critic, goal state True
[demo] burger: critic feedback in the next planner prompt: True
[demo] burger: main.py was still asking for plans after the goal; stopped by this script
[demo] burger control (critic accepts all): 15 actions sent, 1 refused
[demo] RESULT: PASS (agent loop only; not the paper's experiment)
```

The paper's results, for reference (success rates read from the plot of Fig. 5, 3 trials per task):

| Method | Search | Manipulation | Integration 1 | Integration 2 | Ours |
| --- | --- | --- | --- | --- | --- |
| CLEA | 3/3 | 3/3 | 2/3 | 2/3 | not run |
| CLEA without critic | 1/3 | 2/3 | 1/3 | 1/3 | not run |
| Baseline | 1/3 | 1/3 | 0/3 | 0/3 | not run |

Defects seen by running the released code with hand-made inputs:

| Where | What happens |
| --- | --- |
| `API.py:203` | When a robot accepts `release_to` and then fails, the agent is told `robot_1 release hamburger in his hand to table`, the same text as for success. The other skills say `failed to` |
| `main.py:130` | The loop has no end. After the goal it keeps asking for plans, so someone must stop it |
| `Critic.py:38` | A critic that answers `'False'` in quotes is read as **True**, and the action is executed |
| `Critic.py:36` | Feedback without quotes that contains `: ` stops the program (`ScannerError`) |
| `Actor.py:22` | An empty action plan stops the program (`TypeError`) |
| `settings.yml` | The default task asks for `bottol_of_tea` and `vitamin_pile`. The object list has `bottle_of_tea` and `vitamin_pills` |

How often the 72B models give such answers is not known.

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/SP4595__CLEA-Closed-Loop-Embodied-Agent.git
cd SP4595__CLEA-Closed-Loop-Embodied-Agent
docker build -t osrr/sp4595__clea-closed-loop-embodied-agent:demo .

# Replay of the video's action list (about 2 minutes, no network, CPU only)
docker run --rm --network none osrr/sp4595__clea-closed-loop-embodied-agent:demo
# Probes of the defects
docker run --rm --network none osrr/sp4595__clea-closed-loop-embodied-agent:demo python docker/probes.py
```

The paper's trials need an API key in `settings.yml`, and two robots that answer the HTTP calls of `CLEA/API/API.py`.

## Limitations / notes

- **What is ours:** the kitchen rules, the camera images (plain colours), the observations, the summaries and the wording of the
  critic's feedback. **From the video:** the actions, their order and which ones were red. We read "red" as rejected by
  the critic. The video does not say whether the critic or the robot stopped them.
- The video and the released code differ, so the actions were translated: `go_to` is `robot_1_navigate_to`, `water` is
  `bottle_of_tea`, `burger` is `hamburger`. `grill` is not in the released object list and was added. One red action,
  `release_to(robot1, burger)`, has no place. The oven was assumed, from Fig. 1.
- `Env.py:164` runs the planner's text with `eval`. Use an isolated container.
- Small differences inside the paper: the gain in average score over the baseline is 52.8 % in the abstract and 53.8 % in Section V-B.
  In Table III, 8 of 20 failures are given as 26.7 % (8/20 is 40 %).
