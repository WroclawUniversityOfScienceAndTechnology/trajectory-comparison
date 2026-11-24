import math

from rgb_compare.compare_positions import *
from rgb_compare.rgb_base import RgbError, RgbBaseData
from rgb_compare.rgb_data_parsing import *
from rgb_compare.rgb_data_parsing import RgbData
from rgb_compare.rgb_helpers import *
from scipy.optimize import curve_fit
from rgb_compare.rgb_filters import RgbFilters

from datetime import datetime


class Polynomials:
    @staticmethod
    def poly1(xy, *a):
        """
        2-variable polynomial of degree depending on a-params len
        """
        val = 0
        x, y = xy
        for i in range(len(a)):
            val += (a[i] * x ** i) + (a[i] * y ** i)
        return val

    @staticmethod
    def poly2(xy, *a):
        """
        2-variable polynomial of degree depending on a/2-params len
        """
        val = 0
        x, y = xy
        length = len(a)
        if length % 2 != 0:
            return 0
        half_len = int(length / 2)

        j = 0
        x_val = 1
        y_val = 1
        for i in range(length):
            if i == half_len:
                j = 0

            if i < half_len:
                x_val = (a[i] * x ** j)
            else:
                x_val = 1
            if i >= half_len:
                y_val = (a[i] * y ** j)
            else:
                y_val = 1

            j += 1

            val += x_val * y_val
        return val

    @staticmethod
    def poly3(xy, *a):
        """
        if p=q=len(a)/2 when p and q is poly degree
        sum(sum(a[i*(q+1)+j]x^i*y^j))
        """
        x, y = xy
        val = 0
        q = int(math.sqrt(len(a))) + 1
        for i in range(0, q):
            for j in range(0, q):
                # print('a_', i*((q-1)+1)+j)
                val += a[i * (q - 1) + j] * (x ** i) * (y ** j)
        return val

    @staticmethod
    def poly_single(x, *a):
        """
        2-variable polynomial of degree depending on a-params len
        """
        val = 0
        for i in range(len(a)):
            val += (a[i] * x ** i)
        return val


class PolyData(RgbBaseData):
    MAX_POLY_DEGREE = 7
    MIN_POLY_DEGREE = 3
    POLY_1 = 1
    POLY_2 = 2
    POLY_3 = 3

    def __init__(self, poly, **kwargs):
        super().__init__(**kwargs)
        self.a = []
        self.cov = []

        degree = kwargs.get('degree', PolyData.MAX_POLY_DEGREE)

        self.poly = poly
        if PolyData.MIN_POLY_DEGREE <= degree <= PolyData.MAX_POLY_DEGREE:
            self.degree = degree
        else:
            self.degree = PolyData.MAX_POLY_DEGREE

        self.params_no = kwargs.get('params_no', degree + 1)

    def getPoly(self):
        return self.poly

    def set(self, a, cov=[]):
        """
        set polynomial parameters list and covariance two dim list
        """
        self.a = a
        self.cov = cov

    def get(self, y):
        """
        :param y: can be list [1, 2, 3] or tuple([1,2,3],[1,2,3]) of list for multi-variables approximation
        """
        if self.poly:
            return self.poly(y, *self.a)
        else:
            return None

    def getInitialGuestList(self):
        """
        Number of parameters (which indirectly define degree of polynomial)
        """
        p = [0] * self.params_no
        return p


