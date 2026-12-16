import ru_testdata


def test_version_is_exposed() -> None:
    assert ru_testdata.__version__ == "0.0.0-red"
