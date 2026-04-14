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
# *   4010   D. Delgado       03/16/2016    Added BE support
# ******************************************************************************
import fileinput
import os
import stat
import sys
import subprocess
import xml.etree.ElementTree as xml_parser

from cmlib.util import util
from cmlib.util.util import warning
from cmlib.util.sanitize import sanitizeString


def parse_xml_build_flags(file_name, baseline_prefix):
    build_flags = []
    if "." in file_name:
        file_name_extension = ((file_name.split(".")).pop()).lower()
        if file_name_extension == "xml":
            xml_tree = None
            xml_file_ok = True
            try:
                xml_tree = xml_parser.parse(file_name)
            except:
                xml_file_ok = False
                print("XML build set definition file error")

            if xml_file_ok:
                xml_tree_root = xml_tree.getroot()
                baseline_tree = xml_tree_root.find("baseline_config")
                component_tree = xml_tree_root.find("build_component")

                # find all baseline build configurations to run
                components = []
                if baseline_tree != None:
                    baseline_components = baseline_tree.find(baseline_prefix)
                    components = baseline_components.findall("*")

                # find all build configurations to run
                for component in components:
                    build_sets_string = component.get("BUILD_CONFIG_SET")
                    build_sets = build_sets_string.split(",")
                    component = component_tree.find(component.tag)
                    if component != None:
                        for build_set in build_sets:
                            build_set_options = component.find(build_set)
                            if build_set_options != None:
                                build_flags.append(
                                    [component.tag, build_set, build_set_options.text, build_set_options.items()])
                            else:
                                print(
                                    "No build set '{0}' is present for the component '{1}' for '{2}'".format(build_set,
                                                                                                             component.tag,
                                                                                                             baseline_prefix))
                    else:
                        print("No component '{0}' found in the XML build set definition file for '{1}'".format(
                            component.tag, baseline_prefix))
    return build_flags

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
build_scripts_dir = util.cmlib_dir

# match the value with Vehicle_Micro\Middleware\IPC\api\ipc_api_messages.h
# 57: #define MAX_VUC_SW_VER_ASCII_SIZE 29
max_banner = 28

#Jenkins environment
# get env variables
job_name = os.environ['JOB_NAME'].lower()
synergy_project = os.environ['SYNERGY_PROJECT']
baseline_name = sanitizeString(os.environ['BASELINE_NAME'])

# Sanitize env.variables
os.environ['BASELINE_NAME'] = baseline_name

# Executable resources
prefix = 'rh850_' if 'rh850' in job_name else ''
metrics_file = r'windows\metrics.bat'
klocwork_file = r'windows\run_klocworks.bat'
build_boot_file = r'windows\build_{}boot.bat'.format(prefix)
create_package_file = r'windows\create_{}package.bat'.format(prefix)
build_platform_file = r'windows\build_{}platform.bat'.format(prefix)

# Non-Executable resources
bootloader_dir = r'TVIP\Vehicle_Micro\User_Config\Boot_Example\Example'
build_rh850_config_file = os.path.join(bootloader_dir, 'build_RH850.config')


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

# Read BOLERO version
vuc_version = "BOLERO_PLATFORM_V00.00.00"
vuc_version_file = r"{0}\{1}\Middleware\Exec\src\version.h".format(work_area, synergy_project)

# Shells
shell_bat_file = r'{0}\{1}\shell{2}.bat'.format(work_area, synergy_project, prefix)
shell_bootloader_bat_file = r'{0}\{1}\User_Config\Boot_Example\Example\shell{2}.bat'.format(work_area, synergy_project, prefix)

with open(vuc_version_file) as vuc_version_txt_file:
    vuc_version_txt = vuc_version_txt_file.read()

vuc_version_list = vuc_version_txt.splitlines()
for vuc_text_line in vuc_version_txt.splitlines():
    if "#define _PLTF_VERSION_ID_" in vuc_text_line:
        vuc_version = vuc_text_line.split('"')[1]

# FIXME: ETP Projects are using a very old license which is not longer available
if 'etp' in job_name:
    util.header('Replacing license file')
    old_license = '26500@ls_oz_wrsd_ap_1.conti.de'
    new_license = '30001@ls_ah_wrsd_na_2.conti.de'
    for source_file in [shell_bootloader_bat_file, shell_bat_file]:
        with fileinput.FileInput(source_file, inplace=True, backup='.bak') as file:
            for line in file:
                print(line.replace(old_license, new_license), end='')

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

print("\nBUILDING:")
if vuc_version != "BOLERO_PLATFORM_V00.00.00":
    print("\t" + vuc_version)

print("\nWITH OPTIONS:")
for a_option in build_options:
    print("\t{0}".format(a_option))

util.header('BUILDING BOOTLOADER')
if 'rh850_baseboard' in job_name:
    util.header2('Update bootloader configuration for BASEBOARD')
    baseboard_config = (
        'BUILD_DC=NO',
        'BUILD_BOOT=YES',
        'BUILD_GNSS=NO',
        'BUILD_HIGH=YES',
        'BUILD_POWER_MANAGER=YES',
        'BUILD_RH850_BSP=YES',
        'BUILD_RN25_SERVICES=NO',
        'BUILD_EV_SERVICES=NO',
        'BUILD_TP_HW_SERVICES=YES'
    )
    print("Removing read-only status of {0}".format(build_rh850_config_file))
    os.chmod(build_rh850_config_file, stat.S_IRWXU)  # Mask for file owner
    with open(build_rh850_config_file, 'w') as bootloader_config:
        for config in baseboard_config:
            print(config)
            bootloader_config.write(config + util.end_line)
else:
    print('Bootloader configuration remains the same')

build_boot_cmd = r"{0}\{1}".format(build_scripts_dir, build_boot_file)

try:
    subprocess.check_call(build_boot_cmd, shell=True)
except subprocess.CalledProcessError:
    build_error = True
    print("\t\tBOOTLOADER BUILD ERROR")

if not build_error:
    util.header('BUILDING PLATFORM')
    sys.stdout.flush()
    build_platform_cmd = os.path.join(build_scripts_dir, build_platform_file)
    util.debug(build_platform_cmd)
    subprocess.call(build_platform_cmd, shell=True)

if not build_error:
    util.header('BUILD METRICS')
    sys.stdout.flush()
    build_metrics_cmd = os.path.join(build_scripts_dir, metrics_file)
    util.debug(build_metrics_cmd)
    subprocess.call(build_metrics_cmd, shell=True)

if not build_error:
    util.header('CREATING PACKAGE')
    sys.stdout.flush()
    create_package_cmd = os.path.join(build_scripts_dir, create_package_file)
    util.debug(create_package_cmd)
    subprocess.call(create_package_cmd, shell=True)
