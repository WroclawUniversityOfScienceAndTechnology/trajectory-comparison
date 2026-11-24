import scipy.signal


class RgbFilters:
    @staticmethod
    def medianFilter(array, degree=3):
        """
        Filtrate one dimensional data array using median filter
        :param array: 1D list of the element
        :param degree: length of the filer work area - taking next degree elements to calculate median for the first one
        :return: array of filtrated data
        """
        array = scipy.signal.medfilt(array, degree)
        return array
