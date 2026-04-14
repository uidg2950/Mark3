#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     parse_build_options.py
# *
# *   Description:
# *
# *   Revision History:
# *
# *   CR#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          A. Gutierrez     05/30/2014    Added history header
# *          A. Gutierrez     06/02/2014    Compatible with VuC V00.06.01
# *          A. Gutierrez     12/02/2014    Read from xml build config set
# *          A. Quintero      19/03/2015    Change from WA to WORKSPACE
# *          A. Quintero      20/03/2015    Sanitizing BASELINE_NAME variable
# ******************************************************************************
import os
import stat
import sys

from cmlib.util import util
from cmlib.util.util import warning
from cmlib.util.sanitize import sanitizeString


def rewrite_configfile_bool_list(file_name, ordered_input_list):
    # labels to identify the build configuration area
    config_area_start_label = "::########### BUILD CONFIGURATION AREA ##################"
    config_area_end_label = "::########### END BUILD CONFIGURATION AREA ##################"

    # read input file
    with open(file_name) as config_src:
        config_txt = config_src.read()

    # create the new build options requested
    input_options = []
    build_options = []

    txt_lines = config_txt.splitlines()
    config_start = txt_lines.index(config_area_start_label)
    config_end = txt_lines.index(config_area_end_label)
    options_txt = txt_lines[config_start + 2:config_end]
    flag_counter = 0
    for flag in ordered_input_list:
        low_input = flag.lower()
        if low_input == "yes" or low_input == "y" or low_input == "true":
            input_options.append("=YES")
        else:
            input_options.append("=NO")

    for option in options_txt:
        if ("::" in option) or (option == "\n") or (option == ""):
            build_options.append(option)
        else:
            option_keys = option.split("=")
            if flag_counter < len(input_options):
                build_options.append(option_keys[0] + input_options[flag_counter])
            else:
                build_options.append(option_keys[0] + "=NO")
            flag_counter += 1

    print("ordered_input_list [{}] == [{}] flag_counter ".format(len(ordered_input_list), flag_counter))
    if len(ordered_input_list) != flag_counter:
        warning("FLAG NUMBERS MISMATCH")

    # replace the new options in the build.config file
    txt_lines[config_start + 2:config_end] = build_options

    # Prepare the file to be edited
    print("Removing read-only status of {0}".format(file_name))
    os.chmod(file_name, stat.S_IRWXU)          # Mask for file owner permissions

    # replace build.config
    with open(file_name, "w+") as config_target:
        for output_line in txt_lines:
            config_target.write(output_line + "\n")

    return build_options


# Main execution
build_error = False
build_config_set_available = False

#Jenkins environment
# get env variables
job_name = os.environ['JOB_NAME']
synergy_project = os.environ['SYNERGY_PROJECT']
build_scripts_dir = os.environ['BUILD_SCRIPTS_DIR']
baseline_name = sanitizeString(os.environ['BASELINE_NAME'])

# Sanitize env.variables
os.environ['BASELINE_NAME'] = baseline_name

# 19/03/15 We're migrating from building in the Synergy WA to a temporal
# WORKSPACE so if the WORK_AREA variable doesn't exist we're using the
# current jenkins WORKSPACE
try:
    work_area = os.environ['WORK_AREA']
except KeyError:
    print("Variable WORK_AREA not found... using WORKSPACE instead")
    work_area = os.environ['WORKSPACE']

# Get input arguments
file_name = sys.argv[1]
file_name_extension = ((file_name.split(".")).pop()).lower()
inputs = sys.argv[2:]

print("================================================")
print("  CONFIG FILE:        {0}".format(file_name))
print("  WORK AREA:          {0}".format(work_area))
print("  PROJECT:            {0}".format(synergy_project))
print("  SCRIPTS DIRECTORY:  {0}".format(build_scripts_dir))
print("  BASELINE_NAME:      {0}".format(baseline_name))
print("  INPUTS:             {0}".format(len(inputs)))
print("================================================")

util.header('UPDATING BUILD CONFIGURATION FILE')
sys.stdout.flush()
build_options = rewrite_configfile_bool_list(file_name, inputs)
