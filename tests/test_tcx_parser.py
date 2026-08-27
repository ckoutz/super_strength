import io

from utils import tcx_parser


NS = "http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"


def trackpoint(time, hr=None, cadence=None, altitude=None, distance=None):
    values = [f"<Time>{time}</Time>"]
    if hr is not None:
        values.append(f"<HeartRateBpm><Value>{hr}</Value></HeartRateBpm>")
    if cadence is not None:
        values.append(f"<Cadence>{cadence}</Cadence>")
    if altitude is not None:
        values.append(f"<AltitudeMeters>{altitude}</AltitudeMeters>")
    if distance is not None:
        values.append(f"<DistanceMeters>{distance}</DistanceMeters>")
    return f"<Trackpoint>{''.join(values)}</Trackpoint>"


def tcx(*trackpoints):
    return (
        f'<TrainingCenterDatabase xmlns="{NS}"><Activities><Activity>'
        f"<Lap>{''.join(trackpoints)}</Lap></Activity></Activities>"
        "</TrainingCenterDatabase>"
    )


def test_parse_tcx_rejects_malformed_and_empty_files():
    assert tcx_parser.parse_tcx(io.StringIO("<not xml")) is None
    assert tcx_parser.parse_tcx(io.StringIO(tcx())) is None
    one_time = tcx(trackpoint("2025-01-01T00:00:00Z"), trackpoint("garbage"))
    assert tcx_parser.parse_tcx(io.StringIO(one_time)) is None


def test_parse_tcx_extracts_metrics_from_multiple_trackpoints():
    content = tcx(
        trackpoint("2025-01-01T00:00:00Z", 100, 80, 10, 0),
        trackpoint("2025-01-01T00:01:00Z", 110, 90, 12, 1000),
        trackpoint("2025-01-01T00:02:00Z", 120, 100, 11, 2000),
        trackpoint("2025-01-01T00:03:00Z", 130, 110, 15, 3000),
    )
    result = tcx_parser.parse_tcx(io.StringIO(content))
    assert result == {
        "duration_sec": 180.0,
        "distance_m": 3000.0,
        "avg_hr": 115.0,
        "max_hr": 130.0,
        "avg_cadence": 95.0,
        "elevation_gain_m": 6.0,
        "pace_min_per_km": 1.0,
        "hr_drift": 0.1905,
    }


def test_parse_tcx_skips_garbage_and_uses_zero_metric_fallbacks():
    content = tcx(
        trackpoint("2025-01-01T00:00:00Z", "bad", "bad", "bad", "bad"),
        trackpoint("2025-01-01T00:01:00Z", None, None, None, None),
    )
    result = tcx_parser.parse_tcx(io.StringIO(content))
    assert result["duration_sec"] == 60.0
    assert result["distance_m"] == 0.0
    assert result["pace_min_per_km"] == 0
    assert result["avg_hr"] == result["max_hr"] == result["hr_drift"] == 0
    assert result["avg_cadence"] == result["elevation_gain_m"] == 0


def test_parse_tcx_with_one_heart_rate_uses_zero_drift():
    content = tcx(
        trackpoint("2025-01-01T00:00:00Z", 100),
        trackpoint("2025-01-01T00:01:00Z"),
    )
    assert tcx_parser.parse_tcx(io.StringIO(content))["hr_drift"] == 0


def test_load_tcx_from_upload_delegates_and_handles_bad_objects(monkeypatch):
    expected = {"duration_sec": 1}
    monkeypatch.setattr(tcx_parser, "parse_tcx", lambda uploaded: expected)
    assert tcx_parser.load_tcx_from_upload(object()) == expected

    def fail(_):
        raise ValueError("bad upload")

    monkeypatch.setattr(tcx_parser, "parse_tcx", fail)
    assert tcx_parser.load_tcx_from_upload(object()) is None
