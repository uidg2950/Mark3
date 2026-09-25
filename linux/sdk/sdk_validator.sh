#!/bin/bash
# ******************************************************************************
# *   Copyright (c) 2019-2021 Continental Automotive Systems, Inc., all rights reserved
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: sdk_validator.sh
# *
# *   Description: Validation of SDK Suite.
# *              1) Setting up the environment
# *                 a) Copying & Unpacking sdk-constructor.
# *                 b) Unpacking SDK artifacts.
# *              2) Generating Images
# *              3) Copying Images
# *              4) Copying XQCNs
# *              5) Adding linux-dtsi.tar.gz into sdk release folder
# *                 ** Only for sa415m & sa515m
# *
# ******************************************************************************
LOGFILE="$(dirname "$0")/$(basename "$0" | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

#----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename "$0") $(date)"

# Command line parameters
export WORKSPACE=${1}               # /u01/app/jenkins/workspace/Telematics/SDK-CONSTRUCTOR
export PROJECT=${2}                 # otp
export BASE_VERSION=${3}            # 3.y
export CAS_TARGET_HW=${4}           # imx8-colibri
export RELEASE_ID=${5}              # otp-imx8-sdk-constructor-3.y
export BASELINE_VERSION=${6}        # otp-imx8-3.1.0.3
export JOB_NAME=${7}                # JOB_NAME for properties file

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

# Sanitize inputs
RELEASE_ID_SDK="${RELEASE_ID}"
RELEASE_ID="${RELEASE_ID_SDK//sdk-constructor-/''}"

#Script variables
RELEASE_HOST_DIR="${WORKSPACE}/release-host/fs/host"
RELEASE_TOOLCHAIN_DIR="${WORKSPACE}/release-toolchain/fs/devel"
RELEASE_DEVEL_DIR="${WORKSPACE}/release/fs/devel"
TELEMATICS_DIR="/u01/app/jenkins/releases"
BASELINE_RELEASE_PATH="${TELEMATICS_DIR}/${RELEASE_ID}/${BASELINE_VERSION}-devel/release/"
SDK_REMOTE_PATH="${BASELINE_RELEASE_PATH}/../sdk"
SDK_CONSTRUCTOR_REMOTE_PATH="${TELEMATICS_DIR}/${RELEASE_ID_SDK}/${BASELINE_VERSION}"
SDK_OUTPUT="${TELEMATICS_DIR}/${RELEASE_ID_SDK}/${BASELINE_VERSION}/release"
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
RET_CODE=0

# Artifact's definition
SDK_BUILD_LAUNCHER="${WORKSPACE}/.launchers/linux/sdk/install-prodfs-sdk"
SDK_CONSTRUCTOR="sdk-constructor.tar.gz"
SDK_ARTIFACTS=("sdk.tar.gz" "otp-host.tar.gz" "toolchain.tar.gz")
LINUX_DTSI="linux-dtsi.tar.gz"

#Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_VERSION=${BASELINE_VERSION}"  | tee "${PROPERTIES_FILE}"
    echo "WORKSPACE=${WORKSPACE}"          | tee -a "${PROPERTIES_FILE}"
    echo "SDK_OUTPUT=${SDK_OUTPUT}"              | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

# Definition of Image Size.
FK=( "sa415m" "sa515m" "imx8-colibri" )
TK=( "mdm9x28" "imx8-mek" )
if [[ -n $(echo "${FK[@]}" | grep -P "(^|\s)\K${CAS_TARGET_HW}(?=\s|$)") ]];then
    SIZE_IMG="4K"
elif [[ -n $(echo "${TK[@]}" | grep -P "(^|\s)\K${CAS_TARGET_HW}(?=\s|$)") ]];then
    SIZE_IMG="2K"
else
    SIZE_IMG="2K"
    echo "${CAS_TARGET_HW} has not a specific image size"
    echo " By default ${SIZE_IMG} image will be created"
fi

# 1) Setting up the environment
header1 "Setting up the SDK Suite Environment for ${BASELINE_VERSION}"

# a) Copying & Unpacking sdk-constructor.
header2 "Fetching & Unpacking ${SDK_CONSTRUCTOR}"
[[ ! -f "${SDK_CONSTRUCTOR_REMOTE_PATH}/${SDK_CONSTRUCTOR}" ]] && bail "Unable to locate ${SDK_CONSTRUCTOR_REMOTE_PATH}/${SDK_CONSTRUCTOR}"
echo "rsync --stats --checksum ${SDK_CONSTRUCTOR_REMOTE_PATH}/${SDK_CONSTRUCTOR} ${WORKSPACE}"
rsync --stats --checksum ${SDK_CONSTRUCTOR_REMOTE_PATH}/${SDK_CONSTRUCTOR} ${WORKSPACE}
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to copy ${SDK_CONSTRUCTOR}"
echo "tar -zxf "${WORKSPACE}/${SDK_CONSTRUCTOR}" -C ${WORKSPACE}"
tar -zxf "${WORKSPACE}/${SDK_CONSTRUCTOR}" -C "${WORKSPACE}"
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to unpack ${SDK_CONSTRUCTOR}"

