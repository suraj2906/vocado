"""Chat with the agent in a terminal: python -m app.cli [--voice]"""
import sys

from . import agent
from .brains import default_brain
from .db import connect
from .seed import seed_demo


def main():
    conn = connect()
    co = seed_demo(conn)
    brain = default_brain()
    channel = "voice" if "--voice" in sys.argv else "whatsapp"
    print(f"Vocado demo ({type(brain).__name__}, {channel}). Ctrl-C to quit.")
    while True:
        try:
            t = input("customer> ")
        except (EOFError, KeyboardInterrupt):
            break
        r = agent.handle_message(conn, brain, co, channel, "cli-session", "+971555550100", t)
        print("agent>", r["reply"])


if __name__ == "__main__":
    main()
