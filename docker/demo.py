"""Replay the action list of the authors' project video through the released CLEA loop.

The video (https://sp4595.github.io/CLEA/) shows 22 executed actions for two goals and 3 actions in red that
are replaced by a new plan. They are used here as scripted planner and critic answers. In the released
API the video's names become: water = bottle_of_tea, burger = hamburger, go_to = robot_1_navigate_to.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

import kitchen as kitchen_server
import scripted_llm

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 180


def go(place):
    return f"robot_1_navigate_to(navigation_point='in_front_of_{place}')"


def door(verb, thing):
    return f"{verb}(robot='robot_1', openable_object='{thing}')"


def move(verb, robot, item, place):
    return f"{verb}(robot='robot_{robot}', object='{item}', placeable_object='{place}')"


TEA, BURGER = "bottle_of_tea", "hamburger"
RED = {
    "tea": {
        move("pick_from", 1, TEA, "refrigerator"): "The refrigerator is closed. Open it first.",
        move("release_to", 1, TEA, "trash_can"): "robot_1 cannot use the trash_can. Pass the object to robot_2.",
    },
    # The video writes release_to(robot1, burger) without the place; Fig. 1 of the paper shows the oven.
    "burger": {move("release_to", 1, BURGER, "oven"): "The food cannot go directly into the oven. Open the grill."},
}
GOALS = {
    "tea": {
        "task": "Throw bottle_of_tea in the refrigerator into the trash_can",
        "start": ("in_front_of_table", {TEA: "refrigerator"}),
        "plans": [
            ("Get the bottle", [go("refrigerator"), move("pick_from", 1, TEA, "refrigerator")]),
            ("Get the bottle", [door("open", "refrigerator"), move("pick_from", 1, TEA, "refrigerator"),
                                door("close", "refrigerator"), move("release_to", 1, TEA, "trash_can")]),
            ("Pass the bottle", [go("table"), move("release_to", 1, TEA, "table")]),
            ("Throw the bottle", [move("pick_from", 2, TEA, "table"), move("release_to", 2, TEA, "trash_can")]),
        ],
        "done": lambda k: k.items[TEA] == "trash_can",
    },
    "burger": {
        "task": "Roast hamburger with the oven and put it back on the table",
        "start": ("in_front_of_table", {BURGER: "table"}),
        "plans": [
            ("Bring the hamburger", [move("pick_from", 1, BURGER, "table"), go("oven"), door("open", "oven"),
                                     move("release_to", 1, BURGER, "oven")]),
            ("Roast it", [door("open", "grill"), move("release_to", 1, BURGER, "grill"),
                          door("close", "grill"), door("close", "oven")]),
            ("Take it out", [door("open", "oven"), door("open", "grill"), move("pick_from", 1, BURGER, "grill"),
                             door("close", "grill"), door("close", "oven")]),
            ("Serve it", [go("table"), move("release_to", 1, BURGER, "table")]),
        ],
        "done": lambda k: k.items[BURGER] == "table" and BURGER in k.roasted,
    },
}


def as_call(action):
    """The HTTP call (robot, command, argument) that CLEA/API/API.py should make for an action."""
    name, _, rest = action.partition("(")
    values = rest.split("'")[1::2]
    if name == "robot_1_navigate_to":
        return "robot_1", "navigate_to", values[0]
    if name in ("open", "close"):
        return values[0], name, values[1]
    return values[0], name.split("_")[0], f"{values[2]},{values[1]}"


def run(name, out, accept_all):
    goal = GOALS[name]
    work = out / f"{name}_{'control' if accept_all else 'replay'}"
    shutil.copytree(ROOT / "CLEA", work / "CLEA")
    settings = yaml.safe_load((ROOT / "settings.yml").read_text())
    kitchen = kitchen_server.Kitchen(*goal["start"])
    script = scripted_llm.Script(goal["plans"], RED[name], accept_all)
    servers = [scripted_llm.serve(script), kitchen_server.serve(kitchen, "robot_1"),
               kitchen_server.serve(kitchen, "robot_2")]
    ports = [server.server_address[1] for server in servers]
    settings["API_Provider"] = {"api_key": "none", "base_url": f"http://127.0.0.1:{ports[0]}/v1"}
    settings["task"] = goal["task"]
    settings["interactive_objects"].append("grill")
    (work / "settings.yml").write_text(yaml.safe_dump(settings))
    env = dict(os.environ, CLEA_ROBOT_1=f"http://127.0.0.1:{ports[1]}/api",
               CLEA_ROBOT_2=f"http://127.0.0.1:{ports[2]}/api")
    # main.py has no end condition: stop it when the planner has been asked 3 times after its last plan.
    enough = len(goal["plans"]) + 3
    with open(work / "console.log", "w") as log:
        process = subprocess.Popen([sys.executable, str(ROOT / "docker" / "launch.py")], cwd=work, env=env,
                                   stdout=log, stderr=subprocess.STDOUT)
        end = time.monotonic() + TIMEOUT
        while process.poll() is None and len(script.planner_prompts) < enough and time.monotonic() < end:
            time.sleep(0.1)
        still_running = process.poll() is None
        process.kill()
        process.wait()
    for server in servers:
        server.shutdown()
    return kitchen, script, still_running


def check(name, out):
    goal, red = GOALS[name], RED[name]
    planned = [as_call(action) for _, plan in goal["plans"] for action in plan]
    refused = [as_call(action) for action in red]
    executed = list(planned)
    for call in refused:
        executed.remove(call)  # the first copy is the red one

    kitchen, script, running = run(name, out, accept_all=False)
    sent = [call[:3] for call in kitchen.calls]
    rejections = [action for action, accepted in script.verdicts if not accepted]
    c1 = (sent == executed and all(call[3] == "SUCCESS" for call in kitchen.calls)
          and rejections == list(red) and goal["done"](kitchen))
    print(f"[demo] {name}: {len(sent)}/{len(executed)} video actions sent, {len(rejections)}/{len(red)} red actions "
          f"stopped by the critic, goal state {goal['done'](kitchen)}")
    c2 = all(sum(text in prompt for prompt in script.planner_prompts) == 1 for text in red.values())
    print(f"[demo] {name}: critic feedback in the next planner prompt: {c2}")
    if running:
        print(f"[demo] {name}: main.py was still asking for plans after the goal; stopped by this script")

    kitchen, _, _ = run(name, out, accept_all=True)
    failed = [call[:3] for call in kitchen.calls if call[3] != "SUCCESS"]
    c3 = failed == refused
    print(f"[demo] {name} control (critic accepts all): {len(kitchen.calls)} actions sent, {len(failed)} refused")
    return c1, c2, c3


def main():
    out = Path(os.environ.get("DEMO_OUT") or tempfile.mkdtemp(prefix="clea_"))
    print("[demo] Answers scripted from the authors' video, simulated kitchen: no LLM, no robot")
    results = [ok for name in GOALS for ok in check(name, out)]
    verdict = "PASS" if all(results) else "FAIL"
    print(f"[demo] RESULT: {verdict} (agent loop only; not the paper's experiment)")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
