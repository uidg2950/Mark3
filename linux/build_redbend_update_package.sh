#!/usr/bin/env bash
# *****************************************************************************
# *
# *   (c) 2013-2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: build_redbend_update_package.sh
# *
# *   Description: Creates UPC packages for redbend, it needs genisoimage
# *                sudo apt-get install genisoimage
# *
# *****************************************************************************
LOGFILE="`dirname $0`/`basename $0 | cut -d. -f1`.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee $LOGFILE);

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"
if [ "$#" -ne 4 ]; then
    echo "USAGE: `basename $0` WORKSPACE RELEASE_ID UPC_DIR CAS_TARGET_HW"
    bail "Illegal number of parameters"
fi

# COMMAND-LINE ARGUMENTS
WORKSPACE=$1
RELEASE_ID=$2
UPC_DIR=$3
CAS_TARGET_HW=$4

echo "Importing ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

# LOCAL VARIABLES
BANNER_FILE=$(find ${WORKSPACE}/release -name make_banner -print -quit)
[ "${CAS_TARGET_HW}" == "generic" ] && pkg="imgmgr" || pkg="conti-swl"
SCRIPTS_DIR="${WORKSPACE}/package/conti/${pkg}/scripts"

# Determine if this is a Full or Diff package
[[ "${UPC_DIR}" =~ UP_FULL_.* ]] && FULL="true" || FULL="false"

# Determine if this is an SSU (Seamless Software Update) or Recovery
[[ "${UPC_DIR}" =~ .*_SSU ]] && SSU="true" || SSU="false"

# otp-1.y uses a legacy version for the generator tool
case "${RELEASE_ID}" in
    otp-1.y)
        GEN_VERSION="10.6.1.2"
        ;;
    otp-1.30.2.y)
        GEN_VERSION="10.6.1.2"
        ;;
    *)
        GEN_VERSION="Current"
        ;;
esac

# Variables for upc
export WORKSPACE_DIR=${UPC_DIR}
export UP_NAME="redbend_up_test"
export UP_NEW_VERSION=2.0.1
export UP_PREREQUISITES_VERSION=2.0.0
export UP_OEM_VERSION="OEM_OTP_TEST"
export DIFF_TOOL_PATH="/opt/telematics/vRapidMobileCMD-Linux_${GEN_VERSION}.exe"
export REMOTE_MACHINE_IP_ADDR="dpd8539u"
export UBICRC32_TOOL_PATH=${WORKSPACE}/release/fs/host/usr/sbin
export BASE_FILES_DIR=${WORKSPACE_DIR}/base_files/
export NEW_FILES_DIR=${WORKSPACE_DIR}/new_files/
export DIFF_UPDATE_FILES_DIR=${WORKSPACE_DIR}/diff_update_files/
export NON_DIFF_UPDATE_FILES_DIR=${WORKSPACE_DIR}/non_diff_update_files/
export SIGNATURE_FILES_DIR=${WORKSPACE_DIR}/signature_files/
export ADDITIONAL_FILES_DIR=${WORKSPACE_DIR}/additional_files/
export XML_FILES_DIR=${WORKSPACE_DIR}/xml_files/
export PRIVATE_KEY=${WORKSPACE_DIR}/private_key.pem
export PUBLIC_KEY=${WORKSPACE_DIR}/public_key.pem
export UP_HASH_TYPE=MD5 # MD5, SHA256

# The tool version is located at a remote location
check_remote_availability "${REMOTE_MACHINE_IP_ADDR}" || bail "SSH connection is not available"

# Not needed by the framework, so it's not exported
DIFF_TOOL_VERSION=$(ssh -q ${REMOTE_MACHINE_IP_ADDR} "${DIFF_TOOL_PATH} --version | grep '^version' | cut -d' ' -f2")

