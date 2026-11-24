import os
from os import path


class RgbHelpers:
    @staticmethod
    def saveDataFile(file_path, data, **kwargs):
        """
        Function which creates output file containing data.
        :param file_path: path to the output file
        :param data: dat to be written in  the file
        """
        dir = os.path.dirname(os.path.realpath(file_path))
        #crete target dir(s) if not exists
        if not os.path.isdir(dir):
            os.makedirs(dir)

        try:  # Try to open/create file, first argument has to be path to file
            f = open(file_path, "w+")
        except OSError:
            # ("Error! File couldn't be opened/created. Exiting")
            raise
        f.write(data)
        f.close()

    @staticmethod
    def parseInputPatterns(patterns):
        data = []
        for pattern in patterns:
            if path.exists(pattern):
                data.append(pattern)

        return data
