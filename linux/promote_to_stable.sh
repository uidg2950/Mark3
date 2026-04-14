#!/bin/bash
# ******************************************************************************
# *   Copyright (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: promote_to_stable.sh
# *
# *   Description: Merge to stable branch from a manifest of daily build.
# *
# *      Features: +Merge to stable branch using non-fast-forward method
# *                to preserve the complete history of the branch.
# ******************************************************************************

LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee ${LOGFILE});

#----------------------------------------------------------- #
#All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

# Command line parameters
export WORKSPACE=${1}     # Commonly the path of Jenkins workspace of running job
export BASELINE_NAME=${2} # Ex: otp-mdm9x28-2.y_JENKINS_1654
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"

echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    bail "Illegal number of parameters: $#"
fi

# Sanitize inputs
BASE_BRANCH=$(echo $BASELINE_NAME | sed -e "s/_JENKINS.*$//")
# "rc" will be used to identify the branch with "stable" updates
UPRIGHT_BRANCH=$(echo ${BASE_BRANCH} | sed -e "s/-2.y/-rc-2.y/")

#Default values
PROJECT="otp"       # Ex: Currently only 'otp' supported
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
RET_CODE=0

#Script variables
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"

#Handle exit codes to always promote variables
function on_exit() {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_NAME=${BASELINE_NAME}" | tee "${PROPERTIES_FILE}"
    echo "RET_CODE=${RET_CODE}"           | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename $0) [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

header1 "DETAILS"
echo "WORKSPACE:     	  ${WORKSPACE}"
echo "PROJECT:            ${PROJECT}"
echo "BASELINE_NAME:      ${BASELINE_NAME}"
echo "BASE_BRANCH:        ${BASE_BRANCH}"
echo "UPRIGHT_BRANCH:     ${UPRIGHT_BRANCH}"

header1 "BUILD AREA"
pushd ${WORKSPACE} &>/dev/null
header3 "New Repository for ${BASE_BRANCH} will be created"
repo_init ${PROJECT} ${BASE_BRANCH}
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to repo_init"
popd

header2 "PREPARE WORK AREA"
header3 "Checking out ${BASELINE_NAME} from manifest revision tag"
pushd ${MANIFESTS_DIR} &>/dev/null

# Get commit hash from TAG
commit_hash=$(git rev-list -n 1 tags/$BASELINE_NAME 2>/dev/null)
[ -z "${commit_hash}" ] && RET_CODE=1 && bail "Unable to find commit hash '${commit_hash}'"

header3 "Merge and push"
remote_upright_branch=$(git ls-remote --heads origin "${UPRIGHT_BRANCH}")
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to fetch remote heads"

if [ -n "${remote_upright_branch}" ]; then
    # If stable branch exists, merge daily using non-fast-forward method
    # to preserve the complete history of the branch
    git checkout origin/$UPRIGHT_BRANCH
    RET_CODE=$((RET_CODE + $?))
    [ ${RET_CODE} -ne 0 ] && bail "Unable to checkout origin/${UPRIGHT_BRANCH}"

    commit_msg="Promotion of ${BASELINE_NAME}"
    echo "git merge --no-ff ${commit_hash} -m \"${commit_msg}\""
    git merge --no-ff $commit_hash -m "${commit_msg}"
    RET_CODE=$((RET_CODE + $?))
    [ ${RET_CODE} -ne 0 ] && bail "Unable to merge"
else
    echo "Upright branch '${UPRIGHT_BRANCH}' don't exists. A new one will be created on remote."
    git checkout $commit_hash
fi

echo "git push origin HEAD:refs/heads/${UPRIGHT_BRANCH}"
git push origin HEAD:refs/heads/$UPRIGHT_BRANCH
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to push to ${UPRIGHT_BRANCH}"
popd
