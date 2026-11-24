import colorsys
import math


class RgbBaseData:
    MAX_COLOR_NO = 20
    MAX = 10
    MIN_ELEMENT_NO = 10

    def __init__(self, **kwargs):
        self.color = kwargs.get('color', 'black')
        self.name = kwargs.get('name', 'default')
        self.ideal = kwargs.get('ideal', False)

    def setColor(self, colors, idx=0):
        if isinstance(colors, (list,)):
            if len(colors) > idx:
                self.color = colors[idx]
                return idx + 1
        else:
            self.color = colors

        return 0

    def getColor(self):
        return self.color

    def setName(self, param):
        self.name = param

    def getName(self):
        return self.name

    def isIdeal(self):
        return self.ideal

    @staticmethod
    def getUniqueColors(color_no):
        if color_no > RgbError.MAX_COLOR_NO:
            color_no = RgbError.MAX_COLOR_NO
        hsv_tuples = [(x * 1.5 / color_no, 0.8, 0.8) for x in range(color_no)]
        return list(map(lambda x: colorsys.hsv_to_rgb(*x), hsv_tuples))  # RGB_tuples


class RgbError(RgbBaseData):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.error_list = []
        # set movements planes weight - importance for chosen movement
        self.weight = kwargs.get('weight', 10)
        self.boundary = kwargs.get('boundary', 0.15)

    def __len__(self):
        return len(self.error_list)

    def __str__(self):
        round_val = 4
        return self.name + ';' + str(round(self.getMean(), round_val)) + '; ' \
               + str(round(self.getMeanWeight(), round_val)) + ';' \
               + str(round(self.getMax(), round_val)) + ';' + str(round(self.getMin(), round_val)) + ';' \
               + str(len(self)) + ';'

    @staticmethod
    def printHeader():
        return 'name;eps_odw[m];eps_odww[m];max_err[m];min_err[m];cmp_no;'

    def getData(self):
        """
        Get RgbError dat in a form of dictionary
        """
        dict = {'name': self.name,
                'eps_odw': self.getMean(),
                'eps_odw': self.getMean(),
                'eps_odww': self.getMeanWeight(),
                'max_err': self.getMax(),
                'min_err': self.getMin(),
                'cmp_no': len(self)
                }
        return dict

    def add(self, err):
        self.error_list.append(err)

    def copyError(self, error_list):
        self.error_list = error_list.copy()

    def getMax(self):
        return max(self.error_list)

    def getMin(self):
        return min(self.error_list)

    def getList(self):
        return self.error_list

    def getMean(self):
        """
        Calculate mean of the measured path error as eps_odw
        :return: mean error value or 10 if error is greater than 10
        """
        final_err = 0
        length = (len(self))
        if length < 1:
            return -1

        for i in range(length):
            final_err += self.error_list[i]

        try:
            return final_err / length
        except ZeroDivisionError as e:
            print("getMean error: " + str(e))
            return RgbBaseData.MAX

    def getMeanWeight(self):
        """
        Calculate mean weight of the measured path error as eps_odww
        :return: mean weight error value or 10 if error is greater than 10
        """
        final_err = 0
        length = (len(self))
        if length < 1:
            return -1

        weight = 0
        for i in range(length):
            if self.error_list[i] > self.boundary:
                final_err += self.weight * self.error_list[i]
                weight += self.weight
            else:
                final_err += self.error_list[i]
                weight += 1
        try:
            return final_err / weight
        except ZeroDivisionError as e:
            print("getMeanWeight error: " + str(e))
            return RgbBaseData.MAX


class RgbData(RgbBaseData):
    """
    The measurement types
    """
    AXIS_X = 'x'
    AXIS_Y = 'y'
    AXIS_Z = 'z'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.x = []  # x axis data in form of point list
        self.y = []  # y axis data in form of point list
        self.z = []  # z axis data in form of point list
        self.t = []  # t axis as time data in form of relative time list

        self.band_id = kwargs.get('band_ids', 'default')
        self.placement = kwargs.get('placement', 'default')
        self.coefficients = []
        self.quality = kwargs.get('quality', 'default')
        self.path = kwargs.get('path', '')  # path to the data file
        self.dist_error = []  # distance error
        self.time = 0  # time in which full movement was performed

    def __len__(self):
        if len(self.x) == len(self.y) == len(self.z):
            return len(self.x)
        else:
            return 0

    def getStart(self):
        return self.x[0], self.y[0], self.z[0]

    def getEnd(self):
        return self.x[-1], self.y[-1], self.z[-1]

    def getPath(self):
        return self.path

    def setDistError(self, self_idx, target_idx, param, **kwargs):
        compare = kwargs.get('compare', False)
        if compare:
            if self.dist_error[self_idx] < param:
                self.dist_error[self_idx] = param

    def addPosition(self, x, y, z, t=0):
        self.x.append(x)
        self.y.append(y)
        self.z.append(z)
        self.t.append(t)

    def setQuality(self, param):
        self.quality = param

    def setCoefficients(self, param):
        self.coefficients = param

    def setPlacement(self, param):
        self.placement = param

    def setBandId(self, param):
        self.band_id = param

    def __str__(self):
        return '[{0},{1},{2},{3},{4}]'.format(str(self.band_id), str(self.band_id), str(self.placement),
                                              str(self.coefficients), str(self.quality))

    @staticmethod
    def getDistance(x1, x2, y1, y2, z1, z2):
        """
        Get distance between points in 3d space
        :param x1:
        :param x2:
        :param y1:
        :param y2:
        :param z1:
        :param z2:
        :return:
        """
        val = math.sqrt(math.pow(x1 - x2, 2) + math.pow(y1 - y2, 2) + math.pow(z1 - z2, 2))
        return val
