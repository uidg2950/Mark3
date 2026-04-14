#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:  connectiphy_tvip_microsar.sh
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${BASH_SOURCE[0]}")
LOGFILE=$(dirname "${BASH_SOURCE[0]}")/"${SCRIPT_NAME%.*}.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: ${SCRIPT_NAME} $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1}
export BRANCH=${2}
export SERVER=${3}
export AUTH=${4}

export http_proxy="http://cntlm:3128"
export https_proxy="https://cntlm:3128"
export GIT_SSL_NO_VERIFY=1

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/common.lib"

EXIT_CODE=0
remote="p1/package/conti/conti-tvip-microsar"
local_dir=$(basename "${remote}")

# Handle exit codes
function on_exit {
    echo "Trapping on exit code: $?"
    myself=$(basename "$0")
    echo "ON_EXIT: ${myself} [${EXIT_CODE}]: $(date)"
}

trap on_exit EXIT

header1 "BUILD AREA"
pushd "${WORKSPACE}" >/dev/null

header1 "INIT"
[ -d "${local_dir}" ] || git clone "buic-scm:${remote}"
EXIT_CODE=$((EXIT_CODE + $?))
pushd "${local_dir}"
    EXIT_CODE=$((EXIT_CODE + $?))
    [[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to initialize project"

    header1 "FETCH"
    git fetch --all --prune
    EXIT_CODE=$((EXIT_CODE + $?))
    [[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to fetch from repository"
    current_branch=$(git rev-parse --abbrev-ref HEAD)
    echo "BRANCH=${BRANCH} current_branch=${current_branch}"
    if [[ "${current_branch}" != "${BRANCH}" ]]; then
        echo "git checkout ${BRANCH}"
        git checkout "${BRANCH}"
        EXIT_CODE=$((EXIT_CODE + $?))
    else
        echo "Already in ${BRANCH}"
    fi
    [[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to fetch ${BRANCH}"

    header2 "Current revisions"
    git log -1 --pretty=format:%s

    header1 "PUSH"
    git push --force "https://${AUTH}@${SERVER}/${remote}" refs/heads/"${BRANCH}"
    EXIT_CODE=$((EXIT_CODE + $?))

    [[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to push reference"

    header1 "PUSH TAGS"
    git fetch --tags "https://${AUTH}@${SERVER}/${remote}"
    EXIT_CODE=$((EXIT_CODE + $?))
    git push --force "https://${AUTH}@${SERVER}/${remote}" refs/tags/*:refs/tags/*
    EXIT_CODE=$((EXIT_CODE + $?))
    #git push origin --tags
    #EXIT_CODE=$((EXIT_CODE + $?))
    [[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to push M4 Tags"

popd >/dev/null
echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
