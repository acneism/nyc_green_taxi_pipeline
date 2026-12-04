import os
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

from nyc_green_taxi_pipeline.session.spark import get_spark


@pytest.fixture
def tmp_path():
    path = Path(tempfile.mkdtemp(prefix="nyc_green_taxi_"))
    yield path
    shutil.rmtree(path, ignore_errors=True)


@pytest.fixture(scope="session")
def spark():
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    session = get_spark("pytest")
    session.sparkContext.setLogLevel("ERROR")
    yield session
    session.stop()
