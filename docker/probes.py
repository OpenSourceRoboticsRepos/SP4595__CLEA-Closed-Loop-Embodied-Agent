"""Small probes of the released code with hand-made inputs: how it handles failures and odd model answers."""
import sys
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from CLEA.API import API  # noqa: E402
from CLEA.Modules.Actor import Actor  # noqa: E402
from CLEA.Modules.Critic import Critic  # noqa: E402
from CLEA.utils import ModelConfig  # noqa: E402


class Reply:
    status_code = 200

    def __init__(self, text):
        self.text = text


def robot(url, params=None):
    """A robot that accepts every command and then fails to execute it."""
    return Reply("FAILED" if url.endswith("get_state") else "SUCCESS")


def ask(kind, method, answer):
    prompt = ROOT / "CLEA" / "templates" / "prompts" / f"{kind}.prompt"
    agent = {"Critic": Critic, "TestPlanner": Actor}[kind](ModelConfig("none", "http://127.0.0.1", api_key="none"),
                                                         str(prompt))
    with mock.patch.object(agent, "create_completion", return_value=answer):
        try:
            return getattr(agent, method)({})[:2]
        except (TypeError, KeyError, yaml.YAMLError) as error:
            return f"raises {type(error).__name__}"


with mock.patch.object(API.requests, "get", robot), mock.patch.object(API.time, "sleep"):
    print("[probe] robot fails, open       ->", API.open("robot_1", "oven"))
    print("[probe] robot fails, pick_from  ->", API.pick_from("robot_1", "hamburger", "table"))
    print("[probe] robot fails, release_to ->", API.release_to("robot_1", "hamburger", "table"))
print("[probe] critic says False        ->", ask("Critic", "get_feed_back",
                                                 "```YAML\nAction Suitability: False\nFeedback: \"no\"\n```"))
print("[probe] critic says 'False'      ->", ask("Critic", "get_feed_back",
                                                 "```YAML\nAction Suitability: 'False'\nFeedback: \"no\"\n```"))
print("[probe] feedback without quotes  ->", ask("Critic", "get_feed_back",
                                                 "```YAML\nAction Suitability: False\nFeedback: Problem: closed\n```"))
print("[probe] planner, empty plan      ->", ask("TestPlanner", "get_plan",
                                                 "```YAML\nSubgoal: 'done'\nAction Plan:\n```"))

settings = yaml.safe_load((ROOT / "settings.yml").read_text())
print("[probe] default task             ->", settings["task"])
print("[probe] its objects              ->", settings["interactive_objects"])
