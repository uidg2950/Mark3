#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: CTP_PD_Build.sh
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
CAS_TARGET_HW=${4}
FLAVOR=${5}
BUILD_CLOBBER=${6}
UPDATE_BANNER=${7}
PUSH_RESULTS=${8}
BUILD_NUMBER=${9}
BUILD_RPM=${10}
OTP_PROJECT=${11}
OTP_VERSION=${12}
PRODUCT_VERSION=${13}
FORD_EXTERNAL_PROJECT=${14}    # ford_g3/manifest
FORD_EXTERNAL_BRANCH=${15}     # bundle4-int
FORD_TCU_BASELINE=${16}         # TCU_B4_07.00.012 (Golden Baseline)

# To create separated artifacts
POSTFIX=""

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/pipeline.lib

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "PROJECT=${PROJECT}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "FLAVOR=${FLAVOR}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "BUILD_RPM=${BUILD_RPM}"
echo "UPDATE_BANNER=${UPDATE_BANNER}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "BUILD_NUMBER=${BUILD_NUMBER}"
echo "OTP_PROJECT=${OTP_PROJECT}"
echo "OTP_VERSION=${OTP_VERSION}"
echo "PRODUCT_VERSION=${PRODUCT_VERSION}"

# Sanitize inputs
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)

# Environment checkups
check_release_drive || bail "shared drive /u01/app/jenkins/releases/ in not available"

BASELINE_NAME=${PRODUCT_VERSION}-${OTP_VERSION}${POSTFIX}

# Cleanup
header3 "Cleaning stage locations"
BASELINE_DOC_DIR=$(clean_document_drive ${RELEASE_ID} ${BASELINE_NAME} dry_run)
BUILD_SHARE=$(clean_build_drive ${JOB_NAME} dry_run)

header1 "Calculated values"
echo "JOB_NAME=${JOB_NAME}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo ""

BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/ctp/base_ctp_pd_build.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASELINE_NAME} ${PRODUCT_VERSION} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${BUILD_NUMBER} ${OTP_PROJECT} ${OTP_VERSION} ${FORD_EXTERNAL_PROJECT} ${FORD_EXTERNAL_BRANCH} ${FORD_TCU_BASELINE}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASELINE_NAME} ${PRODUCT_VERSION} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${BUILD_NUMBER} ${OTP_PROJECT} ${OTP_VERSION} ${FORD_EXTERNAL_PROJECT} ${FORD_EXTERNAL_BRANCH} ${FORD_TCU_BASELINE}"
RET_CODE=$?

if [ "${RET_CODE}" -eq 0 ]; then
    ARTIFACTS=(metrics docs images)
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
        echo "rsync -av --no-o --no-g --delete --exclude=\".*\" ${WORKSPACE}/logs/ ${BUILD_SHARE}/logs${POSTFIX}"
        rsync -av --no-o --no-g --delete --exclude=".*" "${WORKSPACE}/logs/" "${BUILD_SHARE}/logs${POSTFIX}"
        RET_CODE=$((${RET_CODE} + $?))
    fi
else
    echo "Directory ${WORKSPACE}/logs is not available"
fi

header1 "copying fs tarball"
copy_fs_tarball ${WORKSPACE} ${BUILD_SHARE} ${BASELINE_NAME} ${DRY_RUN}

header1 "COPYING EVERYTHING ELSE"
FILES=(build_manifest.xml change-log.txt change-summary.txt otp_versions.txt repo_audit "${BASELINE_NAME}.patch")
for FILE in "${FILES[@]}"; do
    FILE_COPY=${WORKSPACE}/${FILE}
    if [ -z "${DRY_RUN}" ]; then
        [ -f "${FILE_COPY}" ] && cp -vf ${FILE_COPY} ${BUILD_SHARE}
        [ -f "${FILE_COPY}" ] && cp -vf ${FILE_COPY} ${BASELINE_DOC_DIR}
    fi
done

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}