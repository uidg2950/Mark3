#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     klocwork_nad_parser.py
# *
# *   Description:  Simple parser to extract the build commands from the log
# *
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          A. Quintero      04/21/2015    init version
# *          A. Quintero      08/07/2015    now is verbose!
# ****************************************************************************
import re
import sys

# Command-line arguments
from cmlib.util import util

workspace = sys.argv[1]
log_file_path = sys.argv[2]

# Variables
re_exe = re.compile("^.+\.exe.+$")
re_workspace = re.compile(r'-I([a-zA-Z_:\\]+)(NAD_APP_Framework|Platform_Apps|Vehicle_Micro)\\')

workspace = workspace.replace("\\", "\\\\") + r'\\'
endline = '\n'
out_file_path = r"KW_Build\NAD_APP_Framework_KW_build.bat"


def filter_exe(str_line: str):
    if re_exe.match(str_line):
        return str_line

# Main
util.header3('Starting with parsing')
with open(log_file_path) as log_file:
    log_lines = log_file.read().splitlines()
    log_lines = filter(filter_exe, log_lines)
    with open(out_file_path, 'w') as out_file:
        for line in log_lines:
            match = re_workspace.search(line)
            if match:
                old_workspace = match.groups()[0]  # ('D:\\\\Builds\\\\ETP_Plus\\\\', 'NAD_APP_Framework')
                line = line.replace(old_workspace, workspace)
                print(line[:74],"..",line[len(line)-74:])
            out_file.write(line + endline)

util.header3('Ending with parsing')
