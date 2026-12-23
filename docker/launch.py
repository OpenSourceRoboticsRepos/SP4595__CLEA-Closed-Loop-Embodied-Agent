"""Run the unchanged CLEA/Main/main.py with the robot addresses of the local kitchen server."""
import os
import runpy
import sys

sys.path.insert(0, os.getcwd())

from CLEA.API import API  # noqa: E402

API.URL_1 = os.environ["CLEA_ROBOT_1"]
API.URL_2 = os.environ["CLEA_ROBOT_2"]
runpy.run_path(os.path.join("CLEA", "Main", "main.py"), run_name="__main__")
