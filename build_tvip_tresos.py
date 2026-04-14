#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     build_tvip_tresos.py
# *
# *   Description: Create a new M4 EB build. After created, it is packaged and staged
# *                 in specific area
# *
# ******************************************************************************
import os
import sys
import re
import subprocess
import time

from cmlib.util.sanitize import sanitizeString

# Command-Line arguments
from cmlib.util import util

try:
    workspace = sys.argv[1]
    release_id = sys.argv[2]
    job_base_name = sys.argv[3]
    baseline_name = sys.argv[4]
    save_package_to = sys.argv[5]
except Exception as ex:
    RET_TRESOS = '1'
    print("RET_TRESOS=" + RET_TRESOS)
    raise BaseException('Error missing parameters')

# Global
BUILD_ERROR = False
CI_JOB = 'true' if '_PSV' in job_base_name else 'false'
RET_TRESOS = "0"
eb_path = '/package/conti/conti-tvip-eb/tvip_eb/util'

# Sanitize
properties_file = job_base_name + ".properties"
job_base_name = job_base_name.lower()
baseline_name = sanitizeString(baseline_name)

# Executable resources
cmlib_dir = os.path.join(workspace, 'telematics-cm')
import_tresos_project_file = os.path.join(cmlib_dir, r'windows\import_tresos_project.bat')
build_tresos_log = os.path.join(workspace, r'execute.log')
create_package_file = os.path.join(cmlib_dir, r'windows\create_tresos_package.bat')


# Commands
import_tresos_project_cmd = [import_tresos_project_file, workspace]
create_package_cmd = [create_package_file, workspace, release_id, baseline_name, CI_JOB, save_package_to]

# Print debug information
print("================================================")
print("  BASELINE_NAME:      {0}".format(baseline_name))
print("  SAVE_PACKAGE_TO:    {0}".format(save_package_to))
print("  SCRIPTS DIRECTORY:  {0}".format(cmlib_dir))
print("  WORKSPACE:          {0}".format(workspace))
print("  RELEASE_ID:         {0}".format(release_id))
print("================================================")


try:
    util.header('Importing conti-tvip-eb Project')
    import_tresos_project_output = util.console_command(import_tresos_project_cmd)
    RET_TRESOS = '1'
    for line in import_tresos_project_output:
        if re.search('error generated', line, re.IGNORECASE):
            print('FAILURE FOUND ON CLEANNING conti-tvip-tresos!')
            raise BaseException('Error while cleaning Tresos repo: {0}'.format(line))
        elif re.search('Errors "0"', line, re.IGNORECASE):
            RET_TRESOS = '0'

    util.header('PREPARING TVIP VUC EB')
    print(workspace)
    os.chdir(workspace + eb_path)
    print ('launch.bat make clean_all')
    prepare_output = os.system('launch.bat '
              'make clean_all')
    if prepare_output == 0:
        RET_TRESOS = '0'
    else:
        RET_TRESOS = '1'
        raise BaseException('Error while cleaning Tresos')

    util.header('BUILDING TVIP VUC EB')
    os.chdir(workspace + eb_path)
    print('launch.bat make -j 5 -O')
    prepare_output = os.system('launch.bat '
              'make -j 5 -O')
    if prepare_output == 0:
        RET_TRESOS = '0'
    else:
        RET_TRESOS = '1'
        raise BaseException('Error while building Tresos')

    util.header('CREATING PACKAGE')
    package_output = util.run_thread(create_package_cmd, verbose=True)
    for line in package_output:
        if re.search('ERROR FOUND ON PACKAGE PROCESS', line, re.IGNORECASE):
            RET_TRESOS = '1'
            raise BaseException('Error while creating Tresos package')

except subprocess.CalledProcessError as cpe:
    RET_TRESOS = '1'
    print("Exception executing Command: {}".format(cpe.cmd))
    print("Return code: {}".format(cpe.returncode))
    with open(build_tresos_log, 'a+')as logfile:
        logfile.write('\nCMD: {}\n'.format(cpe.cmd))
        output_lines = cpe.output.splitlines()
        for line in output_lines:
            logfile.write(line)
    print("Output: {}".format(cpe.output))
    raise BaseException("Error on {}: return code: {}".format(cpe.cmd, cpe.returncode))
finally:
    if CI_JOB:
        util.header("PROMOTE ENV VARIABLES")
        with open(properties_file, "w") as properties:
            properties.write('RET_TRESOS=' + RET_TRESOS + '\n')

        print("RET_TRESOS={}".format(RET_TRESOS))
