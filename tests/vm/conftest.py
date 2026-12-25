import os
from pathlib import Path

import pytest

from vm import VM

DISK = Path(os.environ.get("HEARTH_DISK", "output/qcow2/disk.qcow2"))


@pytest.fixture(scope="module")
def vm():
    if not DISK.exists():
        pytest.exit(f"{DISK} not found: run 'make disk' first", returncode=2)
    with VM(DISK) as machine:
        machine.wait_for_login()
        yield machine
