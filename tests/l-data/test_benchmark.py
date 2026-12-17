import pandas as pd
import pytest

from loans.data import benchmark


def test_excludes_personal_columns():
    frame = pd.DataFrame({k: [0, 1] for k in ["ID", "AGE", "SEX", "MARRIAGE", "EDUCATION",
                                              *benchmark.INPUTS, "default payment next month"]})
    x, y = benchmark.select(frame)
    assert len(x.columns) == 19
    assert not set(x) & {"ID", "AGE", "SEX", "EDUCATION", "MARRIAGE", y.name}
    assert y.tolist() == [0, 1]
    with pytest.raises(ValueError):
        benchmark.select(frame.assign(PAY_0=float("nan")))


def test_pinned_source(tmp_path):
    source = tmp_path / "bad.zip"
    source.write_bytes(b"wrong dataset")
    with pytest.raises(ValueError, match="digest"):
        benchmark.read(source)
