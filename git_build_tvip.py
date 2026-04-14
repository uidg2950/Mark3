#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     git_build_tvip.py
# *
# *   Description:
# *
# ******************************************************************************
import os
import sys

from cmlib.util.sanitize import sanitizeString

# Command-Line arguments
from cmlib.util import util
from cmlib.util.util import check_errorlevel

workspace = sys.argv[1]
release_id = sys.argv[2]
job_base_name = sys.argv[3]
baseline_name = sys.argv[4]
build_config = sys.argv[5]
save_package_to = sys.argv[6]


# Sanitize
properties_file = job_base_name + ".properties"
job_base_name = job_base_name.lower()
baseline_name = sanitizeString(baseline_name)

# Global
build_error = False
if job_base_name.find('_ci') != -1:
    ci_job = 'true'
else:
    ci_job = 'false'
RET_BOOTLOADER = "0"
RET_PLATFORM = "0"


# Executable resources
klocwork_file = r'windows\tvip\run_klocworks.bat'
cmlib_dir = os.path.join(workspace, 'telematics-cm')
build_boot_file = os.path.join(cmlib_dir, r'windows\tvip\build_boot.bat')
build_platform_file = os.path.join(cmlib_dir, r'windows\tvip\build_platform.bat')
build_metrics_file = os.path.join(cmlib_dir, r'windows\tvip\metrics.bat')
create_package_file = os.path.join(cmlib_dir, r'windows\tvip\create_package.bat')

# Commands
build_boot_cmd = [build_boot_file, workspace]
build_platform_cmd = [build_platform_file, workspace]
build_metrics_cmd = [build_metrics_file, workspace]
create_package_cmd = [create_package_file, workspace, release_id, \
    baseline_name, ci_job, save_package_to]

# Non-Executable resources
config_file = os.path.join(workspace, r'Vehicle_Micro\build{}.config')
bootloader_dir = os.path.join(workspace, r'Vehicle_Micro\User_Config\Boot_Example\Example')
vuc_version_file = os.path.join(workspace, r'Vehicle_Micro\Middleware\Exec\src\version.h')

# Check for suffix
if 'rh850' in job_base_name:
    suffix = '_rh850_f1k' if 'f1k' in job_base_name else '_rh850'
    build_boot_cmd.append(suffix)
    build_platform_cmd.append(suffix)
    build_metrics_cmd.append(suffix)
    create_package_cmd.append(suffix)
else:
    suffix = ''

# Non-Executable
config_file = config_file.format(suffix)

# Read the TVIP version in the source file
with open(vuc_version_file) as vuc_version_txt_file:
    vuc_version_txt = vuc_version_txt_file.read()

vuc_version = ''
vuc_version_list = vuc_version_txt.splitlines()
for vuc_text_line in vuc_version_txt.splitlines():
    if "#define _PLTF_VERSION_ID_" in vuc_text_line:
        vuc_version = vuc_text_line.split('"')[1]


# Print debug information
print("================================================")
print("  BASELINE_NAME:      {0}".format(baseline_name))
print("  CONFIG FILE:        {0}".format(config_file))
print("  SAVE_PACKAGE_TO:    {0}".format(save_package_to))
print("  SCRIPTS DIRECTORY:  {0}".format(cmlib_dir))
print("  VUC_VERSION:        {0}".format(vuc_version))
print("  WORKSPACE:          {0}".format(workspace))
print("================================================")

util.header('BUILDING BOOTLOADER')
output = util.run_thread(build_boot_cmd, verbose=True)

try:
    if check_errorlevel(output):
        RET_BOOTLOADER = '1'
        raise BaseException('Error while building Bootloader')

    util.header('BUILDING PLATFORM')
    output = util.run_thread(build_platform_cmd, verbose=True)

    if check_errorlevel(output):
        RET_PLATFORM = '1'
        raise BaseException('Error while building Platform')

    util.header('BUILD METRICS')
    util.run_thread(build_metrics_cmd, verbose=True)

    util.header('CREATING PACKAGE')
    util.run_thread(create_package_cmd, verbose=True)

finally:
    if ci_job:
        util.header("PROMOTE ENV VARIABLES")
        with open(properties_file, "w") as properties:
            properties.write('RET_BOOTLOADER=' + RET_BOOTLOADER + '\n')
            properties.write('RET_PLATFORM=' + RET_PLATFORM + '\n')

        print("RET_BOOTLOADER={}".format(RET_BOOTLOADER))
        print("RET_PLATFORM={}".format(RET_PLATFORM))