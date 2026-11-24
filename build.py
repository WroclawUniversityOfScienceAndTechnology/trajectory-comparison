#!/usr/bin/env python3

import argparse
import multiprocessing
import subprocess
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
Commomn_dir = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(Commomn_dir)
Out = SCRIPT_DIR+"/out"
common_scripts = SCRIPT_DIR+"/common_dev/scripts"

def get_cmdline_arguments():
    parser = argparse.ArgumentParser(epilog="Script compiles and links source code.")
    parser.add_argument(
        "-B",
        metavar="<directory>",
        dest='build',
        help="Set custom build directory. Default "+Out,
        default=Out,
    )
    parser.add_argument(
        "--cross-compile", 
        help="Cross-compile the project", 
        action="store_true",
        default=True,
        dest='cross_compile'
    )

    parser.add_argument(
        "-c",
        "--config",
        choices=["release", "debug", "sanitize-address", "sanitize-thread", "sanitize-ub"],
        default="debug",
        help="Choose type of generated target. All sanitize-? " "targets contain debug flags. Default debug",
    )
    parser.add_argument(
        "--timestamp",
        help="Include the specified timestamp in the package version number",
        type=str
    )
    parser.add_argument(
        "--project-name",
        help="Include the specified project name",
        type=str,
        dest='project_name'
    )
    parser.add_argument(
        "--prerelease",
        choices=['on', 'off'],
        default='on',
        help="Is this a prerelease build?",
    )
    parser.add_argument(
        "--coverage", 
        choices=["on", "off"], 
        default="on", 
        help="Configure code-coverage for debug builds"
    )
    parser.add_argument(
        "--cppcheck", 
        choices=["on", "off"], 
        default="on", 
        help="Configure cppcheck static code analysis"
    )
    parser.add_argument(
        "-H",
        metavar="<directory>",
        dest='target',
        help="Set custom source directory. Defalut " + SCRIPT_DIR,
        default=SCRIPT_DIR,
    )
    return parser.parse_args()

#addjust the default scripts to project needs
Default_build_flags = {
    "CMAKE_BUILD_TYPE": "Debug",
    "CODE_COVERAGE": "ON",
    "ADDRESS_SANITIZER": "OFF",
    "LEAK_SANITIZER": "OFF",
    "THREAD_SANITIZER": "OFF",
    "UNDEFINED_BEHAVIOR_SANITIZER": "OFF",
}

Debug_build_flags = Default_build_flags.copy()
Debug_build_flags.update({"CODE_COVERAGE": "ON"})

Release_build_flags = Default_build_flags.copy()
Release_build_flags.update({"CMAKE_BUILD_TYPE": "Release", "CODE_COVERAGE": "OFF"})

Sanitize_address_build_flags = Default_build_flags.copy()
Sanitize_address_build_flags.update({"ADDRESS_SANITIZER": "ON", "LEAK_SANITIZER": "ON"})

Sanitize_thread_build_flags = Default_build_flags.copy()
Sanitize_thread_build_flags.update(
    {"THREAD_SANITIZER": "ON",}
)

Sanitize_ub_flags = Default_build_flags.copy()
Sanitize_ub_flags.update({"UNDEFINED_BEHAVIOR_SANITIZER": "ON"})

configurations = {
    "release": Release_build_flags,
    "debug": Debug_build_flags,
    "sanitize-address": Sanitize_address_build_flags,
    "sanitize-thread": Sanitize_thread_build_flags,
    "sanitize-ub": Sanitize_ub_flags,
}

def parseConfigAndBuild(args, build_flags):
    # CMake configure and build
    config_step_args = [f"-D{k}={v}" for k, v in build_flags.items()] + ["-B"+args.build, "-H"+args.target]
    print("Nothing to be build")
    
    #run cmake to build all dependencies`
    # subprocess.check_call(["cmake", *config_step_args])
    #run make to cumpile the project
    # subprocess.check_call(["make", "-C"+args.build])
	
    #build tests
    # subprocess.check_call(["cmake", "-S"+SCRIPT_DIR+"/tests", "-B"+args.build+"/tests/ut"])
    # subprocess.check_call(["make", "run-test", "-C"+args.build+"/tests/ut"])


def main():
    args = get_cmdline_arguments()

    build_flags = configurations[args.config]

    args.build = args.build+'/'+build_flags["CMAKE_BUILD_TYPE"]
    if args.project_name:
        build_flags["PROJECT_NAME"] = args.project_name

    parseConfigAndBuild(args, build_flags)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print(f"Build failed: {e.returncode}")
        sys.exit(1)
