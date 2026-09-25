#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: base_host_build.sh
# *
# *  Description:
# *
# *
# *****************************************************************************
LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee ${LOGFILE})

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1}
export PROJECT=${2}
export BASE_VERSION=${3}
export BASELINE_NAME=${4}
export PREVIOUS_BASELINE=${5}
export CAS_TARGET_HW=${6}
export FLAVOR=${7}
export UPDATE_BANNER=${8}
export BUILD_RPM=${9}
export BUILD_CLOBBER=${10}
export PUSH_RESULTS=${11}
export MODEM_TAG=${12}
export BUILD_NUMBER=${13}
export RELEASE_ID=${14}
export POINT_RELEASE=${15}

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/modem.lib"

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

if [ "$#" -lt 7 ] || [ "$#" -gt 15 ]; then
    bail "Illegal number of parameters: $#"
fi
# SCRIPT VARIABLES
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"
HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
RELEASE_DIR="${WORKSPACE}/release"

# BUILD VARIABLES
export BUILD_INFO="${BASELINE_NAME}"

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "WORKSPACE:            ${WORKSPACE}"
echo "PROJECT:              ${PROJECT}"
echo "BASE_VERSION:         ${BASE_VERSION}"
echo "BASELINE_NAME:        ${BASELINE_NAME}"
echo "PREVIOUS_BASELINE:    ${PREVIOUS_BASELINE}"
echo "CAS_TARGET_HW:        ${CAS_TARGET_HW}"
echo "FLAVOR:               ${FLAVOR}"
echo "UPDATE_BANNER:        ${UPDATE_BANNER}"
echo "BUILD_RPM:            ${BUILD_RPM}"
echo "BUILD_CLOBBER:        ${BUILD_CLOBBER}"
echo "PUSH_RESULTS:         ${PUSH_RESULTS}"
echo "RELEASE_ID:           ${RELEASE_ID}"
echo ""
echo "RELEASE_DIR:          ${RELEASE_DIR}"
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo
echo "bld_version_number=${bld_version_number}"
echo

header1 "BUILD AREA"
echo "Moving to: ${WORKSPACE}"
cd ${WORKSPACE}

MANIFEST_BRANCH=$(get_manifest_branch ${PROJECT} ${BASE_VERSION} ${CAS_TARGET_HW})

if [ ! -z "${WORKSPACE}" ]; then
    # Force bootstrap
    ERASE=('logs' 'sdk' 'UPC' '*.tar.gz' '*.tar' '*.txt' '.build' 'platform-framework' 'platform-hal' '.repo/local_manifests/' 'release-host')
    if [ "${BUILD_CLOBBER}" == "true" ]; then
        ERASE+=('*') # Delete all contents but hidden ones
    fi

    echo "Deleting previous contents"
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf ${WORKSPACE}/${FILE}
    done
fi

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init ${PROJECT} ${MANIFEST_BRANCH}

header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
if [ -z "${PREVIOUS_BASELINE}" ] || [ "${PREVIOUS_BASELINE}" == "-" ]; then
    PREVIOUS_BASELINE=$(get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE})
fi
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
[ "${PREVIOUS_BASELINE}" == "${BASELINE_NAME}" ] && bail "PREVIOUS_BASELINE and BASELINE_NAME are the same"

header2 "REESTABLISH MANIFEST_DIR STATUS"
reestablish_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_BRANCH} ${PREVIOUS_BASELINE}

header2 "REPO SYNC"
echo "> repo_sync hard full"
repo_sync hard full
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "unable to commit results due to sync errors"

header2 "PROMOTE ENV VARIABLES"
echo "Promoting to: ${WORKSPACE}/${JOB_NAME}.properties"
echo "BASELINE_NAME=${BASELINE_NAME}" >${WORKSPACE}/${JOB_NAME}.properties
echo "BUILD_FILES_URL=${WORKSPACE}" >>${WORKSPACE}/${JOB_NAME}.properties
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" >>${WORKSPACE}/${JOB_NAME}.properties
cat "${WORKSPACE}/${JOB_NAME}.properties"

