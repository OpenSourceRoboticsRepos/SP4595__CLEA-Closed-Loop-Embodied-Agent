"""Stand-in for the two robots: the HTTP interface of CLEA/API/API.py over a small kitchen state machine.

Written for this check. The rules follow the prompts and Fig. 1 of the paper: a container must be open
before use, robot_2 is fixed at the table, robot_1 cannot use the trash can, and food goes into the oven
on its grill.
"""
import base64
import io
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from PIL import Image

PLACE = {"table": "in_front_of_table", "refrigerator": "in_front_of_refrigerator",
         "oven": "in_front_of_oven", "grill": "in_front_of_oven", "sink": "in_front_of_sink"}


class Kitchen:
    def __init__(self, position, items):
        self.lock = threading.Lock()
        self.position = position
        self.items = dict(items)
        self.held = {"robot_1": None, "robot_2": None}
        self.open = set()
        self.roasted = set()
        self.calls = []  # (robot, command, argument, reply)

    def reach(self, robot, place):
        if robot == "robot_2":
            return place in ("table", "trash_can", "drawer_top", "drawer_middle")
        return PLACE.get(place) == self.position

    def usable(self, place):
        if place == "grill":
            return {"oven", "grill"} <= self.open
        return place in ("table", "sink", "trash_can") or place in self.open

    def act(self, robot, command, argument):
        """Return SUCCESS or the reason for the refusal."""
        if command == "navigate_to":
            if robot != "robot_1" or argument not in PLACE.values():
                return "unknown navigation point"
            self.position = argument
            return "SUCCESS"
        place, _, item = argument.partition(",")
        if not self.reach(robot, place):
            return f"{robot} cannot reach {place}"
        if command == "open":
            if place in self.open or (place == "grill" and "oven" not in self.open):
                return f"{place} cannot be opened now"
            self.open.add(place)
        elif command == "close":
            if place not in self.open or (place == "oven" and "grill" in self.open):
                return f"{place} cannot be closed now"
            self.open.remove(place)
            if place == "oven":
                self.roasted |= {i for i, where in self.items.items() if where == "grill"}
        elif not self.usable(place):
            return f"{place} is closed"
        elif command == "pick":
            if self.held[robot] or self.items.get(item) != place:
                return f"{robot} cannot pick {item} from {place}"
            self.held[robot], self.items[item] = item, robot
        elif command == "release":
            if self.held[robot] != item:
                return f"{robot} does not hold {item}"
            if place == "oven":
                return "the grill is in the way"
            self.held[robot], self.items[item] = None, place
        return "SUCCESS"


def picture(colour):
    buffer = io.BytesIO()
    Image.new("RGB", (64, 48), colour).save(buffer, format="JPEG")
    return base64.b64encode(buffer.getvalue()).decode()


def serve(kitchen, robot):
    """Start the server of one robot and return it; its address is server.server_address."""
    image = picture("red" if robot == "robot_1" else "blue")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            command = url.path.rsplit("/", 1)[-1]
            if command == "get_image":
                reply = image
            elif command == "get_state":
                reply = "SUCCESS"
            else:
                argument = parse_qs(url.query).get("text", [""])[0]
                with kitchen.lock:
                    reply = kitchen.act(robot, command, argument)
                    kitchen.calls.append((robot, command, argument, reply))
            body = reply.encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            """Keep the console for the results."""

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