# Main execution
header1 "PREPARING ENVIRONMENT"
echo "WORKSPACE_DIR             = ${WORKSPACE_DIR}"
echo "UP_NAME                   = ${UP_NAME}"
echo "UP_NEW_VERSION            = ${UP_NEW_VERSION}"
echo "UP_PREREQUISITES_VERSION  = ${UP_PREREQUISITES_VERSION}"
echo "UP_OEM_VERSION            = ${UP_OEM_VERSION}"
echo "DIFF_TOOL_PATH            = ${DIFF_TOOL_PATH}"
echo "DIFF_TOOL_VERSION         = ${DIFF_TOOL_VERSION}"
echo "REMOTE_MACHINE_IP_ADDR    = ${REMOTE_MACHINE_IP_ADDR}"
echo "UBICRC32_TOOL_PATH        = ${UBICRC32_TOOL_PATH}"
echo "BASE_FILES_DIR            = ${BASE_FILES_DIR}"
echo "NEW_FILES_DIR             = ${NEW_FILES_DIR}"
echo "DIFF_UPDATE_FILES_DIR     = ${DIFF_UPDATE_FILES_DIR}"
echo "NON_DIFF_UPDATE_FILES_DIR = ${NON_DIFF_UPDATE_FILES_DIR}"
echo "SIGNATURE_FILES_DIR       = ${SIGNATURE_FILES_DIR}"
echo "ADDITIONAL_FILES_DIR      = ${ADDITIONAL_FILES_DIR}"
echo "XML_FILES_DIR             = ${XML_FILES_DIR}"
echo "PRIVATE_KEY               = ${PRIVATE_KEY}"
echo "PUBLIC_KEY                = ${PUBLIC_KEY}"
echo "UP_HASH_TYPE              = ${UP_HASH_TYPE}"
echo "FULL                      = ${FULL}"
echo "SSU                       = ${SSU}"

if [ "${FULL}" == "false" ]; then
    header2 "Generate diff files"
    echo "bash ${SCRIPTS_DIR}/generate_diffs.sh --gen_diffs"
    bash ${SCRIPTS_DIR}/generate_diffs.sh --gen_diffs
    [ $? -ne 0 ] && bail "generate_diffs.sh script failed"
fi

header2 "Create xml descriptor"
echo "bash ${SCRIPTS_DIR}/create_xml_descriptor.sh --gen_descriptors"
bash ${SCRIPTS_DIR}/create_xml_descriptor.sh --gen_descriptors
[ $? -ne 0 ] && bail "create_xml_descriptor script failed"

header2 "Join descriptor"
echo "bash ${SCRIPTS_DIR}/gen_update_descriptor.sh --join_descriptors"
bash ${SCRIPTS_DIR}/gen_update_descriptor.sh --join_descriptors
[ $? -ne 0 ] && bail "gen_update_descriptor.sh script failed"

if [ "${SSU}" == "true" ]; then
    header2 "Setting xml descriptor updatemode to normal"
    echo "sed -i 's:<updatemode>recovery</updatemode>:<updatemode>normal</updatemode>:g' ${XML_FILES_DIR}/update_package_descriptor.xml"
    sed -i 's:<updatemode>recovery</updatemode>:<updatemode>normal</updatemode>:g' ${XML_FILES_DIR}/update_package_descriptor.xml
fi

header2 "Generate keys"
echo "bash ${SCRIPTS_DIR}/sign_files.sh --create_keys"
bash ${SCRIPTS_DIR}/sign_files.sh --create_keys
[ $? -ne 0 ] && bail "sign_diffs.sh script failed"

header2 "Sign files"
echo "bash ${SCRIPTS_DIR}/sign_files.sh --sign_files"
bash ${SCRIPTS_DIR}/sign_files.sh --sign_files
[ $? -ne 0 ] && bail "sign_diffs.sh script failed"

header2 "Create zip UPC"
echo "bash ${SCRIPTS_DIR}/create_update_package.sh --create_zip_up"
bash ${SCRIPTS_DIR}/create_update_package.sh --create_zip_up
[ $? -ne 0 ] && bail "create_update_package.sh script failed"

header2 "Create tar UPC"
echo "bash ${SCRIPTS_DIR}/create_update_package.sh --create_tar_up"
bash ${SCRIPTS_DIR}/create_update_package.sh --create_tar_up
[ $? -ne 0 ] && bail "create_update_package.sh script failed"

header2 "Create iso UPC"
echo "bash ${SCRIPTS_DIR}/create_update_package.sh --create_iso_up"
bash ${SCRIPTS_DIR}/create_update_package.sh --create_iso_up
[ $? -ne 0 ] && bail "create_update_package.sh script failed"

header2 "Create iso UPC --no_joliet flag enabled"
echo "bash ${SCRIPTS_DIR}/create_update_package.sh --create_iso_up --no_joliet"
bash ${SCRIPTS_DIR}/create_update_package.sh --create_iso_up --no_joliet
[ $? -ne 0 ] && bail "create_update_package.sh script failed"

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# -----------------------------------------------------------#
