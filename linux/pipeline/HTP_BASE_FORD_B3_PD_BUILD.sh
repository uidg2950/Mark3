#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_BASE_FORD_B3_PD_BUILD.sh
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source ${WORKSPACE}/.launchers/linux/common.lib

# Jenkins environment
EXTERNAL_PACKAGE=${EXTERNAL_PACKAGE}
EXTERNAL_BRANCH=${EXTERNAL_BRANCH}
BASE_VERSION=${BASE_VERSION}
BUILD_CLOBBER=${BUILD_CLOBBER}
BUILD_NUMBER=${BUILD_NUMBER}
BUILD_RPM=${BUILD_RPM}
CAS_TARGET_HW=${CAS_TARGET_HW}
FLAVOR=${FLAVOR}
JOB_NAME=${JOB_NAME}
NEW_VERSION=${NEW_VERSION}
PREVIOUS_VERSION=${PREVIOUS_VERSION}
OTP_BASELINE=${OTP_BASELINE}
PROJECT=${PROJECT}
PUSH_RESULTS=${PUSH_RESULTS}
RELEASE_ID=${RELEASE_ID}
UPDATE_BANNER=${UPDATE_BANNER}
WORKSPACE=${WORKSPACE}


if [ -z ${JOB_NAME} ];then
    echo "Error: JOB_NAME is not defined, are you running from Jenkins?"
    exit 1
fi

if [ "${NEW_VERSION}" == "-" ] || [ -z "${NEW_VERSION}" ]; then
    if [ "${PUSH_RESULTS}" == "true" ]; then
        echo "ERROR: NEW_VERSION parameter needs to be set if pushing results"
        exit 1
    fi
        BASELINE_NAME=${CAS_TARGET_HW}-${BASE_VERSION}_JENKINS_${BUILD_NUMBER}
else
    if [ "${PUSH_RESULTS}" != "true" ]; then
        echo "ERROR: PUSH_RESULTS needs to be set if NEW_VERSION is set"
        exit 1
    fi
    BASELINE_NAME=${NEW_VERSION}
fi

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

export BUILD_SHARE="/u01/app/jenkins/builds/DSU/${JOB_NAME}"
if [ -d "${BUILD_SHARE}" ] && [ ! -z ${JOB_NAME} ]; then
    header1 "CLEANING BUILD_SHARE"
    echo "Cleaning area for ${BUILD_SHARE}"
    ERASE=$(ls -1 ${BUILD_SHARE})
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${BUILD_SHARE}/${FILE}"
        rm -rf ${BUILD_SHARE}/${FILE}
    done
else
    mkdir -p ${BUILD_SHARE} --verbose
fi

header1 "JENKINS ENVIRONMENT"
echo "EXTERNAL_PACKAGE=${EXTERNAL_PACKAGE}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BUILD_RPM=${BUILD_RPM}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "FLAVOR=${FLAVOR}"
echo "PREVIOUS_VERSION=${PREVIOUS_VERSION}"
echo "OTP_BASELINE=${OTP_BASELINE}"
echo "PROJECT=${PROJECT}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "UPDATE_BANNER=${UPDATE_BANNER}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "WORKSPACE=${WORKSPACE}"
echo ""

# Build Script
BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/base_ford_b3_pd_build.sh"

header1 "START BUILD"
RET_CODE=0

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

echo "ssh -tt localhost bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${OTP_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${PREVIOUS_VERSION} ${EXTERNAL_PACKAGE} ${EXTERNAL_BRANCH} ${RELEASE_ID}"
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${OTP_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${PREVIOUS_VERSION} ${EXTERNAL_PACKAGE} ${EXTERNAL_BRANCH} ${RELEASE_ID}"
RET_CODE=$?

export TELEMATICS_DIR="/u01/app/jenkins/releases/${RELEASE_ID}"

if [ "${RET_CODE}" -eq 0 ]; then
      ARTIFACTS=(metrics docs images ford_na_versions.txt)
      if [ "${PUSH_RESULTS}" == "true" ]; then
         header1 "Copying OFFICIAL IMAGES"
         mkdir -pv "${TELEMATICS_DIR}/${NEW_VERSION}-devel"
         DESTINATION_DIR="${TELEMATICS_DIR}/${NEW_VERSION}-devel"
      else
         DESTINATION_DIR="${BUILD_SHARE}/release"
      fi
      for ARTIFACT in "${ARTIFACTS[@]}"; do
      header1 "Copying ${ARTIFACT}"
         if [ -d "${WORKSPACE}/release/${ARTIFACT}" ]; then
            echo "rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/release/${ARTIFACT} ${DESTINATION_DIR}"
            rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/release/${ARTIFACT} ${DESTINATION_DIR}
         else
            echo "Directory ${WORKSPACE}/release/${ARTIFACT} is not available"
         fi
      done
else
    echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"
fi

header1 "copying logs"
if [ -d "${WORKSPACE}/logs" ]; then
    echo "rsync -av --no-o --no-g --delete --exclude=\".*\" ${WORKSPACE}/logs ${BUILD_SHARE}"
    rsync -av --no-o --no-g --delete --exclude=".*" "${WORKSPACE}/logs" "${BUILD_SHARE}"
else
    echo "Directory ${WORKSPACE}/logs is not available"
fi

header1 "COPYING EVERYTHING ELSE"
FILES=(build_manifest.xml change-log.txt change-summary.txt ford_na_versions.txt)
for FILE in "${FILES[@]}"; do
    FILE_COPY=${WORKSPACE}/${FILE}
    [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BUILD_SHARE}"
    [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BASELINE_DOC_DIR}"
done

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
