#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017-2018 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: imx_build.sh
# *
# *  Description: Fetch, compile and build an image for an i.MX
#                 board by using a Yocto Project build environment
# *
# *
# *****************************************************************************
LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee ${LOGFILE});

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1}
export PROJECT=${2}
export BRANCH=${3}
export MANIFEST=${4}
export DISTRO=${5}
export MACHINE=${6}
export FETCH_ONLY=${7}
export CLOBBER=${8}
export VERBOSE=${9}

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/qualcomm/poky.lib"

# Overall return status
RET_CODE=0
REMOTE="https://source.codeaurora.org/external/imx/imx-manifest"
[[ "${VERBOSE}" == true ]] && verbose="-v"
#REMOTE="buic-scm:opensource/imx-manifest"
LOCAL_CONF="${WORKSPACE}/build/conf/local.conf"
BBLAYERS_CONF="${WORKSPACE}/build/conf/bblayers.conf"

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "WORKSPACE:            ${WORKSPACE}"
echo "PROJECT:              ${PROJECT}"
echo "BRANCH:               ${BRANCH}"
echo "MANIFEST:             ${MANIFEST}"
echo "DISTRO:               ${DISTRO}"
echo "MACHINE:              ${MACHINE}"
echo "FETCH_ONLY:           ${FETCH_ONLY}"
echo "CLOBBER:              ${CLOBBER}"

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
set -x;
repo init -u "${REMOTE}" -b "${BRANCH}" -m "${MANIFEST}" --no-clone-bundle
repo sync -j4 --quiet
[[ "$?" -ne 0 ]] && bail "Unable to repo sync"

set +x;

if [[ "${CLOBBER}" == "true" ]]; then
    header1 "Cleaning previous compilation"
    rm -rf build/
    mkdir -p build
fi

header1 "Prepare build area"
# Accept End User License Agreement (EULA) automatically
sed -i 's/read REPLY/REPLY=y/' ${WORKSPACE}/setup-environment
sed -i 's/more -d/#more -d/' ${WORKSPACE}/setup-environment

INIT_SCRIPT=$([[ -f "imx-setup-release.sh" ]] && echo "imx-setup-release.sh" || echo "fsl-setup-release.sh")

# Skip demo-experience as mouse connected to the board nor the touch screen are supported
[[ -f "${BBLAYERS_CONF}" ]] && sed -i "/meta-nxp-demo-experience/ d" "${BBLAYERS_CONF}"

set -x;
. ./setup-environment ./build/
pushd ${WORKSPACE}
    source ${INIT_SCRIPT} -b ./build/

    # Enable information gathering using Yocto's buildhistory
    enable_buildhistory "${LOCAL_CONF}"

popd
set +x;

export LC_ALL=en_US.UTF-8
export LANG=en_US.UTF-8
export LANGUAGE=en_US.UTF-8

header1 "Fetching external code"
echo "bitbake ${PROJECT} -c fetch"
bitbake "${PROJECT}" -c fetch
[[ "${FETCH_ONLY}" == "true" ]] && exit ${RET_CODE}

# FIXME: problems with the proxy
fix_gpu_sdk "${WORKSPACE}"

header1 "Compile project"
echo "bitbake ${PROJECT} ${verbose}"
bitbake ${PROJECT} ${verbose}
RET_CODE=$((RET_CODE + $?))

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
exit ${RET_CODE}
