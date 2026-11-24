"""Read Medband CSV recordings, with optional recorded timestamps."""

import csv
import math
from pathlib import Path

from rgb_compare.rgb_base import RgbData


class RgbDataParser:
    @staticmethod
    def parseFileData(file_path, **kwargs):
        """Read X,Y,Z[,t]; use the zero-based sample index when t is absent."""
        file_path = Path(file_path)
        rgb_data = RgbData(
            name=kwargs.get('name', file_path.name),
            path=str(file_path),
            ideal=kwargs.get('ideal', False),
        )
        metadata = {
            'Band:': rgb_data.setBandId,
            'Placement:': rgb_data.setPlacement,
            'Coefficients:': rgb_data.setCoefficients,
            'Quality:': rgb_data.setQuality,
        }
        columns = None
        with file_path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.reader(handle, skipinitialspace=True)
            for row in reader:
                values = [cell.strip() for cell in row]
                if not any(values):
                    continue
                if columns is None:
                    if values[0] in metadata:
                        metadata[values[0]](','.join(values[1:]).rstrip(','))
                        continue
                    if values in (['X', 'Y', 'Z'], ['X', 'Y', 'Z', 't']):
                        columns = len(values)
                    continue
                if len(values) != columns:
                    raise ValueError(
                        f'{file_path}:{reader.line_num}: expected {columns} numeric columns.'
                    )
                try:
                    coordinates = [float(value) for value in values]
                except ValueError as error:
                    raise ValueError(
                        f'{file_path}:{reader.line_num}: invalid numeric recording data.'
                    ) from error
                if not all(math.isfinite(value) for value in coordinates):
                    raise ValueError(
                        f'{file_path}:{reader.line_num}: recording values must be finite.'
                    )
                if columns == 3:
                    coordinates.append(float(len(rgb_data)))
                rgb_data.addPosition(*coordinates)

        if not rgb_data:
            raise ValueError(f'{file_path}: no samples found; expected an X,Y,Z or X,Y,Z,t header.')
        return rgb_data

    @staticmethod
    def getRgbDataPathWalkTree(path):
        """Find CSV and MED recordings recursively in a stable order."""
        return sorted(
            str(file_path.resolve())
            for file_path in Path(path).rglob('*')
            if file_path.is_file() and file_path.suffix.lower() in {'.csv', '.med'}
        )
