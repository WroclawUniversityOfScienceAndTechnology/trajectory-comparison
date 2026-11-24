"""Validate recording compatibility against the original Medband samples."""

from pathlib import Path

import pytest

from rgb_compare.rgb_data_parsing import RgbDataParser


RECORDINGS = Path(__file__).parent / 'it' / 'test_plots'


@pytest.mark.parametrize(('filename', 'sample_count'), [
    ('movementRecording-1594855278.csv', 41),
    ('movementRecording-1594855285.csv', 50),
    ('movementRecording-1594855305.csv', 36),
    ('movementRecording-1594855312.csv', 52),
    ('movementRecording-1594855319.csv', 62),
    ('zly/movementRecording-1594888902.csv', 63),
])
def test_bundled_xyz_recordings(filename, sample_count):
    data = RgbDataParser.parseFileData(RECORDINGS / filename)

    assert len(data) == sample_count
    assert len(data.x) == len(data.y) == len(data.z) == len(data.t)
    assert data.t == list(range(sample_count))
    assert data.band_id == 'Default'


def test_recorded_timestamps_and_numeric_formats_are_preserved(tmp_path):
    recording = tmp_path / 'timed.med'
    recording.write_text(
        '\ufeffBand:,Medband\nPlacement:,Wrist\nX,Y,Z,t\n'
        '1e-3, -2.5, +3, 0\n2e-3, -2.4, +4, 17.5\n', encoding='utf-8'
    )

    data = RgbDataParser.parseFileData(recording)

    assert data.x == [0.001, 0.002]
    assert data.y == [-2.5, -2.4]
    assert data.z == [3.0, 4.0]
    assert data.t == [0.0, 17.5]
    assert data.band_id == 'Medband'
    assert data.placement == 'Wrist'


@pytest.mark.parametrize('content', [
    'This is a report, not a recording.\n',
    'X,Y,Z\n1,invalid,3\n',
    'X,Y,Z,t\n1,2,3\n',
    'X,Y,Z\n1,inf,3\n',
])
def test_invalid_recordings_raise_an_error_with_the_filename(tmp_path, content):
    recording = tmp_path / 'invalid.csv'
    recording.write_text(content)

    with pytest.raises(ValueError, match='invalid.csv'):
        RgbDataParser.parseFileData(recording)
