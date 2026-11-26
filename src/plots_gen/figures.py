"""Figure selection, vector export and per-run provenance."""
from pathlib import Path
from datetime import datetime, timezone
import importlib.metadata
import shutil
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .dataio import StudyData, DATA, sha256, write_csv, write_json

FIGURES = {
    '1': ('Figure_1_system', 'Hardware photograph, placements and processing schematic'),
    '2': ('Figure_2_historical_fit', 'Unchanged original report polynomial-fit bitmap'),
    '3': ('Figure_3_recorded_exercises', 'Recorded wrist trajectories for all four exercises'),
    '4': ('Figure_4_reference', 'Prescribed-reference and registration sensitivity'),
    '5': ('Figure_5_methods', 'Representation A distributions and additive extrapolation'),
    '6': ('Figure_6_direction', 'Complete reference-wise directional A matrix'),
    '7': ('Figure_7_sensitivity', 'Processing effects across 81 matched A cells'),
    '8': ('Figure_8_external', 'PHYTMO participant-level paired direction changes'),
    'S1': ('Figure_S1_recorded_direction_examples', 'Recorded favourable and adverse examples'),
}


class FigureWriter:
    def __init__(self, output, formats, dpi=400):
        self.output = Path(output).resolve()
        self.formats = formats
        self.dpi = dpi
        self.artifacts = {}

    def _record(self, path):
        self.artifacts[str(path.relative_to(self.output))] = sha256(path)

    def save(self, fig, name):
        for extension in self.formats:
            path = self.output / (name + '.' + extension)
            metadata = {'Date': None} if extension == 'svg' else (
                {'CreationDate': None, 'ModDate': None} if extension == 'pdf' else {})
            fig.savefig(path, bbox_inches='tight', facecolor='white', dpi=self.dpi,
                        metadata=metadata)
            self._record(path)
        plt.close(fig)

    def table(self, name, rows):
        path = self.output / name
        write_csv(path, rows)
        self._record(path)

    def json(self, name, obj):
        path = self.output / name
        write_json(path, obj)
        self._record(path)

    def copy_original(self, source, name):
        path = self.output / name
        shutil.copyfile(source, path)
        self._record(path)


def generate(selected, output, formats=('svg',), dpi=400, phytmo_results=None):
    from . import context_plots, result_plots
    output = Path(output).resolve()
    # Reject input locations before making files, including attempts to overwrite
    # the optical archive or recomputed PHYTMO inputs with generated output.
    if output == DATA or DATA in output.parents:
        raise ValueError('Figure output must be outside the packaged source data')
    if phytmo_results and output == Path(phytmo_results).resolve():
        raise ValueError('Use a separate figure output directory from PHYTMO analysis inputs')
    output.mkdir(parents=True, exist_ok=True)
    data = StudyData(phytmo_results=phytmo_results)
    writer = FigureWriter(output,formats,dpi)
    functions = {
        '1':context_plots.system, '2':context_plots.historical,
        '3':context_plots.recorded_exercises, '4':result_plots.reference,
        '5':result_plots.methods, '6':result_plots.direction,
        '7':result_plots.sensitivity, '8':result_plots.external,
        'S1':context_plots.direction_examples,
    }
    style = {
        'font.family':'DejaVu Sans', 'font.size':9, 'pdf.fonttype':42,
        'svg.fonttype':'none', 'svg.hashsalt':'trajectory-plots',
        'axes.spines.top':False, 'axes.spines.right':False,
    }
    with plt.rc_context(style):
        try:
            for number in selected:
                print(f'Generating Figure {number}: {FIGURES[number][1]}',flush=True)
                functions[number](data,writer)
        finally:
            plt.close('all')
    scripts = {p.name:sha256(p) for p in sorted(Path(__file__).parent.glob('*.py'))}
    write_json(output / 'generation_manifest.json', dict(
        created_utc=datetime.now(timezone.utc).isoformat(), figures=selected,
        formats=list(formats), png_dpi=dpi,
        python=sys.version, dependencies={name:importlib.metadata.version(name) for name in ['numpy','scipy','matplotlib']},
        input_sha256=data.used, script_sha256=scripts, output_sha256=writer.artifacts,
        phytmo_source='recomputed participant tables' if phytmo_results else 'retained verified study outputs',
        vector_note='Figures 3–8/S1 are vectors in SVG/PDF, including Figure 6 heatmap cells. '
                    'Figure 1 embeds the authentic photograph; Figure 2 embeds the historical bitmap.',
        scope='Replotting retained observations/results; no new measurements or refitting of the historical bitmap',
    ))
    return output
