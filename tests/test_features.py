import numpy as np
import pytest

from pricecast.features import assert_point_in_time, make_features


def test_features_are_point_in_time(y):
    assert_point_in_time(make_features, y)


def test_leaky_feature_is_caught(y):
    def leaky(s):
        f = make_features(s)
        f["tomorrow"] = np.log(s.shift(-1) / s)  # peeks one day ahead
        return f

    with pytest.raises(AssertionError, match="look-ahead"):
        assert_point_in_time(leaky, y)


def test_full_sample_scaling_is_caught(y):
    def leaky(s):
        f = make_features(s)
        return (f - f.mean()) / f.std()  # statistics from the whole sample

    with pytest.raises(AssertionError):
        assert_point_in_time(leaky, y)
