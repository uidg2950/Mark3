#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_MODEM_KLOCWORK.sh
# *
# *  Description:
# *
# *****************************************************************************
if [[ "$#" -ne 7 ]]; then
    echo "Usage: "
    echo "$0 RELEASE_ID BASELINE_NAME BUILD_LOG_URL WORKSPACE KLOCWORK_SERVER KLOCWORK_PROJECT"
    exit 13
fi
# Jenkins environment
RELEASE_ID=$1
BASELINE_NAME=$2
BASE_VERSION=$3
BUILD_LOG_URL=$4
WORKSPACE=$5
KLOCWORK_SERVER=$6
KLOCWORK_PROJECT=$7

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/pipeline.lib"

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "KLOCWORK_PROJECT=${KLOCWORK_PROJECT}"
echo "KLOCWORK_SERVER=${KLOCWORK_SERVER}"

# Sanitize inputs
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)
if [[ -z "${WORKSPACE}" ]] || [[ -z "${BUILD_NUMBER}" ]]; then
    bail "WORKSPACE or BUILD_NUMBER cannot be empty"
fi

BUILD_SHARE=$(clean_build_drive "${JOB_NAME}" dry_run)

header1 "Calculated values"
BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/KWModem.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${KLOCWORK_PROJECT} ${BASELINE_NAME} ${KLOCWORK_SERVER} ${RELEASE_ID} ${BASE_VERSION}"
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${KLOCWORK_PROJECT} ${BASELINE_NAME} ${KLOCWORK_SERVER} ${RELEASE_ID} ${BASE_VERSION}"
RET_CODE=$?

#if [[ "${RET_CODE}" -eq 0 ]]; then
    ARTIFACTS=(klocwork)
    for ARTIFACT in "${ARTIFACTS[@]}"; do
        header1 "Copying ${ARTIFACT}"
        if [[ -d "${WORKSPACE}/${ARTIFACT}" ]]; then
            if [[ -z "${DRY_RUN}" ]]; then
                [[ -d "${BUILD_SHARE}/${ARTIFACT}" ]] && rm -rf $"{BUILD_SHARE}/${ARTIFACT}"
                echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/${ARTIFACT} ${BUILD_SHARE}"
                rsync -av --no-o --no-g --delete "${WORKSPACE}/${ARTIFACT}" "${BUILD_SHARE}"
                RET_CODE=$((${RET_CODE} + $?))
            fi
        else
            echo "Directory ${WORKSPACE}/${ARTIFACT} is not available"
        fi
    done
#else
#    echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"
#fi

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
