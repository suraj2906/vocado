import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["VOCADO_SEED_DEMO"] = "1"
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("WHATSAPP_APP_SECRET", None)
os.environ.pop("WHATSAPP_TOKEN", None)
os.environ.pop("VOICE_SHARED_SECRET", None)

from app.db import connect  # noqa: E402
from app.seed import seed_demo  # noqa: E402


@pytest.fixture
def conn():
    return connect(":memory:")


@pytest.fixture
def co(conn):
    return seed_demo(conn)
