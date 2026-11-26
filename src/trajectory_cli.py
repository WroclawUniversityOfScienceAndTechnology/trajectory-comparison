"""Route article commands while preserving the original comparison entry point.

The rgb_compare library and compare_mod remain unchanged. Plot-specific
Matplotlib setup is loaded only for the figures/phytmo command branches.
"""
import sys


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in {'figures', 'phytmo'}:
        from plots_gen.cli import main as plots_main
        return plots_main(args)
    from compare_mod import main as compare_main
    return compare_main(args)


if __name__ == '__main__':
    sys.exit(main())
