from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from nyc_green_taxi_pipeline.session.spark import get_spark


@pytest.fixture
def tmp_path():
    # Avoid shared pytest-of-USER directories with restricted Windows ACLs.
    with TemporaryDirectory(
        prefix="nyc_green_taxi_", ignore_cleanup_errors=True
    ) as tmp:
        yield Path(tmp)


@pytest.fixture(scope="session")
def spark():
    # On Windows each local partition starts a Python worker for tiny fixtures.
    session = get_spark("pytest", master="local[1]")
    session.sparkContext.setLogLevel("ERROR")
    yield session
    session.stop()
