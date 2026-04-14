#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *    HTP_BASE_DEPLOY.sh
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

clean_directory()
{
    local directory=${1? directory is required}
    local dry_run=$2

    local ret_code=0

    pushd "${directory}" >/dev/null
    ERASE=($(ls -1))
    for FILE in "${ERASE[@]}"; do
        if [ -z "${dry_run}" ]; then
            echo "rm -rf ${FILE}"
            rm -rf ${FILE} 2>/dev/null
            ret_code=$((ret_code + $?))
        fi
    done
    popd >/dev/null

    return ${ret_code}
}

# Jenkins environment
BASELINE_NAME=${1}
BUILD_FILES_URL=${2}
PUSH_RESULTS=${3}
RELEASE_ID=${4}
JOB_NAME=${5}
DELTA_STAGE=${6}
REFACTORING=${7}


# It's very important to check the baseline name because next steps can
# delete all the share drive structure
if [ -z "${BASELINE_NAME}" ];then
    echo "Error: BASELINE_NAME is not defined, are you running from Jenkins?"
    exit 1
fi

echo "Import common.lib library"
source "${BUILD_FILES_URL}/.launchers/linux/common.lib"

header1 "JENKINS ENVIRONMENT"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BUILD_FILES_URL=${BUILD_FILES_URL}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "JOB_NAME=${JOB_NAME}"
echo "DELTA_STAGE=${DELTA_STAGE}"
echo "REFACTORING=${REFACTORING}"
echo ""

BUILD_DIR="/u01/app/jenkins/builds/DSU/${JOB_NAME}"
DOCUMENTS_DIR="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}"
TELEMATICS_DIR="/u01/app/jenkins/releases/${RELEASE_ID}"

# check for officialness
if [ "${DELTA_STAGE}" == "true" ]; then
    LAST_SUCCESSFUL_DIR="${TELEMATICS_DIR}/daily_testing"
else
    if [[ ! "${BASELINE_NAME}" =~ ^(MODEM.*|r[0-9]*.*|None) ]]; then
        echo "it contains otp"
        LAST_SUCCESSFUL_DIR="${TELEMATICS_DIR}/last_successful"
    else
        echo "must be a modem build"
        LAST_SUCCESSFUL_DIR="${TELEMATICS_DIR}/last_successful_modem"
    fi
fi

if [ "${PUSH_RESULTS}" == "true" ]; then
    RELEASE_DIR="${TELEMATICS_DIR}/${BASELINE_NAME}-devel"
elif [[ ! "${REFACTORING}" =~ .*JENKINS.*  ]] && [[ "${REFACTORING}" == "${BASELINE_NAME}" ]]; then
    # Due Refactoring.
    RELEASE_DIR="${TELEMATICS_DIR}/${BASELINE_NAME}-devel"
fi

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "BASELINE_NAME         ${BASELINE_NAME}"
echo "BUILD_DIR             ${BUILD_DIR}"
echo "BUILD_FILES_URL       ${BUILD_FILES_URL}"
echo "DOCUMENTS_DIR         ${DOCUMENTS_DIR}"
echo "PUSH_RESULTS          ${PUSH_RESULTS}"
echo "RELEASE_ID            ${RELEASE_ID}"
echo "JOB_NAME              ${JOB_NAME}"
echo "RELEASE_DIR           ${RELEASE_DIR}"
echo "LAST_SUCCESSFUL_DIR   ${LAST_SUCCESSFUL_DIR}"
echo "DELTA_STAGE           ${DELTA_STAGE}"
echo "REFACTORING           ${REFACTORING}"
echo ""

if [ ! -d "${LAST_SUCCESSFUL_DIR}" ]; then
    echo "WARNING: ${LAST_SUCCESSFUL_DIR} does not exists... creating"
    mkdir -pv "${LAST_SUCCESSFUL_DIR}"
fi

header1 "COPY NEW IMAGES"
RET_CODE=0
if [ -d "${BUILD_DIR}" ]; then
    mkdir -pv "${LAST_SUCCESSFUL_DIR}" --verbose 2> /dev/null

    # Due to the latest problems with rsync and the dpfil02 directory, let's try to delete the previous contents
    echo "clean_directory ${LAST_SUCCESSFUL_DIR}"
    clean_directory "${LAST_SUCCESSFUL_DIR}" || echo "WARNING: unable to clean ${LAST_SUCCESSFUL_DIR}"

    RET_CODE2=1
    RSYNC_TRY=1
    echo "Removing previous rsync logs"
    rm rsync_*.log 2>/dev/null
    while [[ "${RET_CODE2}" -gt 0 && ${RSYNC_TRY} -le 5 ]]; do
        echo "rsync try ${RSYNC_TRY}"
        echo "rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace ${BUILD_DIR}/ ${LAST_SUCCESSFUL_DIR} 2>rsync_try_${RSYNC_TRY}.log"
        rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace "${BUILD_DIR}"/ "${LAST_SUCCESSFUL_DIR}" 2>rsync_try_${RSYNC_TRY}.log
        RET_CODE2=$?
        RSYNC_TRY=$((RSYNC_TRY + 1))
    done
    if [ $RET_CODE2 -gt 0 ]; then
        echo "Errors while trying to rsync to ${LAST_SUCCESSFUL_DIR}:"
        cat rsync_try_*.log
    fi
    RET_CODE=$((RET_CODE + RET_CODE2))

    # In case of REFACTORING a baseline the images have to be saved.
    if [ "${PUSH_RESULTS}" == "true" ] || [[ ! "${REFACTORING}" =~ .*JENKINS.* ]]; then
        header1 "COPY OFFICIAL IMAGES"
        mkdir -pv "${TELEMATICS_DIR}" --verbose 2> /dev/null

        RET_CODE2=1
        RSYNC_TRY=1
        while [[ "${RET_CODE2}" -gt 0 && ${RSYNC_TRY} -le 5 ]]; do
            echo "rsync release try ${RSYNC_TRY}"
            echo "rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace ${BUILD_DIR}/ ${RELEASE_DIR} 2>rsync_release_try_${RSYNC_TRY}.log"
            rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace ${BUILD_DIR}/ ${RELEASE_DIR} 2>rsync_release_try_${RSYNC_TRY}.log
            RET_CODE2=$?
            RSYNC_TRY=$((RSYNC_TRY + 1))
        done
        if [ $RET_CODE2 -gt 0 ]; then
            echo "Errors while trying to rsync to ${RELEASE_DIR}:"
            cat rsync_release_try_*.log
        fi

        RET_CODE=$((RET_CODE + RET_CODE2))
    fi
else
    echo "Directory ${BUILD_DIR} is not available"
fi

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
