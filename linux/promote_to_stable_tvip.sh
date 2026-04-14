#!/bin/bash
# ******************************************************************************
# *   Copyright (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: promote_to_stable_tvip.sh
# *
# *   Description: Merge to stable branch using non-fast-forward method
# *                to preserve the complete history of the branch.
# ******************************************************************************

LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee ${LOGFILE});

#----------------------------------------------------------- #
#All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

# Command line parameters
export WORKSPACE=${1}       # Commonly the path of Jenkins workspace of running job
export BASELINE_NAME=${2}   # Ex: TVIP_VUC_V01.38.02 which is handled as TAG

echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    bail "Illegal number of parameters: $#"
fi

#Default values
PROJECT="p1/package/conti/conti-tvip-vuc"
BASE_BRANCH="master"
UPRIGHT_BRANCH="stable"
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
RET_CODE=0

#Script variables
TVIP_DIR=$(basename ${PROJECT})
TVIP_DIR="${WORKSPACE}/${TVIP_DIR}"
GIT_MODULES=("${TVIP_DIR}" "${TVIP_DIR}/Vehicle_Tools" "${TVIP_DIR}/Vehicle_Tools/Autogen")

#Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "PROJECT=${PROJECT}"               | tee "${PROPERTIES_FILE}"
    echo "BASELINE_NAME=${BASELINE_NAME}"   | tee -a "${PROPERTIES_FILE}"
    echo "BASE_BRANCH=${BASE_BRANCH}"       | tee -a "${PROPERTIES_FILE}"
    echo "UPRIGHT_BRANCH=${UPRIGHT_BRANCH}" | tee -a "${PROPERTIES_FILE}"
    echo "RET_CODE=${RET_CODE}"             | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename $0) [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

header1 "DETAILS"
echo "WORKSPACE:     	  ${WORKSPACE}"
echo "PROJECT:            ${PROJECT}"
echo "BASELINE_NAME:      ${BASELINE_NAME}"
echo "BASE_BRANCH:        ${BASE_BRANCH}"
echo "UPRIGHT_BRANCH:     ${UPRIGHT_BRANCH}"

header1 "RUNNING PROMOTE TO STABLE"
header3 "New Repository for ${PROJECT} will be initialized"
git_clone_project "${WORKSPACE}" "${PROJECT}" "${BASE_BRANCH}" true
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && bail "Unable to clone project"

header3 "Checking out ${BASELINE_NAME} from tags"
pushd ${TVIP_DIR} &>/dev/null

# Get commit hash from TAG at top module
commit_hash=$(git rev-list -n 1 tags/$BASELINE_NAME 2>/dev/null)

# Submodules are downstream-related thru a commit hash registered in the
# tag commit info. The following block iterates into all existing
# submodules to perform the non-fast-forward merge.
# WARNING: This assumes same branch names for all submodules.
for MODULE_DIR in "${GIT_MODULES[@]}"; do
    header3 "Merge and push"
    [ -z "${commit_hash}" ] && RET_CODE=1 && bail "Unable to find commit hash '${commit_hash}'"
    pushd ${MODULE_DIR} &>/dev/null
    echo "Module dir: ${MODULE_DIR}"
    remote_upright_branch=$(git ls-remote --heads origin "${UPRIGHT_BRANCH}")

    if [ -n "${remote_upright_branch}" ]; then
        # If stable branch exists, merge into tag-commit using non-fast-forward
        # method to preserve the complete history of the branch
        git checkout origin/$UPRIGHT_BRANCH
        RET_CODE=$((${RET_CODE} + $?))
        [ ${RET_CODE} -ne 0 ] && bail "Unable to checkout ${UPRIGHT_BRANCH}"

        # Use module tag in the commit message
        module_tag=$(git describe --tags --abbrev=0 $commit_hash 2>/dev/null)
        [ -z "${module_tag}" ] && RET_CODE=1 && bail "Unable to find tag associated to '${commit_hash}'"
        commit_msg="Promotion of ${module_tag}"
        echo "git merge --no-ff ${commit_hash} -m \"${commit_msg}\""
        git merge --no-ff $commit_hash -m "${commit_msg}"
        RET_CODE=$((${RET_CODE} + $?))
        [ ${RET_CODE} -ne 0 ] && bail "Unable to merge"
    else
        echo "Upright branch '${UPRIGHT_BRANCH}' don't exists. A new one will be created on remote."
    fi

    echo "git push origin HEAD:refs/heads/${UPRIGHT_BRANCH}"
    git push origin HEAD:refs/heads/$UPRIGHT_BRANCH
    RET_CODE=$((${RET_CODE} + $?))
    [ ${RET_CODE} -ne 0 ] && bail "Unable to push to ${UPRIGHT_BRANCH}"

    # If submodules are available, get the hash and repeat
    git checkout $commit_hash
    commit_hash=$(git show HEAD | grep '+Subproject commit' | cut -d' ' -f3)
    popd
done

popd
