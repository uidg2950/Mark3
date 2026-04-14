#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_PSV_KW.sh
# *
# *
# *  Description: Executes review_kw.sh for KW analysis
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

echo "Import library .launchers/linux/common.lib"
source .launchers/linux/common.lib

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
BASELINE_NAME=${3}
PROJECT=${4}
JOB_NAME=${5}
GERRIT_CHANGE_NUMBER=${6}
GERRIT_PATCHSET_NUMBER=${7}
GERRIT_PROJECT=${8}
KLOCWORK_SERVER=${9}
KLOCWORK_PROJECT=${10}

BASELINE_DOC_DIR="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}"

BUILD_SHARE="/u01/app/jenkins/builds/DSU/${JOB_NAME}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}"

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "PROJECT=${PROJECT}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "GERRIT_PROJECT=${GERRIT_PROJECT}"
echo "GERRIT_CHANGE_NUMBER=${GERRIT_CHANGE_NUMBER}"
echo "GERRIT_PATCHSET_NUMBER=${GERRIT_PATCHSET_NUMBER}"
echo "KLOCWORK_PROJECT=${KLOCWORK_PROJECT}"
echo "KLOCWORK_SERVER=${KLOCWORK_SERVER}"
echo "JOB_NAME=${JOB_NAME}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo ""

BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/review/review_kw.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${JOB_NAME} ${KLOCWORK_PROJECT} ${KLOCWORK_SERVER} ${RELEASE_ID} ${GERRIT_PROJECT} ${GERRIT_PROJECT}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${JOB_NAME} ${KLOCWORK_PROJECT} ${KLOCWORK_SERVER} ${RELEASE_ID} ${GERRIT_PROJECT}"
RET_CODE=$?

header1 "COPYING REPORT"
FILES=(kw_report.txt kw_report_c_cpp.txt kw_report_misra_c.txt kw_build.log)
for FILE in "${FILES[@]}"; do
    FILE_COPY=${WORKSPACE}/${FILE}
    [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BUILD_SHARE}"
    [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BASELINE_DOC_DIR}"
done

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}