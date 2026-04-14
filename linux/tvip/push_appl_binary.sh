#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: push_appl_binary.sh
# *
# *  Description: Push m4 autosar binary M4TcpGm.bin from sharedrive to Git repo
# *               so it can be fetched by projects at build-time using manifest
# *
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
LOGFILE=$(dirname $0)/"${SCRIPT_NAME%.*}.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: ${SCRIPT_NAME} $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1} #Ex: /u01/app/jenkins/workspace/Telematics/TVIP/TVIP_VUC_RELEASE
export TVIP_SOURCE_DIR=${2} #Pointing to downloaded source code of m4 (e.g. downloaded repo of p1/package/conti/conti-tvip-autosar)
export TVIP_BIN_PROJECT=${3} #To push binary file (e.g. p1/package/nxp/imx-m4-demos)
export BIN_BRANCH=${4} #e.g: master
export PROJECT_BRANCH=${5} #e.g: gmhw, gmhw_xl
export MEMORY_TYPES=${6} # The string (divided by spaces) MUST be quoted, e.g: <not provided> / "default" / "macronix issi" / etc.

# Check handling of empty MEMORY_TYPES parameter
if [[ -z "${MEMORY_TYPES}" ]]; then
    MEMORY_TYPES="default"
fi

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/tvip/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

if [ "$#" -lt 4 ] || [ "$#" -gt 6 ]; then
    bail "Illegal number of parameters: $#"
fi

## SCRIPT VARIABLES
SCRIPT_NAME=$(basename "${0}")
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)
TVIP_BIN_PROJECT_NAME=$(basename "${TVIP_BIN_PROJECT}")
REMOTE=origin

# Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    echo "WORKSPACE=${WORKSPACE}"
    echo "TVIP_SOURCE_DIR=${TVIP_SOURCE_DIR}"
    echo "TVIP_BIN_PROJECT=${TVIP_BIN_PROJECT}"
    echo "BIN_BRANCH=${BIN_BRANCH}"
    echo "PROJECT_BRANCH=${PROJECT_BRANCH}"
    echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

# Overall return status
RET_CODE=0

header1 "Updating M4 images for A35"
if [ "${TVIP_SOURCE_DIR}" == "conti-tvip-tresos" ]; then
    new_tag=$(ls *.7z)
    new_tag=$(basename ${new_tag})
    new_tag=${new_tag%.*}
else
    header3 "Get target TAG from ${TVIP_SOURCE_DIR}"
    [ ! -d "${WORKSPACE}/${TVIP_SOURCE_DIR}" ] && bail "Unable to find ${TVIP_SOURCE_DIR}"
    new_tag="$(git --git-dir=${WORKSPACE}/${TVIP_SOURCE_DIR}/.git describe --abbrev=0 --tags 2>/dev/null)"
    echo "new_tag=${new_tag}"
    [[ -z "${new_tag}" ]] && bail "Unable to find tags for ${TVIP_SOURCE_DIR}"
fi

header2 "Fetching ${TVIP_BIN_PROJECT} package"
git_clone_project "$WORKSPACE" "$TVIP_BIN_PROJECT" "$BIN_BRANCH"
[ $? -ne 0 ] && bail "Unable to clone project ${TVIP_BIN_PROJECT}"
[ ! -d "${TVIP_BIN_PROJECT_NAME}" ] && bail "Unable to find ${TVIP_BIN_PROJECT_NAME}"

echo "download_m4_image ${WORKSPACE} ${new_tag} ${TVIP_BIN_PROJECT_NAME} ${PROJECT_BRANCH} ${TVIP_SOURCE_DIR} \"${MEMORY_TYPES}\""
download_m4_image "${WORKSPACE}" "${new_tag}" "${TVIP_BIN_PROJECT_NAME}" "${PROJECT_BRANCH}" "${TVIP_SOURCE_DIR}" "${MEMORY_TYPES}"
[ $? -ne 0 ] && bail "Unable to download m4 image"

header2 "Commiting changes..."
pushd "${TVIP_BIN_PROJECT_NAME}"
    current_tag="$(git describe --abbrev=0 --tags)"
    echo "current_tag=${current_tag}"
    echo "new_tag=${new_tag}"
    echo "commit_and_push_withtag ${new_tag} ${BIN_BRANCH}"
    commit_and_push_withtag "${new_tag}" "${BIN_BRANCH}"
popd >/dev/null #$TVIP_BIN_PROJECT_NAME

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
