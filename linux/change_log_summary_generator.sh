#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: change_log_summary_generator.sh
# *
# *  Description:Generate change log and change summary
# *
# *
# *****************************************************************************
LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee ${LOGFILE});

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1}
export PROJECT=${2}
export BASE_VERSION=${3}
export BASELINE_NAME=${4}
export PREVIOUS_BASELINE=${5}
export CAS_TARGET_HW=${6}

echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib

if [ "$#" -lt 6 ]; then
    bail "Illegal number of parameters: $#"
fi

# SCRIPT VARIABLES
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"
HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"

# Overall return status
RET_CODE=0

# Default values
fw_hal_target_hw_pattern=$(get_fw_hal_target_hw_pattern)

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "WORKSPACE:            ${WORKSPACE}"
echo "PROJECT:              ${PROJECT}"
echo "BASE_VERSION:         ${BASE_VERSION}"
echo "BASELINE_NAME:        ${BASELINE_NAME}"
echo "PREVIOUS_BASELINE:    ${PREVIOUS_BASELINE}"
echo "CAS_TARGET_HW:        ${CAS_TARGET_HW}"
echo ""
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo
echo

header1 "BUILD AREA"
echo "Moving to: ${WORKSPACE}"
cd ${WORKSPACE}

MANIFEST_BRANCH=$(get_manifest_branch ${PROJECT} ${BASE_VERSION} ${CAS_TARGET_HW})

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init ${PROJECT} ${MANIFEST_BRANCH}


header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
if [ -z "${PREVIOUS_BASELINE}" ] ||  [ "${PREVIOUS_BASELINE}" == "-" ]; then
    PREVIOUS_BASELINE=$(get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE})
fi
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
[ "${PREVIOUS_BASELINE}" == "${BASELINE_NAME}" ] && bail "PREVIOUS_BASELINE and BASELINE_NAME are the same"

header2 "REESTABLISH MANIFEST_DIR STATUS"
reestablish_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_BRANCH} ${PREVIOUS_BASELINE}

header2 "REPO SYNC"
if [[ "${CAS_TARGET_HW}" =~ ${fw_hal_target_hw_pattern} ]]; then
    # Double sync is only needed the first time
    if [ ! -d "${FRAMEWORK_MANIFEST_DIR}" ] && [ ! -d "${HAL_MANIFEST_DIR}" ]; then
        echo "repo_sync soft full"
        repo_sync "soft" "full"
        RET_CODE=$((${RET_CODE} + $?))
    fi

    echo "Update remote references, change-log needs them."
    git_update_remote ${FRAMEWORK_MANIFEST_DIR} || ( echo "${FRAMEWORK_MANIFEST_DIR} updated, repo_sync is needed"; repo_sync )
    git_update_remote ${HAL_MANIFEST_DIR} || ( echo "${HAL_MANIFEST_DIR} updated, repo_sync is needed"; repo_sync )
fi
repo_sync
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to sync errors"

header2 "PROMOTE ENV VARIABLES"
echo "Promoting to: ${WORKSPACE}/${JOB_NAME}.properties"
echo "BASELINE_NAME=${BASELINE_NAME}"         >  ${WORKSPACE}/${JOB_NAME}.properties
echo "BUILD_FILES_URL=${WORKSPACE}"           >> ${WORKSPACE}/${JOB_NAME}.properties
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" >> ${WORKSPACE}/${JOB_NAME}.properties
cat "${WORKSPACE}/${JOB_NAME}.properties"


header2 "GENERATE CHANGE-LOG FILES"
generate_change_log ${WORKSPACE} ${PREVIOUS_BASELINE}
RET_CODE=$((${RET_CODE} + $?))
echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
