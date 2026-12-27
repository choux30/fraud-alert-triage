import subprocess
import sys

import pytest

from app.core.alerts import admit
from app.core.audit import digest, verify


def test_audit():
    first = {"action": "queued"}
    h = digest("0" * 64, first)
    assert verify([(first, "0" * 64, h)])
    assert not verify([({"action": "altered"}, "0" * 64, h)])
    with pytest.raises(ValueError):
        admit([])


def test_import_fence():
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import app.api.main,sys; assert not {'app.core.evaluation','app.core.leaky_features'} & sys.modules.keys()",
        ],
        check=True,
    )
