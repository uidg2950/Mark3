#!/usr/bin/python
"""
# ****************************************************************************
# *
# * (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     warnings_finder.py
# *
# * Description:
# *     This python file generates files of warnings and errors.
# *     From a given path, it filters log files based on defined patterns.
# *
# *****************************************************************************
"""
import os
import sys
import re

from cmlib.util import util
from cmlib.util.parser import attach_errors, search_files, generate_bew_files
from cmlib.metrics.util import push_kpi_data


def main():
    """ Entry point """

    log_file_paths = sys.argv[1]
    log_out_path = sys.argv[2]
    warnings_only = sys.argv[3] in ["true", "True"]
    packages = sys.argv[4]

    # Sanitize
    log_file_paths = log_file_paths.split(',')
    packages = packages.split()

    # Define required BEW files and patterns
    files_patterns = {'build': r'^{}|.*[.]err$', 'conti_packages': r'^conti-'}

    util.header("Generate BEW files")

    bew_data = {"bew": {}}
    for name, base_pattern in files_patterns.items():
        files_in_scope = set()

        util.header2("looking for admonition")
        for log_file in search_files(log_file_paths):
            for package in packages:
                pattern = base_pattern.format(package)
                pattern = re.compile(pattern)
                if pattern.match(os.path.basename(log_file)):
                    files_in_scope.add(log_file)

        util.header2("Files for inspection")
        for _ in files_in_scope:
            print(_)

        # Search over the files for the error patterns
        warnings, errors = attach_errors(files_in_scope, warnings_only)

        # Generate warnings/errors files
        generate_bew_files(warnings, errors, name, log_out_path)

        # Generate bew data
        bew_data["bew"].update(
            {"{}_warnings".format(name): len(warnings), "{}_errors".format(name): len(errors)})

    # Push info to build metrics json
    push_kpi_data(bew_data, "bew")


if __name__ == '__main__':
    main()
