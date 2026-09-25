#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2019 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     build_tvip_microsar.py
# *
# *   Description: Executes build_microsar.bat to create a new M4 build, after
# *   created it is packaged and stage in specific area
# *
# ******************************************************************************
import os
import sys
import re

from cmlib.util.sanitize import sanitizeString

# Command-Line arguments
from cmlib.util import util

workspace = sys.argv[1]
release_id = sys.argv[2]
job_base_name = sys.argv[3]
baseline_name = sys.argv[4]
save_package_to = sys.argv[5]


# Sanitize
properties_file = job_base_name + ".properties"
job_base_name = job_base_name.lower()
baseline_name = sanitizeString(baseline_name)

# Global
build_error = False
ci_job = 'true' if '_ci' in job_base_name else 'false'
RET_MICROSAR = "1"


# Executable resources
cmlib_dir = os.path.join(workspace, 'telematics-cm')
build_microsar_file = os.path.join(cmlib_dir, r'windows\build_microsar.bat')
create_package_file = os.path.join(cmlib_dir, r'windows\create_microsar_package.bat')

# Commands
build_microsar_cmd = [build_microsar_file, workspace]
create_package_cmd = [create_package_file, workspace, release_id, baseline_name, ci_job, save_package_to]

# Print debug information
print("================================================")
print("  BASELINE_NAME:      {0}".format(baseline_name))
print("  SAVE_PACKAGE_TO:    {0}".format(save_package_to))
print("  SCRIPTS DIRECTORY:  {0}".format(cmlib_dir))
print("  WORKSPACE:          {0}".format(workspace))
print("  RELEASE_ID:         {0}".format(release_id))
print("================================================")

util.header('BUILDING TVIP VUC MICROSAR')
output = util.run_thread(build_microsar_cmd, verbose=True)

try:
    for line in output:
        if re.search('Succesfully read and executed Script file', line, re.IGNORECASE):
            RET_MICROSAR = '0'
            print('BUILD SUCCESSFUL: {0}'.format(line))
        elif re.search('error generated|fatal error', line, re.IGNORECASE):
            RET_MICROSAR = '1'
            print('BUILD FAILURE FOUND')
            raise BaseException('Error while building Microsar: {0}'.format(line))

    util.header('CREATING PACKAGE')
    package_output = util.run_thread(create_package_cmd, verbose=True)
    for line in package_output:
        if re.search('ERROR FOUND ON PACKAGE PROCESS', line, re.IGNORECASE):
            RET_MICROSAR = '1'
            raise BaseException('Error while creating Microsar package')
finally:
    if ci_job:
        util.header("PROMOTE ENV VARIABLES")
        with open(properties_file, "w") as properties:
            properties.write('RET_MICROSAR=' + RET_MICROSAR + '\n')

        print("RET_MICROSAR={}".format(RET_MICROSAR))
