#!/bin/bash
# ******************************************************************************
# *
# *  (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: CTP_Metrics.sh
# *
# *  Description:
# *         Starter launcher for metrics gathering
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
BASELINE_NAME=${3}
OTP_VERSION=${4}
CAS_TARGET_HW=${5}
BUILD_LOG_URL=${6}
WARNINGS_ONLY=${7}
PACKAGES=${8}
FILTER=${9}

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/pipeline.lib

header1 "JENKINS ENVIRONMENT"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BUILD_LOG_URL=${BUILD_LOG_URL}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "FILTER=${FILTER}"
echo "PACKAGES=${PACKAGES}"
echo "OTP_VERSION=${OTP_VERSION}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "WARNINGS_ONLY=${WARNINGS_ONLY}"
echo "WORKSPACE=${WORKSPACE}"

# Sanitize inputs
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)

# Environment checkups

# Cleanup
header3 "Cleaning stage locations"
BASELINE_DOC_DIR=$(clean_document_drive ${RELEASE_ID} ${BASELINE_NAME} dry_run)
BUILD_SHARE=$(clean_build_drive ${JOB_NAME} dry_run)
PACKAGES="${PACKAGES} log_content"

# With the presence of HAL builds, multiple logs directories can be found
LOG_FILE_DIRS=$(ls -d ${BUILD_SHARE}/logs* | awk '{ ORS = ","; print $1}')

header1 "Calculated values"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo "LOG_FILE_DIRS=${LOG_FILE_DIRS}"
echo "PACKAGES=${PACKAGES}"
echo "OTP_VERSION=${OTP_VERSION}"
echo

header1 "Checking for BASELINE_DOC_DIR"
if [ ! -d "${BASELINE_DOC_DIR}" ]; then
    mkdir -p "${BASELINE_DOC_DIR}" --verbose
fi


header1 "START METRICS"
RET_CODE=0
pushd ${WORKSPACE}

header2 "Find Warnings"
echo "python3 .launchers/warnings_finder.py \"${LOG_FILE_DIRS},${BASELINE_DOC_DIR}\" \"${BASELINE_DOC_DIR}\" \"${WARNINGS_ONLY}\" \"${PACKAGES}\""
python3 .launchers/warnings_finder.py "${LOG_FILE_DIRS},${BASELINE_DOC_DIR}" "${BASELINE_DOC_DIR}" "${WARNINGS_ONLY}" "${PACKAGES}"

header2 "build_metrics_generator"
echo "python3 .launchers/build_metrics_generator.py ${RELEASE_ID} ${BASELINE_NAME} ${BUILD_LOG_URL}"
python3 .launchers/build_metrics_generator.py ${RELEASE_ID} ${BASELINE_NAME} ${BUILD_LOG_URL}

header2 "Gather Build/Testing results"
echo "python3 .launchers/ctp_metrics_generator.py ${RELEASE_ID} ${BASELINE_NAME} ${BUILD_LOG_URL}"
python3 .launchers/ctp_metrics_generator.py ${RELEASE_ID} ${BASELINE_NAME} ${BUILD_LOG_URL}
popd

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
