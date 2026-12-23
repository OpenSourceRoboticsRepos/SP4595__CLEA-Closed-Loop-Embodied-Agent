"""Local OpenAI-style server that answers for the four CLEA agents from a fixed script. No model is used."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROLES = {"critic": "critically evaluating the suitability",
         "observer": "observe and interpret a given image",
         "summarizer": "tasked with analyzing two robots' interactions",
         "planner": "operating as the central processor"}


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text", "") for part in content)


class Script:
    """plans: list of (subgoal, actions). rejected: {action: feedback}, each rejected once."""

    def __init__(self, plans, rejected, critic_accepts_all=False):
        self.plans = plans
        self.rejected = dict(rejected)
        self.accept_all = critic_accepts_all
        self.planner_prompts = []
        self.verdicts = []
        self.lock = threading.Lock()

    def answer(self, messages):
        system, user = text_of(messages[0]["content"]), text_of(messages[-1]["content"])
        role = next(name for name, mark in ROLES.items() if mark in system)
        if role == "observer":
            return "SCRIPTED OBSERVATION"
        if role == "summarizer":
            return "SCRIPTED BELIEF"
        if role == "planner":
            number = len(self.planner_prompts)
            self.planner_prompts.append(user)
            if number >= len(self.plans):
                return "```YAML\nSubgoal: 'The task is complete'\nAction Plan: []\n```"
            subgoal, actions = self.plans[number]
            lines = "\n".join(f"    - {action}" for action in actions)
            return f"```YAML\nSubgoal: '{subgoal}'\nAction Plan:\n{lines}\n```"
        action = user.rsplit("Proposed Action:", 1)[1].strip()
        feedback = None if self.accept_all else self.rejected.pop(action, None)
        self.verdicts.append((action, feedback is None))
        return ("```YAML\nAction Suitability: " + str(feedback is None)
                + f"\nFeedback: \"{feedback or 'The action is suitable.'}\"\n```")


def serve(script):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with script.lock:
                content = script.answer(request["messages"])
            body = json.dumps({
                "id": "scripted", "object": "chat.completion", "created": 0, "model": request["model"],
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": content}}],
                "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            """Keep the console for the results."""

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