header2 "CLOBBER WORK AREA"
if [ "${BUILD_CLOBBER}" == "false" ]; then
    echo "make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
else
    echo "make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
    RET_CODE=$((${RET_CODE} + $?))
    [ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to make clobber"
fi

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log "${WORKSPACE}" "${PREVIOUS_BASELINE}"

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to get a manifest file"

header2 "MAKE pull and compile latest"
echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
RET_CODE=$((RET_CODE + $?))

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}" | tee -a ${WORKSPACE}/${JOB_NAME}.properties
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make'"

header2 "Check untracked files"
repo_status -j8 repo_audit
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && ( [ -f repo_audit ] && cat repo_audit; bail "untracked files found" )

# Start packaging steps
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make'"

# Now commit the main manifest
# NOTE (1): Builds created from Stable branch doesn't need modifications on the manifest
# NOTE (2): Don't do this for Refactoring executions.
if [[ -z "${IS_RELEASE_CANDIDATE}" ]] && [[ "${POINT_RELEASE}" == "false" ]]; then
    header2 "Committing manifest"
    echo "> commit_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${RELEASE_DIR} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
    commit_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${RELEASE_DIR}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
    RET_CODE=$((RET_CODE + $?))
fi

# I'm not sure if the RET_CODE can be done after the 'Verifying manifest' at this moment.
[ ${RET_CODE} -ne 0 ] && bail "Unable to commit all manifests"

header2 "committing release"
echo "commit_release ${WORKSPACE} ${RELEASE_DIR} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW}"
commit_release "${WORKSPACE}" "${RELEASE_DIR}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${CAS_TARGET_HW}"
RET_CODE=$((RET_CODE+$?))
# END: release manipulation area

if [[ "${POINT_RELEASE}" == "false" ]]; then
    header2 "PUSHING MANIFEST"
    echo "> push_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_REMOTE} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${RELEASE_ID} ${PUSH_RESULTS}"
    push_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${MANIFEST_REMOTE}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${RELEASE_ID}" "${PUSH_RESULTS}"
    RET_CODE=$((RET_CODE+$?))

    if [[ "${PUSH_RESULTS}" == "true" ]]; then
        regexes=(
            "^p1/project"
        )
        header2 "TAG BASELINE"
        for regex in "${regexes[@]}"; do
            echo "tag_baseline ${WORKSPACE} ${BASELINE_NAME} ${regex}"
            tag_baseline "${WORKSPACE}" "${BASELINE_NAME}" "${regex}"
            RET_CODE=$((RET_CODE + $?))
        done

        # Finally tag telematics-cm
        tag_telematics_cm "${WORKSPACE}/.launchers" "${BASELINE_NAME}"

    fi
fi # No pushing manifest changes due refactoring #

if [[ "${PUSH_RESULTS}" == "true" ]] || [[ "${POINT_RELEASE}" == "true" ]]; then
    header2 "PUSHING RELEASE"
    echo "> push_release ${WORKSPACE} ${RELEASE_DIR} ${RELEASE_REMOTE} ${BASELINE_NAME} ${MANIFEST_BRANCH}"
    push_release "${WORKSPACE}" "${RELEASE_DIR}" "${RELEASE_REMOTE}" "${BASELINE_NAME}" "${MANIFEST_BRANCH}"
    RET_CODE=$((RET_CODE+$?))
    [[ ${RET_CODE} -ne 0 ]] && bail "unable to find release reference"
fi
# End packaging steps

header2 "SAVE versions"
OTP_VERSION=$(git --git-dir=${RELEASE_DIR}/.git log | grep -i otp- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1)
LAST_REL_DATE=$(git --git-dir=${MANIFESTS_DIR}/.git log origin/${PREVIOUS_BASELINE} -1 --format=%ad)
echo "OTP_VERSION=${OTP_VERSION}" | tee ${WORKSPACE}/otp_versions.txt
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a ${WORKSPACE}/otp_versions.txt
echo "PREV_REL_DATE=${LAST_REL_DATE}" | tee -a ${WORKSPACE}/otp_versions.txt

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
