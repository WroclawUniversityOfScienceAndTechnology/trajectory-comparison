import math
from rgb_compare.rgb_base import RgbError, RgbData
from rgb_compare.rgb_filters import RgbFilters


class CompareDistance:
    def __init__(self, ideal_idx, size):
        self.ideal_idx = ideal_idx
        self.distances = [None] * size
        self.min_error = 0

    def addDistance(self, idx, value):
        self.distances[idx] = value

    def getMinIndex(self):
        min_error = min(self.distances)
        index = self.distances.index(min_error)
        return index

    def getElementIndex(self, param):
        index = self.distances.index(param)
        return index

    def calcAndGetMinErrorValue(self):
        self.min_error = min(self.distances)
        return min(self.distances)

    def getExcludeMinErrorValue(self, exclude_list):
        error_min = max(self.distances)
        exclude_index = 0
        size = len(self.distances)
        for i in range(0, size):
            if error_min > self.distances[i]:
                if i not in exclude_list:
                    exclude_index = i
                    error_min = exclude_list

        return exclude_index, min(self.distances)

    def getMinError(self):
        return min(self.distances)


class ComparePositions:
    def __init__(self):
        pass

    @staticmethod
    def compareData(measured_pattern, ideal_pattern, **kwargs):
        """

        :param ideal_pattern: RgbData pattern to which we want to compare other patterns
        :param measured_pattern: RgbData pattern to be compare
        :return: CompareStruct representing data
        """
        rgb_error_data = ComparePositions.pointsCompare(ideal_pattern, measured_pattern, **kwargs)
        rgb_error_data.setColor(measured_pattern.getColor())

        # filter the error data to avoid noise influence
        rgb_error_data.error_list = RgbFilters.medianFilter(rgb_error_data.error_list)

        return rgb_error_data

    @staticmethod
    def pointsCompare(ideal_pattern, measured_pattern, **kwargs):
        """
        Compare two trajectories point by point
        :param ideal_pattern: RgbData pattern to which we want to compare other patterns
        :param measured_pattern: RgbData pattern to be compare
        :return: CompareStruct representing data
        """
        rgb_error_data = RgbError(name=measured_pattern.getName(), color=measured_pattern.getColor())
        comp_list = ComparePositions.getPatternDistance(measured_pattern, ideal_pattern)

        # get distance min error for entire movement
        distance_err_idx_list = ComparePositions.getMinDistancePoints(comp_list)
        rgb_error_data.cutoff_min_pattern1, rgb_error_data.cutoff_max_pattern1 \
            = ComparePositions.getCutoffValues(distance_err_idx_list)

        rgb_error_data.copyError(ComparePositions.getErrorPoints(distance_err_idx_list))

        return rgb_error_data

    @staticmethod
    def getPatternDistance(pattern1, pattern2):
        """
        Calculate distance from pattern1 to pattern2 point
        :param pattern1: pattern in a form of X Y Z
        :param pattern2:  in a form of X Y Z
        :return: cutout min/max pattern1, cutout min/max pattern2
        """
        pattern2_length = len(pattern2)
        pattern1_length = len(pattern1)
        comp_list = []

        for i in range(pattern1_length):
            cmp_dist = CompareDistance(i, pattern2_length)
            for j in range(pattern2_length):
                dist = RgbData.getDistance(
                    pattern1.x[i],
                    pattern2.x[j],
                    pattern1.y[i],
                    pattern2.y[j],
                    pattern1.z[i],
                    pattern2.z[j])
                cmp_dist.addDistance(j, dist)
            comp_list.append(cmp_dist)
        return comp_list

    @staticmethod
    def getErrorPoints(distance_err_idx_list):
        """

        :param distance_err_idx_list:
        :return:  ([error, pattern1_idx, pattern2_idx])
        """
        error_list = []
        for cmp_d in distance_err_idx_list:
            err = cmp_d[0]
            error_list.append(err)

        return error_list

    @staticmethod
    def getMinDistancePoints(comp_list):
        """

        :param comp_list:
        :return:  ([error, pattern1_idx, pattern2_idx])
        """
        min_distance_list = []
        for cmp_d in comp_list:
            error = cmp_d.getMinError()
            tmp_meas_index = cmp_d.getElementIndex(error)
            min_distance_list.append([error, cmp_d.ideal_idx, tmp_meas_index])
            # print([error, cmp_d.ideal_idx, tmp_meas_index])

        return min_distance_list

    @staticmethod
    def getCutoffValues(distance_err_idx_list):
        min_pattern1_index = len(distance_err_idx_list)  # start from max allowed index
        max_pattern1_index = 0
        min_pattern2_index = len(distance_err_idx_list)
        max_pattern2_index = 0
        min_error = 100000
        max_error = 100000

        for cmp_d in distance_err_idx_list:
            err = cmp_d[0]
            idx_1 = cmp_d[1]
            idx_2 = cmp_d[2]

            if idx_2 <= min_pattern2_index:
                if min_error >= err:
                    min_pattern2_index = idx_2
                    min_pattern1_index = idx_1
                    min_error = err

            if idx_2 >= max_pattern2_index:
                if max_error >= err:
                    max_pattern2_index = idx_2
                    max_pattern1_index = idx_1
                    max_error = err

        # print(min_pattern1_index, max_pattern1_index, min_pattern2_index, max_pattern2_index)
        return min_pattern1_index, max_pattern1_index  # , min_pattern2_index, max_pattern2_index,

    @staticmethod
    def getMinAndMaxValues(distance_err_idx_list):
        min_error = 1000
        max_error = 0

        for idx in distance_err_idx_list:
            err = idx[0]
            if min_error > err:
                min_error = err
            if max_error < err:
                max_error = err

        return min_error, max_error

    @staticmethod
    def getMean(distance_err_idx_list, **kwargs):
        data_size = len(distance_err_idx_list)
        min_cutoff = kwargs.get('min_cutoff', 0)
        max_cutoff = kwargs.get('max_cutoff', data_size)
        multiply = kwargs.get('multiply', 0)

        error_sum = 0
        weight_calc = 0

        for idx in distance_err_idx_list:
            err = idx[0]
            idx1 = idx[1]
            if min_cutoff <= idx1 <= max_cutoff:
                error_sum += err
                weight_calc += 1
        try:
            eps_odw = error_sum / weight_calc
            if multiply > 0:
                eps_odw = int(eps_odw * multiply)
            return eps_odw
        except ZeroDivisionError as e:
            print("getMean error: " + str(e))
            return ComparePositions.MAX_ERROR

    @staticmethod
    def getMeanWeight(distance_err_idx_list, **kwargs):
        data_size = len(distance_err_idx_list)
        min_cutoff = kwargs.get('min_cutoff', 0)
        max_cutoff = kwargs.get('max_cutoff', data_size)
        multiply = kwargs.get('multiply', 0)
        error_strong_weight = kwargs.get('strong_error_w', 10)
        allowed_error = kwargs.get('error', 0.01)

        error_sum = 0
        weight_calc = 0
        for idx in distance_err_idx_list:
            err = idx[0]
            idx1 = idx[1]
            if min_cutoff <= idx1 <= max_cutoff:
                if err >= allowed_error:
                    error_sum += (err * error_strong_weight)
                    weight_calc += error_strong_weight
                else:
                    error_sum += err
                    weight_calc += 1

        try:
            eps_odw = error_sum / weight_calc
            if multiply > 0:
                eps_odw = int(eps_odw * multiply)
            return eps_odw
        except ZeroDivisionError as e:
            print("getMeanWeight error: " + str(e))
            return ComparePositions.MAX_ERROR
