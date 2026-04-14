#!/bin/bash
# ******************************************************************************
# *   Copyright (c) 2019 Continental Automotive Systems, Inc., all rights reserved
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: sdk_delivery
# *
# *   Description: Creating an unique tar file with all what the SDK Suite needs.
# *                Included files: sdk.tar.gz, toolchain.tar.gz, otp-host.tar.gz &
# *                                sdk_installer.sh
# *
# ******************************************************************************

LOGFILE="$(dirname "$0")/$(basename "$0" | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

#----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "Execution of $(basename "$0") for packaging SDK Suite"
echo "START: $(basename "$0") $(date)"

# Command line parameters
export WORKSPACE=${1}               # /u01/app/jenkins/workspace/Telematics/SDK-CONSTRUCTOR
export PROJECT=${2}                 # otp
export BASE_VERSION=${3}            # 3.y
export CAS_TARGET_HW=${4}           # imx8-colibri
export RELEASE_ID=${5}              # otp-imx8-sdk-constructor-3.y
export BASELINE_VERSION=${6}        # otp-imx8-3.1.0.3

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

# Check - Parameters
if [ "$#" -lt 5 ] || [ "$#" -gt 6 ]; then
    bail "Illegal number of parameters: $#"
fi

# Script Variables
TELEMATICS_DIR="/u01/app/jenkins/releases"
SDK_OUTPUT="${TELEMATICS_DIR}/${RELEASE_ID}/${BASELINE_VERSION}"
SDK_CONSTRUCTOR_REMOTE_PATH="${TELEMATICS_DIR}/${RELEASE_SDK}/${BASELINE_VERSION}"
VERSION=$(echo ${BASELINE_VERSION} | sed 's/\(.*-\)//g')
SDK_SUITE="${PROJECT}-${CAS_TARGET_HW}-sdk-${VERSION}.tar.gz"
SDK_INSTALLER=".launchers/linux/sdk/sdk_installer.sh"
SDK_SUITE_ARTIFACTS=("sdk.tar.gz" "otp-host.tar.gz" "toolchain.tar.gz" "sdk-constructor.tar.gz" "${SDK_INSTALLER}")
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
RET_CODE=0

#Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_VERSION=${BASELINE_VERSION}"  | tee "${PROPERTIES_FILE}"
    echo "SDK_SUITE=${SDK_SUITE}"          | tee -a "${PROPERTIES_FILE}"
    echo "SDK_OUTPUT=${SDK_OUTPUT}"              | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
}
trap on_exit EXIT


pushd "${WORKSPACE}" &>/dev/null

# Packing
header1 "Packing: ${SDK_SUITE}"
echo "tar --xattrs -zvpcf ${SDK_SUITE} ${SDK_SUITE_ARTIFACTS[@]}"
tar --xattrs -zvpcf ${SDK_SUITE} ${SDK_SUITE_ARTIFACTS[@]}
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to create the ${SDK_SUITE} file"

# Copying
header3 "Copying ${ARTIFACT}"
echo "rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/${SDK_SUITE} ${SDK_OUTPUT}"
rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/${SDK_SUITE} ${SDK_OUTPUT}
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to copy the ${SDK_SUITE} in ${SDK_OUTPUT}"

popd

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
