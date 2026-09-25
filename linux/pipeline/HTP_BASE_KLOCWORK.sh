#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2018 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_BASE_KLOCWORK.sh
# *
# *
# *  Description:
# *    Wrapper of KWMark.sh script, this will evaluate the current build
# *    to categorized it as a daily build or a release candidate
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
BASELINE_NAME=${3}
BASE_VERSION=${4}
CAS_TARGET_HW=${5}
NEW_VERSION=${6}
PREVIOUS_BASELINE=${7}
PUSH_RESULTS=${8}
BUILD_NUMBER=${9}
KLOCWORK_PROJECT=${10}
KLOCWORK_SERVER=${11}

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/pipeline.lib"
source "${WORKSPACE}/.launchers/linux/artifactory.lib"

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "NEW_VERSION=${NEW_VERSION}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "BUILD_NUMBER=${BUILD_NUMBER}"
echo "KLOCWORK_PROJECT=${KLOCWORK_PROJECT}"
echo "KLOCWORK_SERVER=${KLOCWORK_SERVER}"

# Sanitize inputs
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)
if [[ -z "${WORKSPACE}" ]] || [[ -z "${BUILD_NUMBER}" ]]; then
    bail "WORKSPACE or BUILD_NUMBER cannot be empty"
fi

# Environment checkups
check_release_drive || bail "shared drive /u01/app/jenkins/releases/ in not available"

if [[ "${NEW_VERSION}" == "-" ]]; then
    # OSS build need a different name to differentiate from the mainline build
    if [[ "${RELEASE_ID}" =~ otp-oss.* ]]; then
        KLOCWORK_BUILD="${BASELINE_NAME}"
    else
        KLOCWORK_BUILD="${PREVIOUS_BASELINE}-INTER-${BUILD_NUMBER}"
    fi
else
    KLOCWORK_BUILD="${BASELINE_NAME}"
fi

BUILD_SHARE=$(clean_build_drive "${JOB_NAME}" dry_run)
DEVEL_SHARE="/u01/app/jenkins/releases/${RELEASE_ID}/${NEW_VERSION}-devel/klockwork/"
header1 "Calculated values"
echo "KLOCWORK_BUILD=${KLOCWORK_BUILD}"
BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/KWMark.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${KLOCWORK_PROJECT} ${KLOCWORK_BUILD} ${KLOCWORK_SERVER} ${RELEASE_ID} ${PUSH_RESULTS} ${CAS_TARGET_HW} ${BASE_VERSION}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${KLOCWORK_PROJECT} ${KLOCWORK_BUILD} ${KLOCWORK_SERVER} ${RELEASE_ID} ${PUSH_RESULTS} ${CAS_TARGET_HW} ${BASE_VERSION}"
RET_CODE=$?

header1 "Create destination folders"

echo "mkdir -p ${BUILD_SHARE}"
mkdir -p ${BUILD_SHARE}

echo "mkdir -p ${DEVEL_SHARE}"
mkdir -p ${DEVEL_SHARE}

echo "mkdir -p ${DEVEL_SHARE}/logs"
mkdir -p ${DEVEL_SHARE}/logs

ARTIFACTS=(klocwork)
for ARTIFACT in "${ARTIFACTS[@]}"; do
    header1 "Copying ${ARTIFACT}"
    if [[ -d "${WORKSPACE}/${ARTIFACT}" ]]; then
        if [[ -z "${DRY_RUN}" ]]; then
            [[ -d "${BUILD_SHARE}/${ARTIFACT}" ]] && rm -rf $"{BUILD_SHARE}/${ARTIFACT}"
            echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/${ARTIFACT}/ ${BUILD_SHARE}/${ARTIFACT}"
            rsync -av --no-o --no-g --delete "${WORKSPACE}/${ARTIFACT}/" "${BUILD_SHARE}/${ARTIFACT}"
            RET_CODE=$((${RET_CODE} + $?))
        fi
    else
        echo "Directory ${WORKSPACE}/${ARTIFACT} is not available"
    fi
done

# Upload and create a tarball
copy_kw_kb "${WORKSPACE}" "${DEVEL_SHARE}" "${DRY_RUN}"

# Calculate the artifacts
ARTIFACTS="klocwork_kb.tar.gz"
if [[ "${PUSH_RESULTS}" == "true" ]]; then
    upload_artifacts "${WORKSPACE}" "${RELEASE_ID}" "${BASELINE_NAME}" "${ARTIFATCS}" "${DRY_RUN}"
fi

header1 "copying logs"
if [ -d "${WORKSPACE}/logs" ]; then
    if [ -z "${DRY_RUN}" ]; then
        echo "rsync -av --exclude=\".*\" ${WORKSPACE}/logs ${DEVEL_SHARE}/logs"
        rsync -av --exclude=".*" "${WORKSPACE}/logs" "${DEVEL_SHARE}/logs"
        RET_CODE=$((RET_CODE + $?))
    fi
else
    echo "Directory ${WORKSPACE}/logs is not available"
fi
echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
