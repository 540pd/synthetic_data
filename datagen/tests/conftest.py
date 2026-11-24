"""Shared test setup.

Raw-layer tests build subsets of the profiles into data/sample (the real output paths). Once the session ends, the
full sample is rebuilt so the working tree always holds every profile, consistent with the harmonized, curated and
golden layers the pipeline test produced from the full build.
"""
import pytest

from datagen.build import build


@pytest.fixture(scope="session", autouse=True)
def restore_full_sample():
    yield
    build(None, quiet=True)
