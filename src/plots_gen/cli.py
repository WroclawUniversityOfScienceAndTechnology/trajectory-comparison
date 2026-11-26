"""Additional commands on the existing trajectory-comparison entry point."""
from pathlib import Path
import argparse
import json
import sys


def pack_root():
    for candidate in [*Path(__file__).resolve().parents, Path.cwd(), Path.cwd().parent]:
        if (candidate/'trajectory-comparison/pyproject.toml').is_file():
            return candidate
        if candidate.name == 'trajectory-comparison' and (candidate/'pyproject.toml').is_file():
            return candidate.parent
    return None


def main(argv=None):
    from .figures import FIGURES
    root = pack_root()
    parser = argparse.ArgumentParser(prog='trajectory-comparison',description='Article figures and PHYTMO reproduction.')
    commands = parser.add_subparsers(dest='command',required=True)
    figures = commands.add_parser('figures',help='Generate article figures from packaged study evidence.')
    selection = figures.add_mutually_exclusive_group()
    selection.add_argument('--figures',nargs='+',choices=list(FIGURES),default=['5','6','7'],metavar='NUMBER',
                           help='Figure numbers 1–8 or S1 (default: 5 6 7).')
    selection.add_argument('--all',action='store_true',help='Generate Figures 1–8 and S1.')
    figures.add_argument('--list',action='store_true',help='List article figure numbers and exit.')
    figures.add_argument('--formats',nargs='+',choices=['svg','pdf','png'],default=['svg'],
                         help='Export formats (default: svg); photographs/original bitmap stay raster.')
    figures.add_argument('--output',type=Path,default=root/'figures/generated' if root else Path('out/article_figures'),
                         help='Output directory (default in pack: figures/generated).')
    figures.add_argument('--dpi',type=int,default=400,help='PNG resolution (default: 400; does not affect vector plots).')
    figures.add_argument('--phytmo-results',type=Path,
                         help='Use participant CSVs recomputed by phytmo analyse for Figure 8; default uses retained study tables.')
    phytmo = commands.add_parser('phytmo',help='Verify or reanalyse locally prepared original PHYTMO files.')
    actions = phytmo.add_subparsers(dest='action',required=True)
    for action,help_text in [('verify','Check archive and every original CSV against SHA-256 manifests.'),
                             ('analyse','Recompute optical scores, A, participant pairs and bootstrap intervals.')]:
        command = actions.add_parser(action,help=help_text)
        command.add_argument('--dataset-dir',type=Path,default=root/'PHYTMO' if root else Path('PHYTMO'),
                             help='Directory containing optical_selected.zip and its manifests.')
        if action=='analyse':
            command.add_argument('--output',type=Path,default=root/'results/phytmo' if root else Path('out/phytmo'),
                                 help='Directory for the newly computed CSVs and verification report.')
            command.add_argument('--points',nargs='+',type=int,choices=[101,201,401],default=[201],
                                 help='Uniform arc-length densities (default: 201). 101/401 are exploratory controls.')
            command.add_argument('--no-check-baseline',action='store_true',
                                 help='Skip comparisons with retained participant tables; default checks every generated row.')
    args = parser.parse_args(argv)
    try:
        if args.command=='figures':
            if args.list:
                for number,(stem,description) in FIGURES.items():
                    print(f'{number:>2}  {stem} — {description}')
                return 0
            if args.dpi<=0:
                parser.error('--dpi must be positive')
            from .figures import generate
            result = generate(list(FIGURES) if args.all else list(dict.fromkeys(args.figures)),
                              args.output,tuple(dict.fromkeys(args.formats)),args.dpi,args.phytmo_results)
            print(f'Figures and source-data manifest saved to {result}')
        else:
            from . import phytmo
            if args.action=='verify':
                print(json.dumps(phytmo.verify(args.dataset_dir),indent=2))
            else:
                result = phytmo.analyse(args.dataset_dir,args.output,args.points,not args.no_check_baseline)
                print(json.dumps(result,indent=2))
                print(f'PHYTMO results saved to {args.output.resolve()}')
    except (OSError,ValueError,RuntimeError,AssertionError,KeyError) as error:
        parser.error(str(error))
    return 0


if __name__=='__main__':
    sys.exit(main())
