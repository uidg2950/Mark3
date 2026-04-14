#!/usr/bin/python
"""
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
"""
import os
import sys
import re
import hashlib
import pathlib

from cmlib.util.sanitize import sanitizeString

# Command-Line arguments
from cmlib.util import util

workspace = sys.argv[1]
release_id = sys.argv[2]
job_base_name = sys.argv[3]
baseline_name = sys.argv[4]
save_package_to = sys.argv[5]
# back compatibility for "6 arguments implementations"
if len(sys.argv) > 6:
    PROJECT_SUB_FOLDER = sys.argv[6]
    MEMORY_TYPE = sys.argv[7]
else:
    # "default" case - "conti-tvip-microsar" repo synced into the root of "workspace"
    PROJECT_SUB_FOLDER = ""
    MEMORY_TYPE = "default"

# Sanitize
properties_file = job_base_name + ".properties"
job_base_name = job_base_name.lower()
baseline_name = sanitizeString(baseline_name)
project_local_path = os.path.normpath(os.path.join(workspace, PROJECT_SUB_FOLDER))
FERMI_CONFIG_FILE_PATH = r'TVIP\tvip_microsar\StartApplication\Appl\build_Fermi.config'
MD5_RELATIVE_FILE_PATH = r'TVIP\tvip_microsar\StartApplication\Appl\M4TcpGm.bin'
md5_absolute_file_path = os.path.normpath(os.path.join(workspace, \
                                                       PROJECT_SUB_FOLDER, \
                                                       MD5_RELATIVE_FILE_PATH))

# Global
BUILD_ERROR = False
CI_JOB = 'true' if '_ci' in job_base_name else 'false'
RET_MICROSAR = "1"

# Executable resources
cmlib_dir = os.path.join(workspace, 'telematics-cm')
build_microsar_file = os.path.join(cmlib_dir, r'windows\build_microsar.bat')
create_package_file = os.path.join(cmlib_dir, r'windows\create_microsar_package.bat')

# Setup build_Fermi.config
if MEMORY_TYPE == 'issi':
    build_fermi_config = os.path.join(project_local_path, FERMI_CONFIG_FILE_PATH)
    with open(build_fermi_config, "r") as config_file:
        filedata = config_file.read()
    newdata = re.sub('\n(FLS_ISSI=NO)', '\nFLS_ISSI=YES', filedata)
    with open(build_fermi_config, "w") as config_file:
        config_file.write(newdata)

# Commands
build_microsar_cmd = [build_microsar_file, project_local_path]
create_package_cmd = [create_package_file, workspace, \
                                           release_id, \
                                           baseline_name, \
                                           CI_JOB, \
                                           save_package_to, \
                                           project_local_path, \
                                           MEMORY_TYPE]

# Print debug information
print("================================================")
print("  BASELINE_NAME:      {0}".format(baseline_name))
print("  SAVE_PACKAGE_TO:    {0}".format(save_package_to))
print("  SCRIPTS DIRECTORY:  {0}".format(cmlib_dir))
print("  WORKSPACE:          {0}".format(workspace))
print("  PROJECT LOCAL PATH: {0}".format(project_local_path))
print("  MEMORY TYPE:        {0}".format("default (macronix)" if MEMORY_TYPE == "default" \
                                                              else MEMORY_TYPE))
print("  RELEASE_ID:         {0}".format(release_id))
print("================================================")

util.header('BUILDING TVIP VUC MICROSAR')
output = util.run_thread(build_microsar_cmd, verbose=True)

# MD5 CALCULATION (minor stage)
if os.path.exists(md5_absolute_file_path):
    print("================================================")
    print("           MD5 CALCULATION ({0})".format(MEMORY_TYPE))
    print("================================================")
    print("File: {0}".format(md5_absolute_file_path))
    print("MD5 = " + hashlib.md5(pathlib.Path(md5_absolute_file_path).read_bytes()).hexdigest())
else:
    print("MD5 CALCULATION not possible: FILE NOT AVAILABLE")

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
    if CI_JOB:
        util.header("PROMOTE ENV VARIABLES")
        with open(properties_file, "w") as properties:
            properties.write('RET_MICROSAR=' + RET_MICROSAR + '\n')

        print("RET_MICROSAR={}".format(RET_MICROSAR))
