#!/usr/bin/env python3
import sys
import argparse
import copy
from pathlib import Path

from rgb_compare.rgb_plot import RgbPlot
from rgb_compare.compare_positions import ComparePositions
from rgb_compare.rgb_data_parsing import RgbDataParser
from rgb_compare.rgb_helpers import RgbHelpers
from rgb_compare.poly_approx_multi import PolyApprox
from rgb_compare.rgb_base import RgbData, RgbError


class RgbCmp:
    """
    Base on recorded data from RGB Band:
    -calculate polynomial approximation of ideal movement (ideal data) using mean square method and various functions
    -calculate error of measured data in compare to ideal data
    -plot real movement data
    -plot error comparison separately for each comparison methods
    -print error statistics data to the file such as odw_err, odww_err, etc
    """
    def __init__(self, **kwargs):
        self.ideal_path = kwargs.get('ideal_path', '')
        self.measured_paths = kwargs.get('measured_paths') or []
        self.output_path = kwargs.get('output_path', '')
        if self.measured_paths:
            self.colors = RgbError.getUniqueColors(len(self.measured_paths))
        self.ideal_data = []

        if self.ideal_path != '':
            self.ideal_data = RgbDataParser.parseFileData(self.ideal_path, ideal=True)
            self._rgbSetColor(self.ideal_data)

    def _rgbSetColor(self, rgb_data):
        if rgb_data.isIdeal():
            rgb_data.setColor('black')
        else:
            rgb_data.setColor(self.colors, self.measured_paths.index(rgb_data.getPath()))

    def _getRgbDataByPath(self, file_path):
        rgb_data = RgbDataParser.parseFileData(file_path)
        self._rgbSetColor(rgb_data)
        return rgb_data

    def plotInputRgbData(self, title=''):
        """
        Plot real measured data from file together with ideal movement for visual comparison
        """
        rgb_plot = RgbPlot(title=title, position=111, projection='3d')
        if self.ideal_data:
            rgb_plot.addRgbBaseDataToPlot(self.ideal_data)

        if not self.measured_paths:
            return rgb_plot

        if len(self.measured_paths) > 0:
            for file_path in self.measured_paths:
                rgb_data = self._getRgbDataByPath(file_path)
                # omit comparing same files
                if Path(rgb_data.getPath()).resolve() == Path(self.ideal_path).resolve():
                    continue
                rgb_plot.addRgbDataSetToPlot(rgb_data)
        return rgb_plot

    @staticmethod
    def plotRgbData(*rgb_data_list, title=''):
        """
        Plot
        :param rgb_data_list: list of RgbData to be plotted
        :param title: title of the plot
        :return: handle to rgb_plot
        """
        rgb_plot = RgbPlot(title=title, position=111, projection='3d')

        if len(rgb_data_list) > 0:
            for rgb_data in rgb_data_list:
                # omit comparing same files
                rgb_plot.addRgbDataSetToPlot(rgb_data)
        return rgb_plot

    @staticmethod
    def plotTimeRgbData(*rgb_data_list, title=''):
        """
        Plot
        :param rgb_data_list: list of RgbData to be plotted
        :param title: title of the plot
        :return: handle to rgb_plot
        """
        rgb_plot = RgbPlot(title=title, position=111, projection=None)

        if len(rgb_data_list) > 0:
            for rgb_data in rgb_data_list:
                # omit comparing same files
                rgb_plot.addTimeRgbDataSetToPlot(rgb_data)
        return rgb_plot

    @staticmethod
    def plotErrorList(error_list, title=''):
        """
        Plot
        :param error_list: list of RgbError to be plotted
        :param title: title of the plot
        :return: handle to rgb_plot
        """
        rgb_plot_error = RgbPlot(title=title, position=111, projection=None)

        for err in error_list:
            if len(err) < 1:
                continue
            rgb_plot_error.addRgbBaseDataToPlot(err)

        return rgb_plot_error

    @staticmethod
    def outputErrorList(error_list):
        """
        Generate error list statistics in textul form
        :param error_list: list of RgbError to be plotted
        :return: string with error statistics
        """
        output = ''
        for err in error_list:
            if len(err) < 1:
                continue
            output += str(err) + '\n'
        return output

    def multiDimPolynomialCmp(self, **kwargs):
        """
        Used polynomial approximation to compare ideal and measured data
        """
        rgb_error_list = []
        poly_data = PolyApprox.multiVarPolynomial(self.ideal_data, **kwargs)

        if self.measured_paths:
            for file_path in self.measured_paths:
                rgb_data = self._getRgbDataByPath(file_path)
                # omit comparing same files
                if Path(rgb_data.getPath()).resolve() == Path(self.ideal_path).resolve():
                    continue

                rgb_error_list.append(
                    PolyApprox.combinePolyMultiError(rgb_data,
                                                     poly_data,
                                                     xz_w=1,
                                                     yz_w=1,
                                                     xy_w=1,
                                                     target_axis=RgbData.AXIS_Z))

        poly_ideal_data = copy.deepcopy(PolyApprox.getApproxPolynomial(self.ideal_data, poly_data))
        return rgb_error_list, poly_ideal_data

    def timePolynomialCmp(self, **kwargs):
        """
        Used polynomial approximation to compare ideal and measured data
        """
        rgb_error_list = []
        poly_data = PolyApprox.timePolynomial(self.ideal_data, **kwargs)

        if self.measured_paths:
            for file_path in self.measured_paths:
                rgb_data = self._getRgbDataByPath(file_path)
                # omit comparing same files
                if Path(rgb_data.getPath()).resolve() == Path(self.ideal_path).resolve():
                    continue

                rgb_error_list.append(
                    PolyApprox.combinePolyTimeError(rgb_data,
                                                     poly_data,
                                                     xz_w=1,
                                                     yz_w=1,
                                                     xy_w=1,
                                                     target_axis=RgbData.AXIS_Z))

        poly_ideal_data = copy.deepcopy(PolyApprox.getTimeApproxPolynomial(self.ideal_data, poly_data))
        return rgb_error_list, poly_ideal_data

    def euclideanCompare(self):
        """
        Used euclidean distance in 3d to compare ideal and measured data
        """
        rgb_error_list = []

        if self.measured_paths:
            for file_path in self.measured_paths:
                rgb_data = self._getRgbDataByPath(file_path)
                # omit comparing same files
                if Path(rgb_data.getPath()).resolve() == Path(self.ideal_path).resolve():
                    continue

                rgb_error_list.append(
                    ComparePositions.compareData(rgb_data, self.ideal_data))

        return rgb_error_list

    def fullRgbCmp(self, **kwargs):
        """
        Calculate errors and plot the data
        """
        out_data = RgbError.printHeader() + '\n'
        plot = kwargs.get('plot', False)
        plot_error = kwargs.get('plot_error', False)
        # to have same color on the real and error plots
        if plot:
            self.plotInputRgbData(title='Real data')

        # PATH calculation and error
        rgb_error_list, poly_ideal_data2 = self.multiDimPolynomialCmp(poly_deg=kwargs['poly_deg'], poly_type=3)
        title = 'Polynomial 3 ' + str(kwargs['poly_deg']) + '-deg error '
        poly_ideal_data2.setName(title)
        poly_ideal_data2.setColor('green')
        if plot_error and (self.measured_paths is not None):
            self.plotErrorList(rgb_error_list, title=title)

        out_data += title
        out_data += RgbCmp.outputErrorList(rgb_error_list) + '\n'

        rgb_error_list = self.euclideanCompare()
        title = 'Euclidean error '
        if plot_error and self.measured_paths:
            self.plotErrorList(rgb_error_list, title='Euclidean error')

        out_data += title
        out_data += RgbCmp.outputErrorList(rgb_error_list) + '\n'

        if plot:
            self.plotRgbData(self.ideal_data,
                             poly_ideal_data2,
                             title='Approximation')

        # TRAJECTORY - time calculation
        rgb_error_list, poly_ideal_data = self.timePolynomialCmp(poly_deg=kwargs['poly_deg'])
        title = 'Time poly ' + str(kwargs['poly_deg']) + '-deg error '
        poly_ideal_data.setName(title)
        poly_ideal_data.setColor('green')
        if plot_error and self.measured_paths:
            self.plotErrorList(rgb_error_list, title=title)
        out_data += title
        out_data += RgbCmp.outputErrorList(rgb_error_list) + '\n'
        if plot:
            self.plotTimeRgbData(self.ideal_data,
                             poly_ideal_data,
                             title='Time Approximation')

        print(out_data)
        RgbHelpers.saveDataFile(self.output_path, out_data)

        if plot or plot_error:
            RgbPlot.showPlot()


