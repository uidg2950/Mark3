#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins environment
BASE_VERSION=${BASE_VERSION}
BUILD_CLOBBER=${BUILD_CLOBBER}
BUILD_RPM=${BUILD_RPM}
CAS_TARGET_HW=${CAS_TARGET_HW}
FLAVOR=${FLAVOR}
JOB_NAME=${JOB_NAME}
PREVIOUS_BASELINE=${PREVIOUS_BASELINE}
PROJECT=${PROJECT}
PUSH_RESULTS=${PUSH_RESULTS}
RELEASE_ID=${RELEASE_ID}
UPDATE_BANNER=${UPDATE_BANNER}
WORKSPACE=${WORKSPACE}

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/pipeline.lib

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "PROJECT=${PROJECT}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "BUILD_NUMBER=${BUILD_NUMBER}"
echo "NEW_VERSION=${NEW_VERSION}"
echo "MODEM_TAG=${MODEM_TAG}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "BUILD_RPM=${BUILD_RPM}"
echo "UPDATE_BANNER=${UPDATE_BANNER}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"

# Sanitize inputs
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)

# Environment checkups
check_release_drive || bail "shared drive /u01/app/jenkins/releases/ in not available"

export BUILD_SHARE="/u01/app/jenkins/builds/DSU/${JOB_NAME}"
if [ -d "${BUILD_SHARE}" ] && [ -n ${JOB_NAME} ]; then
    header1 "CLEANING BUILD_SHARE"
    echo "Cleaning area for ${BUILD_SHARE}"
    ERASE=$(ls -1 ${BUILD_SHARE})
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${BUILD_SHARE}/${FILE}"
        rm -rf ${BUILD_SHARE}/${FILE}
        [ $? -ne 0 ] && echo "ERROR: failed to delete ${FILE}" && exit 13
    done
else
    mkdir -p ${BUILD_SHARE} --verbose
fi

BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/modem_build.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} \""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS}"
RET_CODE=$?

header1 "GETTING BASELINE_NAME"
MODEM_DIR="${WORKSPACE}/package/qualcomm/qcom-modem"
MODEM_GIT_DIR="${MODEM_DIR}/.git"
BASELINE_NAME=$(git --git-dir=${MODEM_GIT_DIR} describe)

# NOTE: BASELINE_NAME is calculated after compilation
export BASELINE_DOC_DIR="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}"
if [ -d "${BASELINE_DOC_DIR}" ] && [ ! -z "${BASELINE_NAME}" ]; then
    header1 "CLEANING BASELINE_DOC_DIR"
    echo "Cleaning area for ${BASELINE_DOC_DIR}"
    ERASE=$(ls -1 ${BASELINE_DOC_DIR})
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${BASELINE_DOC_DIR}/${FILE}"
        rm -rf ${BASELINE_DOC_DIR}/${FILE}
    done
fi
mkdir -p ${BASELINE_DOC_DIR} --verbose

if [ "${RET_CODE}" -eq 0 ]; then
    ARTIFACTS=(metrics docs images)
    for ARTIFACT in "${ARTIFACTS[@]}"; do
        header1 "Copying ${ARTIFACT}"
        if [ -d "${WORKSPACE}/release/${ARTIFACT}" ]; then
            create_dir_tree "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release"
            echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release"
            rsync -av --no-o --no-g --delete "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release"
            RET_CODE=$((${RET_CODE} + $?))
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
        echo "rsync -av --no-o --no-g --delete --exclude=\".*\" ${WORKSPACE}/logs ${BUILD_SHARE}"
        rsync -av --no-o --no-g --delete --exclude=".*" "${WORKSPACE}/logs" "${BUILD_SHARE}"
        RET_CODE=$((${RET_CODE} + $?))
    fi
else
    echo "Directory ${WORKSPACE}/logs is not available"
fi


header1 "COPYING EVERYTHING ELSE"
FILES=(build_manifest.xml change-log.txt change-summary.txt otp_versions.txt repo_audit)
for FILE in "${FILES[@]}"; do
    FILE_COPY=${WORKSPACE}/${FILE}
    if [ -z "${DRY_RUN}" ]; then
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BUILD_SHARE}"
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BASELINE_DOC_DIR}"
    fi
done

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
