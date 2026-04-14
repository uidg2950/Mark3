#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     count_lines_of_code.py
# *
# * Description: Count lines of code and generate dictionary
# *
# *****************************************************************************
"""

import os
import json
import sys
from subprocess import Popen, PIPE
from cmlib.metrics.util import push_kpi_data

WORKSPACE = os.getenv('WORKSPACE')
conti_packages_path = os.path.join(WORKSPACE, 'package', 'conti')


def main():
    """
    Main function to count lines of code
    @return:
    """

    # Check cloc version
    cloc_v_cmd = ['cloc', '--version']
    required_cloc_version = 1.88
    cloc_version = float(Popen(cloc_v_cmd, stdout=PIPE).stdout.read().decode('utf-8').rstrip())
    if cloc_version < required_cloc_version:
        print('WARNING: cloc version installed is {}. Minimum required is {}'.format(
            cloc_version, required_cloc_version))
        sys.exit(0)

    loc_data = {"loc": {}}

    for item in os.listdir(conti_packages_path):
        item_path = os.path.join(conti_packages_path, item)
        loc_data["loc"].update({item: loc_from_subdir(item_path)})
    print(loc_data)
    push_kpi_data(loc_data, "loc")


def loc_from_subdir(subdir):
    """

    @param subdir: Directory to be evaluated with cloc tool
    @return: dictionary containing the sum of files and lines of code of given directory
    """

    tmp_output_file = 'cloc_output.tmp'
    cloc_command = ['cloc', '--quiet', '--json', '--out={}'.format(tmp_output_file),
                    '--exclude-dir=test,build_host_ut', subdir]

    cloc_exec = Popen(cloc_command)
    cloc_exec.wait()

    if cloc_exec.returncode == 0 and os.path.isfile(tmp_output_file):
        with open(tmp_output_file) as temp_file:
            cloc_output = json.load(temp_file)
    else:
        print('cloc command failed: ({}) {}'.format(cloc_exec.returncode, cloc_exec.args))
        sys.exit(0)

    os.remove(tmp_output_file)
    return cloc_output['SUM']


if __name__ == '__main__':
    main()
