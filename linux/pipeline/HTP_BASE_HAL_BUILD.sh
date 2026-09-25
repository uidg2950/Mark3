#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_BASE_HAL_BUILD.sh
# *
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
PROJECT=${3}
BASE_VERSION=${4}
CAS_TARGET_HW=${5}
FLAVOR=${6}
NEW_VERSION=${7}
PREVIOUS_BASELINE=${8}
BUILD_CLOBBER=${9}
BUILD_RPM=${10}
UPDATE_BANNER=${11}
PUSH_RESULTS=${12}
BUILD_NUMBER=${13}

# To create separated artifacts
POSTFIX="-hal-${CAS_TARGET_HW}"

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/pipeline.lib

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "PROJECT=${PROJECT}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "FLAVOR=${FLAVOR}"
echo "NEW_VERSION=${NEW_VERSION}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "BUILD_RPM=${BUILD_RPM}"
echo "UPDATE_BANNER=${UPDATE_BANNER}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "BUILD_NUMBER=${BUILD_NUMBER}"

# Sanitize inputs
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)

# Environment checkups
check_release_drive || bail "shared drive /u01/app/jenkins/releases/ in not available"

# Calculate BASELINE_NAME. this was calculated at a previous step
BASELINE_NAME=${NEW_VERSION}

# Cleanup
header3 "Cleaning stage locations"
BASELINE_DOC_DIR=$(clean_document_drive ${RELEASE_ID} ${BASELINE_NAME} dry_run) # We don't need to clean as this is not a starter build
BUILD_SHARE=$(clean_build_drive ${JOB_NAME} dry_run)   # We don't need to clean as this is not a starter build

header1 "Calculated values"
echo "JOB_NAME=${JOB_NAME}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo ""

BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/base_hal_build.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${BUILD_NUMBER} ${RELEASE_ID}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${BUILD_NUMBER} ${RELEASE_ID}"
RET_CODE=$?

if [ "${RET_CODE}" -eq 0 ]; then
    # ARTIFACTS=(metrics docs images)
    # We only need the images from this build
    ARTIFACTS=(images)
    for ARTIFACT in "${ARTIFACTS[@]}"; do
        header1 "Copying ${ARTIFACT}"
        if [ -d "${WORKSPACE}/release/${ARTIFACT}" ]; then
            if [ -z "${DRY_RUN}" ]; then
                header3 "create_dir_tree"

                echo "create_dir_tree ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release${POSTFIX}"
                create_dir_tree "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release${POSTFIX}"

                echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release${POSTFIX}"
                rsync -av --no-o --no-g --delete "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release${POSTFIX}"

                RET_CODE=$((${RET_CODE} + $?))
            fi
        else
            echo "Directory ${WORKSPACE}/release/${ARTIFACT} is not available"
        fi
    done
else
    echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"
fi

header1 "copying logs"
if [ -d "${WORKSPACE}/logs" ]; then
    if [ -z "${DRY_RUN}" ]; then
        # keep an eye on the trailing '/'  of the first argument
        echo "rsync -av --no-o --no-g --delete --exclude=\".*\" ${WORKSPACE}/logs/ ${BUILD_SHARE}/logs${POSTFIX}"
        rsync -av --no-o --no-g --delete --exclude=".*" "${WORKSPACE}/logs/" "${BUILD_SHARE}/logs${POSTFIX}"
        RET_CODE=$((${RET_CODE} + $?))
    fi
else
    echo "Directory ${WORKSPACE}/logs is not available"
fi

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}