def main(argv=None):
    """Compare Medband recordings and write an error statistics report."""
    parser = argparse.ArgumentParser(
        description='Compare movement trajectories recorded with the Medband system.'
    )
    parser.add_argument('-q', '--qhelp', action='help', help='Show this help message and exit.')
    parser.add_argument(
        '-a', '--run_all',
        action='store_true',
        default=False,
        dest='run_all',
        help='Calculate errors and show both trajectory and error plots.'
    )

    parser.add_argument('-i', '--ideal_pattern', dest='ideal_pattern', required=True,
                        help='Path to the reference movement recording (.csv or .med).')

    measured = parser.add_mutually_exclusive_group(required=True)
    measured.add_argument('-m', '--measured_pattern', dest='measured_pattern', action='append',
                          help='Path to a measured recording; repeat for multiple recordings.')

    measured.add_argument('-d', '--measured_pattern_dir', dest='measured_pattern_dir',
                          help='Recursively compare .csv and .med recordings in this directory.')

    parser.add_argument('-g', '--poly_deg', dest='poly_deg',
                        help='Polynomial degree (default: 6).', type=int, choices=range(1, 8), default=6)

    parser.add_argument('-p', '--plot', dest='plot', default=False, action='store_true',
                        help='Plot pattern of the movement.')

    parser.add_argument('-e', '--plot_error', dest='plot_error', default=False, action='store_true',
                        help='Plot Error data')

    parser.add_argument('-o', '--output', dest='output',
                        help='Output report file (default: out/compare_1.csv).', default='out/compare_1.csv')

    args = parser.parse_args(argv)
    ideal_path = Path(args.ideal_pattern).expanduser().resolve()
    if not ideal_path.is_file():
        parser.error(f'Reference recording does not exist: {ideal_path}')

    if args.measured_pattern_dir:
        directory = Path(args.measured_pattern_dir).expanduser().resolve()
        if not directory.is_dir():
            parser.error(f'Measured recording directory does not exist: {directory}')
        measured_paths = RgbDataParser.getRgbDataPathWalkTree(directory)
    else:
        measured_paths = [str(Path(path).expanduser().resolve()) for path in args.measured_pattern]
        for path in measured_paths:
            if not Path(path).is_file():
                parser.error(f'Measured recording does not exist: {path}')

    measured_paths = list(dict.fromkeys(
        path for path in measured_paths if Path(path).resolve() != ideal_path
    ))
    if not measured_paths:
        parser.error('No measured recordings to compare after excluding the reference recording.')

    output_path = Path(args.output).expanduser().resolve()
    input_paths = {ideal_path, *(Path(path).resolve() for path in measured_paths)}
    if output_path in input_paths:
        parser.error('The output report must not overwrite an input recording.')

    try:
        rgb_cmp = RgbCmp(ideal_path=str(ideal_path), measured_paths=measured_paths,
                         output_path=str(output_path))
        rgb_cmp.fullRgbCmp(plot=args.plot or args.run_all,
                          plot_error=args.plot_error or args.run_all, poly_deg=args.poly_deg)
    except (OSError, ValueError, RuntimeError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
