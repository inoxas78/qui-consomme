import pytest


@pytest.fixture(autouse=True)
def _custom(recorder_mock, enable_custom_integrations):
    yield


@pytest.fixture(autouse=True)
def www(hass, tmp_path):
    """The www folder of the test, never the one of the test library."""
    real, folder = hass.config.path, tmp_path / "www"
    folder.mkdir()
    hass.config.path = lambda *p: str(tmp_path.joinpath(*p)) if p and p[0] == "www" else real(*p)
    return folder