# b) Unpacking SDK artifacts.
header2 "Unpacking sdk artifacts: ${SDK_ARTIFACTS[*]}"
SDK_ARTIFACTS_PATHS=( ${RELEASE_DEVEL_DIR} ${RELEASE_HOST_DIR} ${RELEASE_TOOLCHAIN_DIR} )
SACOUNT=${#SDK_ARTIFACTS_PATHS[@]}                         # Artifacts an Paths MUST have the same number of elements.
for (( c=0;c<$SACOUNT;c++ )); do
    [ ! -f ${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]} ] && bail "Unable to locate ${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]}"
    echo "Copying ${SDK_ARTIFACTS[${c}]}..."
    echo "rsync --stats -v --checksum ${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]} ${WORKSPACE}"
    rsync --stats -v --checksum ${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]} ${WORKSPACE}
    RET_CODE=$((RET_CODE + $?))
    [ ${RET_CODE} -ne 0 ] && bail "Unable to copy ${SDK_ARTIFACTS[${c}]}"

    echo "Unpacking ${SDK_ARTIFACTS[${c}]}..."
    echo "tar -zxf "${WORKSPACE}/${SDK_ARTIFACTS[${c}]}" -C ${SDK_ARTIFACTS_PATHS[${c}]}"
    tar -zxf "${WORKSPACE}/${SDK_ARTIFACTS[${c}]}" -C "${SDK_ARTIFACTS_PATHS[${c}]}"
    RET_CODE=$((RET_CODE + $?))
    [ ${RET_CODE} -ne 0 ] && bail "Unable to unpack ${SDK_ARTIFACTS[${c}]}"
done

# 2) Generating Images
header1 "Generating images"
echo "${SDK_BUILD_LAUNCHER} --workspace ${WORKSPACE} --image_size ${SIZE_IMG}"
bash "${SDK_BUILD_LAUNCHER}" --workspace "${WORKSPACE}" --image_size "${SIZE_IMG}"
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Image creation failed at install-prodfs-sdk"

header2 "Copying Artifacts"
# Verification of the folder
mkdir -pv "${SDK_OUTPUT}"

# 3) Copying images
OUTPUT_ARTIFACTS=(images)
for ARTIFACT in "${OUTPUT_ARTIFACTS[@]}"; do
    header3 "Copying ${ARTIFACT}"
    if [ -d "${WORKSPACE}/release/${ARTIFACT}" ]; then
        echo "rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/release/${ARTIFACT} ${SDK_OUTPUT}"
        rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/release/${ARTIFACT} ${SDK_OUTPUT}
    else
        echo "Directory ${WORKSPACE}/release/${ARTIFACT} is not available"
    fi
done

# 4) Copying XQCNs
# NOTE: This section affects the release area contents
if  [[ ! ${CAS_TARGET_HW} =~ imx8 ]]; then
    header2 "COPYING xQCN FILES TO THE SDK RELEASE AREA"
    #Getting xqcn files from corresponding release area
    [ ! -d "${BASELINE_RELEASE_PATH}" ] &&  bail "Unable to locate ${BASELINE_RELEASE_PATH}"
    pushd "${BASELINE_RELEASE_PATH}" &>/dev/null
        xqcn_files=($(find . -name '*.xqcn' -type f))
        for xqcn in "${xqcn_files[@]}"; do
            xqcn_path=$(dirname "${xqcn}")
            if [ ! -d "${SDK_OUTPUT}/${xqcn_path}" ]; then
                mkdir -p "${SDK_OUTPUT}/${xqcn_path}"
            fi
            echo "cp ${xqcn} ${SDK_OUTPUT}/${xqcn_path}/"
            cp "${xqcn}" "${SDK_OUTPUT}/${xqcn_path}"/
            RET_CODE=$((RET_CODE + $?))
        done
        #Copy HW_to_QCN_table.txt file if exists.
        if [[ ${CAS_TARGET_HW} =~ sa*15m ]]; then
            hw_to_xqcn_prefix=${CAS_TARGET_HW^^}
            hw_to_xqcn_prefix=${hw_to_xqcn_prefix::-1}
            hw_to_xqcn_filename="${hw_to_xqcn_prefix}_HW_to_QCN_table.txt"
        else
            hw_to_xqcn_filename=""
        fi
        if [ ! -z "${hw_to_xqcn_filename}" ]; then
            hw_to_xqcn_table=($(find . -name "${hw_to_xqcn_filename}" -type f))
            for atable in "${hw_to_xqcn_table[@]}"; do
                hw_to_xqcn_table_path=$(dirname "${atable}")
                mkdir -p "${SDK_OUTPUT}/${hw_to_xqcn_table_path}"
                echo "cp ${atable} ${SDK_OUTPUT}/${hw_to_xqcn_table_path}/"
                cp "${atable}" "${SDK_OUTPUT}/${hw_to_xqcn_table_path}"/
                RET_CODE=$((RET_CODE + $?))
            done
        fi
    popd &>/dev/null
    [ ${RET_CODE} -ne 0 ] && bail "Unable to complete upload of xqcn files to ${SDK_OUTPUT}"
fi

# 5) Adding linux-dtsi.tar.gz into sdk release folder
header2 "Adding linux-dtsi.tar.gz"
[ ! -d "${BASELINE_RELEASE_PATH}" ] &&  bail "Unable to locate ${BASELINE_RELEASE_PATH}"
pushd "${BASELINE_RELEASE_PATH}" &>/dev/null
    LINUX_DTSI_PATH="$(find . -name ${LINUX_DTSI} -exec dirname {} \;)"      # File's Path
    if [ -d "${LINUX_DTSI_PATH}" ]; then                                     # File Found
        echo "cp ${LINUX_DTSI_PATH}/${LINUX_DTSI} ${SDK_OUTPUT}/${LINUX_DTSI_PATH}"
        cp "${LINUX_DTSI_PATH}/${LINUX_DTSI}" "${SDK_OUTPUT}/${LINUX_DTSI_PATH}"
    else
        echo "${LINUX_DTSI} not found for this Baseline"
    fi
popd &>/dev/null

RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to complete upload of images to ${SDK_OUTPUT}"

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