class PolyApprox:
    def __init__(self):
        pass

    @staticmethod
    def multiVarPolynomial(data, **kwargs):
        """
        Calculate polynomial params (a_0...a_n params) and covariance
        :param data: RgbData with x, y, z point lists of equal size
        :param kwargs:
            target_axis - axis 'c' which will be a result of function f(a,b)=c, {a,b,c} = {x,y,z}
            poly_type - polynomial type used for params calculation
            poly_deg - polynomial degree (max power of variables)
        :return: PolyData containing calculated params of the polynomial
        """
        target_axis = kwargs.get('target_axis', RgbData.AXIS_Z)
        poly_type = kwargs.get('poly_type', PolyData.POLY_1)
        poly_deg = kwargs.get('poly_deg', 6)
        poly_deg += 1  # we are counting from 0

        if not data:
            return None

        param_no = 0
        poly_data = None
        if poly_type == PolyData.POLY_2:
            param_no = poly_deg * 2
            poly_data = PolyData(poly=Polynomials.poly2, params_no=param_no, poly_deg=poly_deg)
        elif poly_type == PolyData.POLY_3:
            param_no = (poly_deg ** 2 - 1)
            poly_data = PolyData(poly=Polynomials.poly3, params_no=param_no, poly_deg=poly_deg)
        else:
            param_no = poly_deg
            poly_data = PolyData(poly=Polynomials.poly1, params_no=param_no, poly_deg=poly_deg)

        if target_axis == RgbData.AXIS_Z:
            params, covariance = curve_fit(f=poly_data.getPoly(),
                                           xdata=(data.x, data.y),
                                           ydata=data.z,
                                           p0=poly_data.getInitialGuestList(),
                                           bounds=(-10, 10))
        elif target_axis == RgbData.AXIS_Y:
            params, covariance = curve_fit(f=poly_data.getPoly(),
                                           xdata=(data.x, data.z),
                                           ydata=data.y,
                                           p0=poly_data.getInitialGuestList(),
                                           bounds=(-10, 10))
        elif target_axis == RgbData.AXIS_X:
            params, covariance = curve_fit(f=poly_data.getPoly(),
                                           xdata=(data.y, data.z),
                                           ydata=data.x,
                                           p0=poly_data.getInitialGuestList(),
                                           bounds=(-10, 10))
        else:
            return None

        poly_data.set(params, covariance)
        return poly_data

    @staticmethod
    def timePolynomial(data, **kwargs):
        """
        Calculate polynomial params (a_0...a_n params) and covariance
        :param data: RgbData with x, y, z, t point lists of equal size
        :param kwargs:
            target_axis - axis 'c' which will be a result of function f(a)=b, {a,b} = {t,z}
            poly_type - polynomial type used for params calculation
            poly_deg - polynomial degree (max power of variables)
        :return: PolyData containing calculated params of the polynomial
        """
        target_axis = kwargs.get('target_axis', RgbData.AXIS_Z)
        poly_deg = kwargs.get('poly_deg', 6)
        poly_deg += 1  # we are counting from 0

        if not data:
            return None

        param_no = poly_deg
        poly_data = PolyData(poly=Polynomials.poly_single, params_no=param_no, poly_deg=poly_deg)

        if target_axis == RgbData.AXIS_Z:
            params, covariance = curve_fit(f=poly_data.getPoly(),
                                           xdata=data.t,
                                           ydata=data.z,
                                           p0=poly_data.getInitialGuestList(),
                                           bounds=(-10, 10))
        elif target_axis == RgbData.AXIS_Y:
            params, covariance = curve_fit(f=poly_data.getPoly(),
                                           xdata=data.t,
                                           ydata=data.y,
                                           p0=poly_data.getInitialGuestList(),
                                           bounds=(-10, 10))
        elif target_axis == RgbData.AXIS_X:
            params, covariance = curve_fit(f=poly_data.getPoly(),
                                           xdata=data.t,
                                           ydata=data.x,
                                           p0=poly_data.getInitialGuestList(),
                                           bounds=(-10, 10))
        else:
            return None

        poly_data.set(params, covariance)

        return poly_data

    @staticmethod
    def combinePolyMultiError(data, poly_data, **kwargs):
        poly_err = RgbError(name=data.getName(), color=data.getColor())

        # dateTimeObj = datetime.now()
        # error per point calculation in compare to ideal pattern
        for i in range(len(data)):
            # for z axis
            err = abs(PolyApprox.poly3dAntiBisection(poly_data, data.x[i], data.y[i], data.z[i], **kwargs))
            poly_err.add(err)
            # TODO extend if needed for x nd y axis

        # dateTimeObj1 = datetime.now()
        # print("Time of error calculation:", dateTimeObj1-dateTimeObj)

        # filter the error data to avoid noise influence
        poly_err.error_list = RgbFilters.medianFilter(poly_err.error_list)
        return poly_err

    @staticmethod
    def combinePolyTimeError(data, poly_data, **kwargs):
        poly_err = RgbError(name=data.getName(), color=data.getColor())

        # error per time-point calculation in compare to ideal pattern
        for i in range(len(data)):
            # for z axis
            err = abs(data.z[i] - poly_data.get(data.t[i]))
            poly_err.add(err)
            # TODO extend if needed for x nd y axis

        # filter the error data to avoid noise influence
        poly_err.error_list = RgbFilters.medianFilter(poly_err.error_list)
        return poly_err

    @staticmethod
    def getApproxPolynomial(data, poly_data, **kwargs):
        """
        Get approximation of rgb data point list using calculated polynomial
        :param data: RgbData with x, y, z point lists of equal size
        :param poly_data: rgb PolyData containing info about polynomial parameters
        :return: approximated data in a form of RgbData
        """
        approx_type = kwargs.get('approx_type', 'poly')
        approx_data = RgbData(name=data.getName() + ' (' + approx_type + ')')
        data_len = len(data)
        for i in range(data_len):
            x, y, z = PolyApprox.getPolyValue(poly_data, data.x[i], data.y[i], data.z[i], **kwargs)
            approx_data.addPosition(x, y, z)
        return approx_data

    @staticmethod
    def getTimeApproxPolynomial(data, poly_data, **kwargs):
        """
        Get approximation of rgb data point list using calculated polynomial
        :param data: RgbData with x, y, z point lists of equal size
        :param poly_data: rgb PolyData containing info about polynomial parameters
        :return: approximated data in a form of RgbData
        """
        approx_type = kwargs.get('approx_type', 'poly')
        approx_data = RgbData(name=data.getName() + ' (' + approx_type + ')')
        data_len = len(data)
        for i in range(data_len):
            z, t = PolyApprox.getTimePolyValue(poly_data, data.t[i], **kwargs)
            approx_data.addPosition(0, 0, z, t)
        return approx_data

    @staticmethod
    def poly3dAntiBisection(poly_data, x_0, y_0, z_0, **kwargs):
        """
        Approximate solution of poly described as f(x,y)=0 on interval [(x,y)-delta,(x,y)+delta]
        by anti-bisection method. This method start from known points x_0,y_0 and with the step of delta
        is trying to find nearest point to on the approximated curve in compare to measured one
        :param poly_data: The function for which we are trying to approximate a solution f(x,y)=0.
        :param x_0: float point coordinate in the 3d space
        :param y_0: float point coordinate in the 3d space
        :param z_0: float point coordinate in the 3d space
        :param kwargs:
            delta: step for to of x and y i 3d space to get new values
            eps: max error allow to accept the solution
            distance: define area/plane of min error search. it is also
                      max number of iterations when looking for best solution
            x_off, y_off, z_off: offsets from chosen axis
        :return: acceptable error as number for approximated point in space
        """
        delta = kwargs.get('delta', 0.01)  # default is 1 mm
        eps = kwargs.get('eps', 0.05)  # default is 5 cm
        distance = kwargs.get('distance', 0.1)  # default is up to 10 cm from the measured point

        x, y, z = PolyApprox.getPolyValue(poly_data, x_0, y_0, z_0, **kwargs)
        min_err = RgbData.getDistance(x_0, x, y_0, y, z_0, z)
        # min_err = abs(z_0 - PolyApprox.getPolyError(poly_data, x_0, y_0, z_0, **kwargs))
        max_iter = int(distance / delta)
        d_x = 0
        err = [0] * 4

        for i in range(0, max_iter):
            d_y = 0
            for j in range(0, max_iter):

                # get error in making step to top, bottom, left and right in 2d layer using euclidean distance
                # after checking the average difference between this method and one base on z only
                # is ~3mm
                x, y, z = PolyApprox.getPolyValue(poly_data, x_0 + d_x, y_0 + d_y, z_0, **kwargs)
                err[0] = RgbData.getDistance(x_0, x, y_0, y, z_0, z)
                x, y, z = PolyApprox.getPolyValue(poly_data, x_0 + d_x, y_0 - d_y, z_0, **kwargs)
                err[1] = RgbData.getDistance(x_0, x, y_0, y, z_0, z)
                x, y, z = PolyApprox.getPolyValue(poly_data, x_0 - d_x, y_0 + d_y, z_0, **kwargs)
                err[2] = RgbData.getDistance(x_0, x, y_0, y, z_0, z)
                x, y, z = PolyApprox.getPolyValue(poly_data, x_0 - d_x, y_0 - d_y, z_0, **kwargs)
                err[3] = RgbData.getDistance(x_0, x, y_0, y, z_0, z)

                if min(err) < min_err:
                    min_err = min(err)
                if min_err <= eps:
                    # if the error if in acceptable level than stop
                    # otherwise is shall run all iterations
                    break
                d_y += delta
            d_x += delta

        return min_err

    @staticmethod
    def getPolyError(poly_data, x_0, y_0, z_0, **kwargs):
        target_axis = kwargs.get('target_axis', RgbData.AXIS_Z)
        x, y, z = PolyApprox.getPolyValue(poly_data, x_0, y_0, z_0, **kwargs)

        if target_axis == RgbData.AXIS_Z:
            err = abs(z - z_0)
        elif target_axis == RgbData.AXIS_Y:
            err = abs(y - y_0)
        elif target_axis == RgbData.AXIS_X:
            err = abs(x - x_0)
        return err

    @staticmethod
    def getPolyValue(poly_data, x, y, z, **kwargs):
        x_off = kwargs.get('x_off', 0)
        y_off = kwargs.get('y_off', 0)
        z_off = kwargs.get('z_off', 0)
        target_axis = kwargs.get('target_axis', RgbData.AXIS_Z)

        if target_axis == RgbData.AXIS_Z:
            z = poly_data.get((x + x_off, y + y_off))
        elif target_axis == RgbData.AXIS_Y:
            # using polynomial cause error/shift in yx axis
            y = poly_data.get((x + x_off, z + z_off))
        elif target_axis == RgbData.AXIS_X:
            # using polynomial cause error/shift in yx axis
            x = poly_data.get((y + y_off, z + z_off))
        return x, y, z

    @staticmethod
    def getTimePolyValue(poly_data, t, **kwargs):
        t_off = kwargs.get('t_off', 0)
        z = poly_data.get(t + t_off)
        return z, t
