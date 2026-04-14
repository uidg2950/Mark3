#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *    git-lfs-to-shared-drive.sh
# *
# *  Description: This script synchronizes the release file (*release.tar.gz)
# *  from the build directory to a designated Git LFS directory
# *
# *****************************************************************************
echo "START: $(basename "$0") $(date)"
# Jenkins environment
RELEASE_ID=${1}
BASELINE_VERSION=${2}
TELEMATICS_DIR="/u01/app/jenkins/releases/${RELEASE_ID}"
BUILD_DIR="${WORKSPACE}"
GIT_LFS_DIR="${TELEMATICS_DIR}/gitlfs_images"
#GIT_LFS_IMAGE=$(find "${BUILD_DIR}" -type f -regex '.*/.*release\.tar\.gz')
GIT_LFS_IMAGE="${BUILD_DIR}/release/images"
GIT_LFS_IMAGE_DIR="${GIT_LFS_DIR}/${BASELINE_VERSION}"
GIT_LFS_RELEASE_DIR="${GIT_LFS_IMAGE_DIR}/release"
echo "##################################################################"
echo "                               DETAILS"
echo
echo "RELEASE_ID            ${RELEASE_ID}"
echo "TELEMATICS_DIR        ${TELEMATICS_DIR}"
echo "GIT_LFS_DIR           ${GIT_LFS_DIR}"
echo "BASELINE_VERSION      ${BASELINE_VERSION}"
echo "##################################################################"
echo ""
if [ ! -d "${GIT_LFS_DIR}" ]; then
    echo "WARNING: ${GIT_LFS_DIR} does not exists... creating"
    mkdir -pv "${GIT_LFS_DIR}"
fi
if [ ! -d "${GIT_LFS_IMAGE_DIR}" ]; then
    echo "WARNING: ${GIT_LFS_IMAGE_DIR} does not exists... creating"
    mkdir -pv "${GIT_LFS_IMAGE_DIR}"
fi
if [ ! -d "${GIT_LFS_RELEASE_DIR}" ]; then
    echo "WARNING: ${GIT_LFS_RELEASE_DIR} does not exists... creating"
    mkdir -pv "${GIT_LFS_RELEASE_DIR}"
fi
RET_CODE=0
RET_CODE2=1
RSYNC_TRY=1
echo "Removing previous rsync logs"
rm rsync_*.log 2>/dev/null
if [ -d "${GIT_LFS_IMAGE}" ]; then
    while [[ "${RET_CODE2}" -gt 0 && ${RSYNC_TRY} -le 5 ]]; do
        echo "rsync try ${RSYNC_TRY}"
        echo "rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace \"${GIT_LFS_IMAGE}\" \"${GIT_LFS_RELEASE_DIR}\" 2>rsync_try_${RSYNC_TRY}.log"
        rsync -av --no-perms --no-owner --no-group --no-links --omit-dir-times --delete --inplace --exclude='.git' "${GIT_LFS_IMAGE}" "${GIT_LFS_RELEASE_DIR}" 2>rsync_try_${RSYNC_TRY}.log
        RET_CODE2=$?
        RSYNC_TRY=$((RSYNC_TRY + 1))
    done
    if [ $RET_CODE2 -gt 0 ]; then
        echo "Errors while trying to rsync to ${GIT_LFS_DIR}:"
        cat rsync_try_*.log
    fi
    RET_CODE=$((RET_CODE + RET_CODE2))
fi
echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
exit ${RET_CODE}
