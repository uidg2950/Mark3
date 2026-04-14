#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Script: promote.sh
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")

echo "START: ${SCRIPT_NAME} $(date)"

# Command line arguments
[[ "$#" -ne 4 ]] && usage

usage(){
  echo "Usage: "
  echo -e "\t${SCRIPT_NAME} REPOSITORY BUILD_TAG BUILD_ID"
  exit 13
}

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
            rm -rf "${FILE}" 2>/dev/null
            ret_code=$((ret_code + $?))
        fi
    done
    popd >/dev/null

    return ${ret_code}
}

function on_exit {
    echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

echo "Import library .launchers/linux/common.lib"
source .launchers/linux/common.lib

REPOSITORY="${1?REPOSITORY is required}"        # e.g.: sa415m-le-1-7_test_device
BUILD_TAG="${2?BUILD_TAG is required}"          # e.g.: r00060.1
BUILD_ID="${3?BUILD_ID is required}"            # e.g.: LE.UM.3.2.1.c1-00800-sa415m
JOB_BASE_NAME="${4?JOB_BASE_NAME is required}"  # e.g.: SA515M-LE-2-0_APSS_BUILD

RELEASE_ID="Qualcomm"
BUILD_DIR="/u01/app/jenkins/builds/${RELEASE_ID}/${JOB_BASE_NAME}/${BUILD_ID}"
TELEMATICS_DIR="/u01/app/jenkins/releases/${RELEASE_ID}/"
RELEASE_DIR="${TELEMATICS_DIR}/${REPOSITORY}/${BUILD_TAG}/${BUILD_ID}"

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "REPOSITORY         ${REPOSITORY}"
echo "BUILD_TAG          ${BUILD_TAG}"
echo "BUILD_ID           ${BUILD_ID}"
echo ""
echo "RELEASE_DIR        ${RELEASE_DIR}"
echo ""

# Start execution
RET_CODE=0
[[ ! -d "${BUILD_DIR}" ]] && bail "Directory ${BUILD_DIR} is not available"

# Clean-up
mkdir -pv "${RELEASE_DIR}"
clean_directory "${RELEASE_DIR}" || echo "WARNING: unable to clean ${RELEASE_DIR}"
RET_CODE2=1
RSYNC_TRY=1
echo "Removing previous rsync logs"
rm rsync_*.log 2>/dev/null

# Copying
while [[ "${RET_CODE2}" -gt 0 && ${RSYNC_TRY} -le 5 ]]; do
    echo "rsync try [${RSYNC_TRY}]"
    echo "rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace ${BUILD_DIR}/ ${RELEASE_DIR} 2>rsync_try_${RSYNC_TRY}.log"
    rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace "${BUILD_DIR}"/ "${RELEASE_DIR}" 2>rsync_try_${RSYNC_TRY}.log
    RET_CODE2=$?
    RSYNC_TRY=$((RSYNC_TRY + 1))
done

if [[ "${RET_CODE2}" -gt 0 ]]; then
    echo "Errors while trying to rsync to ${RELEASE_DIR}:"
    cat rsync_try_*.log
fi
RET_CODE=$((RET_CODE + RET_CODE2))