#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: merge_efs.sh
# *
# *  Description:
# *
# *
# *****************************************************************************

source "${WORKSPACE}"/.launchers/linux/common.lib

WORKSPACE="${WORKSPACE}"
INIT_LOG_URL="${INIT_LOG_URL}"

RELEASE_ID=${1?RELEASE_ID is required}
GERRIT_BRANCH=${2?GERRIT_BRANCH is required}
GERRIT_PATCHSET_NUMBER=${3?GERRIT_PATCHSET_NUMBER is required}
GERRIT_CHANGE_NUMBER=${4?GERRIT_CHANGE_NUMBER is required}
GERRIT_CHANGE_COMMIT_MESSAGE=${5?GERRIT_CHANGE_COMMIT_MESSAGE is required}
# Decoding Commit Message
COMMIT_MESSAGE=$(echo ${GERRIT_CHANGE_COMMIT_MESSAGE} | base64 --decode)

if [ "${RELEASE_ID}" == "otp-1.y" ]; then

    if [[ "${INIT_LOG_URL}" =~ "LEGACY" ]]; then
        BUILD_DIR=/u01/app/jenkins/builds/DSU/HTP_MODEM_1Y_EFS_LEGACY_BUILD/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}
    else
        BUILD_DIR=/u01/app/jenkins/builds/DSU/HTP_MODEM_1Y_EFS_BUILD/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}
    fi

    EFS_BIN_DIR=${WORKSPACE}/qcom-mdm9x15-modem-efs-bin
    REPO=/p1/package/qualcomm/qcom-mdm9x15-modem-efs-bin
elif [ "${RELEASE_ID}" == "otp-mdm9x28-2.y" ]; then
    EFS_BIN_DIR=${WORKSPACE}/qcom-mdm9x28-modem-efs-bin
    BUILD_DIR=/u01/app/jenkins/builds/DSU/HTP_MODEM_MDM9X28_2Y_EFS_BUILD/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}
    REPO=/p1/package/qualcomm/qcom-mdm9x28-modem-efs-bin
fi


echo "##################################################################"
echo "                               DETAILS"
echo "WORKSPACE:                ${WORKSPACE}"
echo "GERRIT_BRANCH:            ${GERRIT_BRANCH}"
echo "GERRIT_PATCHSET_NUMBER:   ${GERRIT_PATCHSET_NUMBER}"
echo "GERRIT_CHANGE_NUMBER:     ${GERRIT_CHANGE_NUMBER}"
echo "BUILD_DIR:                ${BUILD_DIR}"
echo "##################################################################"

if [ -d "${EFS_BIN_DIR}" ]; then
    git --git-dir=${EFS_BIN_DIR}/.git fetch --all --prune
else
    git clone buic-scm:${REPO} ${EFS_BIN_DIR}
fi
cd ${EFS_BIN_DIR}
git show-ref --quiet refs/remotes/origin/${GERRIT_BRANCH}
if [ $? -eq 0 ]; then
    git checkout origin/${GERRIT_BRANCH}
else
    git  checkout origin/master
fi
echo "BUILD_DIR: ${BUILD_DIR}"

rsync -av "${BUILD_DIR}/" "${EFS_BIN_DIR}"
if [ $? -ne 0 ]; then
    bail "Could not fetch files from ${BUILD_DIR}"
fi

git add -A
git commit -m "${COMMIT_MESSAGE}"
if [ $? -ne 0 ]; then
    bail "Could not create commit for ${COMMIT_MESSAGE}"
fi

echo "Appending suffix for ${GERRIT_BRANCH} branch the to avoid conflicts with other branches"
tag_suffix=$(echo "${GERRIT_BRANCH}" | cut -d'_' -f2-)
tag_name="$(echo  "${COMMIT_MESSAGE}" | head -n1 | cut -d ":" -f2 )"
tag_name="${tag_name//[[:blank:]]/}"
tag_name="${tag_name}_${tag_suffix}"
echo "tag name to be used: ${tag_name}"

if [ "$(git tag | grep -c -w ${tag_name} )" == "0" ]; then
    echo "Pushing commit!"
    git push origin HEAD:refs/heads/${GERRIT_BRANCH}
    if [ $? -ne 0 ]; then
        bail "Could not push commit to ${GERRIT_BRANCH}"
    fi
    echo "Creating tag ${tag_name} and pushing it"
    git tag "${tag_name}"
    git push origin "${tag_name}"
    RET_CODE=$?
else
    bail "ERROR: tag ${tag_name} already exists"
fi

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
