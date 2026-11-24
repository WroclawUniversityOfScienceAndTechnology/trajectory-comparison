import matplotlib.pyplot as plt
from rgb_compare.rgb_data_parsing import *


class RgbPlot:
    """
    Plot 3D chart for sensor position in time presentation
    """

    def __init__(self, **kwargs):
        self.projection = kwargs.get('projection', None)
        title = kwargs.get('title', 'Plot')
        position = kwargs.get('position', 111)
        self.fig = plt.figure(figsize=(8, 8))

        self.ax = self.fig.add_subplot(position, projection=self.projection)
        self.ax.autoscale(enable=True)
        self.ax.set_title(title)

    def addRgbBaseDataToPlot(self, data, **kwargs):
        if self.projection == '3d':
            self.addRgbDataSetToPlot(data, **kwargs)
        else:
            self.addRgbErrorSetToPlot(data, **kwargs)

    def addRgbDataSetToPlot(self, rgb_data, **kwargs):
        """
        Add rgb data to be plot on single chart
        """
        is_ideal = kwargs.get('is_ideal', False)
        kwargs['name'] = kwargs.get('name', rgb_data.getName())
        if is_ideal is True:
            kwargs['name'] += " (ideal path)"

        kwargs['color'] = rgb_data.getColor()
        # plot the data
        self._plot3dData(
            rgb_data.x,
            rgb_data.y,
            rgb_data.z,
            **kwargs)
        self.ax.set_xlabel('X axis [m]')
        self.ax.set_ylabel('Y axis [m]')
        self.ax.set_zlabel('Z axis [m]')
        self.ax.legend()

    def addTimeRgbDataSetToPlot(self, rgb_data, **kwargs):
        """
        Add time rgb data to be plot on single chart
        """
        is_ideal = kwargs.get('is_ideal', False)
        kwargs['name'] = kwargs.get('name', rgb_data.getName())
        if is_ideal is True:
            kwargs['name'] += " (ideal path)"

        kwargs['color'] = rgb_data.getColor()
        # plot the data
        self._plotData(
            rgb_data.z,
            rgb_data.t,
            **kwargs)
        self.ax.set_xlabel('Time / sample index')
        self.ax.set_ylabel('Distance [m]')
        self.ax.legend()

    def addRgbErrorSetToPlot(self, rgb_error, **kwargs):
        """
        Add rgb data to be plot on single chart
        """
        is_ideal = kwargs.get('is_ideal', False)
        kwargs['name'] = kwargs.get('name', rgb_error.getName())
        if is_ideal is True:
            kwargs['name'] += " (ideal path)"

        kwargs['color'] = rgb_error.getColor()
        # plot the data
        self._plotData(
            rgb_error.error_list,
            **kwargs)
        # Show the plot
        self.ax.set_xlabel('Point number')
        self.ax.set_ylabel('Error Distance in [m]')
        self.ax.legend()

    def _plot3dData(self, x, y, z, **kwargs):
        name = kwargs.get('name', 'default')
        color = kwargs.get('color', 'black')
        self.ax.plot(xs=x, ys=y, zs=z, label=name, color=color)

    def _plotData(self, y, x=None, **kwargs):
        name = kwargs.get('name', 'default')
        color = kwargs.get('color', 'black')
        if not x:
            x = list(range(0, len(y)))
        self.ax.plot(x, y, label=name, color=color)

    @staticmethod
    def showPlot():
        # Show the plot
        plt.show()


class RgbPlotError:
    """
    Plot 2D chart for error presentation
    """

    def __init__(self):
        plt.figure()

    def __del__(self):
        plt.close()

    @staticmethod
    def showError():
        plt.show()

    def addErrorDataToPlot(self, data):
        self._plotData(data)

    def _plotData(self, data):
        x = list(range(0, len(data)))
        plt.plot(x, data.getList(), label=data.getName(), color=data.getColor())
        plot_backend = plt.get_backend()
        plt.legend(loc='upper right')
