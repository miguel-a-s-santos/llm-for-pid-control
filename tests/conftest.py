import pytest

from pid.plant import benchmark_plants


@pytest.fixture(scope="session")
def plants():
    return benchmark_plants()
