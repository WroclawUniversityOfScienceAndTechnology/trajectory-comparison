#!/usr/bin/env python3

import argparse
import os
import shutil
import multiprocessing
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))


def init_argparse():
    parser = argparse.ArgumentParser(epilog="Remove all generated artifacts and create out dir.")
    parser.add_argument("--directory", "-d", metavar="<directory>", help="Set custom directory for cleaning. "
                                                                         "Defalut: out", default="out")
    return parser


def main():
    parser = init_argparse()
    args = parser.parse_args()

    directory = os.path.expanduser(args.directory)
    testing_dir = directory+'/../Testing'

    if os.path.isdir(directory):
        shutil.rmtree(directory)
        os.makedirs(directory)
    else:
        os.makedirs(directory)
    
    if os.path.isdir(testing_dir):
        shutil.rmtree(testing_dir)

    google_path = '/home/dev/googletest/build'
    if os.path.isdir(google_path):
        shutil.rmtree(google_path)
        
    subprocess.check_call(["find", SCRIPT_DIR, "-name", "*.pyc", "-exec", "rm", "-f", "{}", ";"])
    

if __name__ == "__main__":
    main()
