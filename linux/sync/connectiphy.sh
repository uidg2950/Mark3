#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2020-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:  connectiphy.sh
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
export RELEASE_ID=${2}
export CHIPSET=${3}
export SERVER=${4}
export AUTH=${5}

export http_proxy="http://cntlm:3128"
export https_proxy="https://cntlm:3128"
export GIT_SSL_NO_VERIFY=1

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

EXIT_CODE=0

# Handle exit codes
function on_exit {
    echo "Trapping on exit code: $?"
    echo "ON_EXIT: $(basename $0) [${EXIT_CODE}]: $(date)"
}

trap on_exit EXIT

header1 "BUILD AREA"
pushd "${WORKSPACE}" >/dev/null

header1 "INIT"
repo init -u buic-scm:p1/project/otp/manifest -b "${RELEASE_ID}" -g all --quiet  --repo-branch=stable-conti --repo-url=buic-scm:IIC_SW_Tools/git-repo --no-repo-verify
EXIT_CODE=$((EXIT_CODE + $?))
[[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to initialize project"

header1 "FETCH"
[ ! -d .repo/remote_manifests/ ] && repo sync
repo sync --network-only -j1
EXIT_CODE=$((EXIT_CODE + $?))
[[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to commit results due to sync errors"

header2 "Current revisions"
current_revisions

header1 "PUSH"
pushd .repo/manifests
    git remote update
    EXIT_CODE=$((EXIT_CODE + $?))
    git push --force "https://${AUTH}@${SERVER}/p1/project/otp/manifest.git" refs/remotes/origin/*:refs/heads/*
    EXIT_CODE=$((EXIT_CODE + $?))
    git push --force "https://${AUTH}@${SERVER}/p1/project/otp/manifest.git" refs/tags/*:refs/tags/*
    EXIT_CODE=$((EXIT_CODE + $?))
popd
[[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to push reference"

IFS=$'\n' remote_package=($(repo list))

for line in "${remote_package[@]}"; do
    path=$(echo "${line}" | cut -d: -f1 | tr -d '[:space:]')
    remote=$(echo "${line}" | cut -d: -f2| tr -d '[:space:]')
    pushd ".repo/projects/${path}.git"
        git push --force "https://${AUTH}@${SERVER}/${remote}.git" refs/remotes/origin/*:refs/heads/*
        EXIT_CODE=$((EXIT_CODE + $?))
        git push --force "https://${AUTH}@${SERVER}/${remote}.git" refs/tags/*:refs/tags/*
        EXIT_CODE=$((EXIT_CODE + $?))
        # Tempral change to delete tthe propagated srikanth_inc_tag
        git tag -d srikanth_inc_tag 2>/dev/null || :
        git push --force "https://${AUTH}@${SERVER}/${remote}.git" :refs/tags/srikanth_inc_tag 2>/dev/null
    popd
done
[[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to push reference"

header1 "PUSH TAGS"
for line in "${remote_package[@]}"; do
    path=$(echo "${line}" | cut -d: -f1 | tr -d '[:space:]')
    remote=$(echo "${line}" | cut -d: -f2| tr -d '[:space:]')
    pushd ".repo/projects/${path}.git"
        git fetch --tags "https://${AUTH}@${SERVER}/${remote}.git"
        EXIT_CODE=$((EXIT_CODE + $?))
        git push origin --tags
        EXIT_CODE=$((EXIT_CODE + $?))
    popd
done
[[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to push tags"

header1 "PUSH TOOLCHAIN"
[ -d "release-${CHIPSET}.git" ] || git clone "buic-scm:p1/project/otp-toolchain/release-${CHIPSET}" --bare
pushd "release-${CHIPSET}.git"
    git fetch origin +refs/heads/*:refs/heads/* --prune
    EXIT_CODE=$((EXIT_CODE + $?))
    git push --mirror "https://${AUTH}@${SERVER}/p1/project/otp-toolchain/release-${CHIPSET}.git"
    EXIT_CODE=$((EXIT_CODE + $?))
popd
[[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to push toolchain"

header1 "PUSH HOST"
[ -d release-generic.git ] || git clone "buic-scm:p1/project/otp-host/release-generic" --bare
pushd release-generic.git
    git fetch origin +refs/heads/*:refs/heads/* --prune
    EXIT_CODE=$((EXIT_CODE + $?))
    git push --mirror "https://${AUTH}@${SERVER}/p1/project/otp-host/release-generic.git"
    EXIT_CODE=$((EXIT_CODE + $?))
popd
[[ "${EXIT_CODE}" -ne 0 ]] && bail "unable to push otp-host"

popd >/dev/null
echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
