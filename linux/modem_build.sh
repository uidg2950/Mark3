#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: modem_build.sh
# *
# *  Description:
# *
# *
# *****************************************************************************
LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1}
export PROJECT=${2}
export BASE_VERSION=${3}
export PREVIOUS_BASELINE=${4}
export CAS_TARGET_HW=${5}
export FLAVOR=${6}
export UPDATE_BANNER=${7}
export BUILD_RPM=${8}
export BUILD_CLOBBER=${9}
export PUSH_RESULTS=${10}

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/modem.lib"

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

if [ "$#" -lt 6 ] || [ "$#" -gt 10 ]; then
    bail "Illegal number of parameters: $#"
fi

if [ "${BUILD_RPM}" == "false" ] && [ "${PUSH_RESULTS}" == "true" ]; then
    bail "Building RPM is required to PUSH RESULTS"
fi

## SCRIPT VARIABLES
SCRIPT_NAME=$(basename "${0}")
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)
# MANIFEST SOURCES
# These are the default locations used by the 3.y lines, however previous release lines used a
# different location that can only be checked after the first repo sync is executed for them.
HAL_MANIFEST_DIR="${WORKSPACE}/manifests/platform-hal"
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/manifests/platform-framework"
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
# PACKAGE SOURCES
LINUX_DIR="${WORKSPACE}/package/opensource/linux"
QCOM_BASE_DIR="${WORKSPACE}/package/qualcomm"
QCOM_BOOT_DIR="${QCOM_BASE_DIR}/qcom-boot"
QCOM_BSP_DIR="${QCOM_BASE_DIR}/qcom-bsp"
QCOM_EAP_DIR="${QCOM_BASE_DIR}/qcom-eap"
MODEM_DIR="${QCOM_BASE_DIR}/qcom-modem"
# CONFIG AND DROP LOCATIONS
PROJECT_DIR="${WORKSPACE}/project"
RELEASE_DIR="${WORKSPACE}/release"
RELEASE_HOST_DIR="${WORKSPACE}/release-host"
RELEASE_TOOLCHAIN_DIR="${WORKSPACE}/release-toolchain"
# SUB-MANIFESTS
MODULES=('FRAMEWORK' 'HAL')
# FLOW CONTROL
LEGACY=''       # Indicates if it uses the BELL/WATSON structure
FIRST_SYNC=''

# Output consumed by pipelines
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)
TARGET_HW_VARIANTS=()  # Holds all the variants available so they can be consumed by the pipe
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"

# Repo configuration
REPO_BRANCH="stable-conti"
REPO_URL="buic-scm:IIC_SW_Tools/git-repo"

# Default values
fw_hal_target_hw_pattern=$(get_fw_hal_target_hw_pattern)

# Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_NAME=${BASELINE_NAME}"           | tee -a ${PROPERTIES_FILE}
    echo "BUILD_FILES_URL=${WORKSPACE}"             | tee -a ${PROPERTIES_FILE}
    echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"   | tee -a ${PROPERTIES_FILE}
    echo "TARGET_HW_VARIANTS=${TARGET_HW_VARIANTS}" | tee -a ${PROPERTIES_FILE}
    echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
}

trap on_exit EXIT

# Overall return status
RET_CODE=0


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
echo "QCOM_BOOT_DIR:        ${QCOM_BOOT_DIR}"
echo "QCOM_BSP_DIR:         ${QCOM_BSP_DIR}"
echo "MODEM_DIR:            ${MODEM_DIR}"
echo
echo


header1 "BUILD AREA"
pushd "${WORKSPACE}" >/dev/null

MANIFEST_BRANCH=$(get_manifest_branch ${PROJECT} ${BASE_VERSION} ${CAS_TARGET_HW})

if [ -n "${WORKSPACE}" ]; then
    # Force bootstrap
    ERASE=('logs' '*.properties' 'sdk' 'UPC' '*.tar.gz' '*.tar' '*.txt' '.build' 'platform-framework' 'platform-hal' '.repo/local_manifests/' 'release-host')


    if [ "${BUILD_CLOBBER}" == "true" ]; then
        ERASE+=('*')    # Delete all contents but hidden ones
    fi

    echo "Deleting previous contents"
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf ${WORKSPACE}/${FILE}

        #Verify artifacts got removed
        ls ${WORKSPACE}/${FILE} 2>/dev/null
    done
fi

# If .repo is present this is not the first time we initialize the project
[[ -d "${MANIFESTS_DIR}" ]] || FIRST_SYNC="x"

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init "${PROJECT}" "${MANIFEST_BRANCH}" all "${REPO_BRANCH}" "${REPO_URL}"

# otp-oss.* release are tracking a release line based on an otp product which needs to get
# updated for every weekly execution. Since the map is arbitrarly created we need to maintain the
# steps for each otp-oss
if [[ "${MANIFEST_BRANCH}" =~ otp-oss.* ]]; then
    echo "> update_oss_release ${MANIFESTS_DIR} ${MANIFEST_BRANCH}"
    update_oss_release "${MANIFESTS_DIR}" "${MANIFEST_BRANCH}"
    RET_CODE=$((RET_CODE + $?))
fi

header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
if [ -z "${PREVIOUS_BASELINE}" ] ||  [ "${PREVIOUS_BASELINE}" == "-" ]; then
    PREVIOUS_BASELINE=$(get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE})
fi
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
[ "${PREVIOUS_BASELINE}" == "${BASELINE_NAME}" ] && bail "PREVIOUS_BASELINE and BASELINE_NAME are the same"

header2 "REESTABLISH MANIFEST_DIR STATUS"
echo "> reestablish_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_BRANCH} ${PREVIOUS_BASELINE}"
reestablish_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${MANIFEST_BRANCH}" "${PREVIOUS_BASELINE}"

header2 "REPO SYNC"
echo "> repo_sync hard full"
repo_sync hard full
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "unable to commit results due to sync errors"

# Check if sub-manifest references need to be re-calculted
[[ -d "${HAL_MANIFEST_DIR}" ]] || { HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"; LEGACY="x"; }
[[ -d "${FRAMEWORK_MANIFEST_DIR}" ]] || { FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"; LEGACY="x"; }

if [[ "${CAS_TARGET_HW}" =~ ${fw_hal_target_hw_pattern} ]]; then

    # <include-project> does not use relative links
    if [[ -n "${LEGACY}" ]]; then
        header2 "LEGACY mode enabled"

        # For the moment switching between framework and target builds is causing links to be broken
        clean_broken_link "${local_manifests_dir}"

        # CI builds always require a double sync in case a framework build was created and we're
        # re-establishing the areas.
        echo "> repo_sync soft"
        repo_sync "soft"
        RET_CODE=$((RET_CODE + $?))
    fi

    for module in "${MODULES[@]}"; do
        # MODULES=('FRAMEWORK' 'HAL')
        header1 "GET ${module}_PREVIOUS_BASELINE"
        eval MODULE_MANIFEST_DIR="\${${module}_MANIFEST_DIR}"

        if [[ ! -d "${MODULE_MANIFEST_DIR}" ]]; then
            echo "${MODULE_MANIFEST_DIR} not found"
            continue
        fi

        # Complete the history of the manifests
        git_update_remote "${MODULE_MANIFEST_DIR}"

        # Calculate remote repositories
        MODULE_MANIFEST_REMOTE=$(git --git-dir="${MODULE_MANIFEST_DIR}/.git" config --get remote.origin.url)
        RET_CODE=$((RET_CODE + $?))

        # Calculate the branch to push
        target=$([[ ${module} == 'HAL' ]] && echo "${module,,}-${CAS_TARGET_HW}${VARIANT}" || echo "${module,,}${VARIANT}")
        echo "> get_alive_branch ${MODULE_MANIFEST_REMOTE} ${PROJECT} ${target} ${BASE_VERSION}"
        MODULE_FETCH_BRANCH=$(get_alive_branch "${MODULE_MANIFEST_REMOTE}" "${PROJECT}" "${target}" "${BASE_VERSION}")
        RET_CODE=$((RET_CODE + $?))

        echo "> get_hal_fw_previous_baseline ${MODULE_FETCH_BRANCH} ${MODULE_MANIFEST_REMOTE}"
        PREVIOUS_MODULE_BASELINE=$(get_hal_fw_previous_baseline "${MODULE_FETCH_BRANCH}" "${MODULE_MANIFEST_REMOTE}")
        RET_CODE=$((RET_CODE + $?))

        # Summary: We need to export this variables locally so they can be used later by its module
        eval "export ${module}_MANIFEST_REMOTE=${MODULE_MANIFEST_REMOTE}"
        eval "export ${module}_FETCH_BRANCH=${MODULE_FETCH_BRANCH}"
        eval "export PREVIOUS_${module}_BASELINE=${PREVIOUS_MODULE_BASELINE}"
        export | grep "${module}"
    done

    # TODO: Add manifests versioning for PD like projects
    [[ ${RET_CODE} -ne 0 ]] && bail "unable to get include-manifest information"
else
    [[ ! "${BASE_VERSION}" =~ 1.y ]] && echo "${CAS_TARGET_HW} is not a valid CAS_TARGET_HW. Consider to add it to the fw_hal_target_hw_pattern"
fi

if [[ "${BUILD_RPM}" == "true" ]]; then
    header2 "ENABLING RPM"
    enable_rpm ${WORKSPACE}
elif [[ "${BUILD_RPM}" == "false" ]]; then
    header2 "DISABLING RPM"
    disable_rpm ${WORKSPACE}
else
    echo "Nothing to do with ARM licenses"
fi

header2 "CLOBBER WORK AREA"
echo "make qcom-modem-clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make qcom-modem-clobber ${PROD_STR} CAS_TARGET_HW="${CAS_TARGET_HW}"


if [[ -d "${MODEM_DIR}" ]]; then
    # The version file gets calculated once the repo sync is complete
    QCOM_VERSION_FILE=$(get_qcom_version_file ${CAS_TARGET_HW} ${MODEM_DIR})
    echo "QCOM_VERSION_FILE=${QCOM_VERSION_FILE}"
fi

# Depending on the build qcom-boot can exist or not
if [[ ! -d "${QCOM_BOOT_DIR}" ]]; then
    echo "${QCOM_BOOT_DIR} does not exist, using QCOM_BSP_DIR instead"
    QCOM_BOOT_DIR="${QCOM_BSP_DIR}"
fi

#
if [[ -d "${LINUX_DIR}" ]]; then
    header2 "GET LINUX AND KERNEL VERSION"
    pushd ${LINUX_DIR}
        LINUX_VERSION=$(git describe --tags --always --dirty 2>/dev/null)
        echo "LINUX_VERSION=${LINUX_VERSION}"
        LINUX_KERNEL_VERSION=$(make ${PROD_STR} -s kernelversion)
        echo "LINUX_KERNEL_VERSION=${LINUX_KERNEL_VERSION}"
    popd
fi

header2 "GET MODEM VERSION VERSIONS"
NAD_CAS_UPSTREAM=$(git --git-dir="${MODEM_DIR}/.git" name-rev --name-only --refs "*remotes/origin*" HEAD)
NAD_CAS_UPSTREAM="${NAD_CAS_UPSTREAM//remotes\/origin\/}"
NAD_CAS_MODEM_STRING=$(git --git-dir="${MODEM_DIR}/.git" describe)
NAD_CAS_MODEM_REPO=$(git --git-dir="${MODEM_DIR}/.git" config --get remote.origin.url)
NAD_CAS_MODEM_BIN_REPO="${NAD_CAS_MODEM_REPO}-bin"
NAD_CAS_MODEM_EFS_BIN_REPO="${NAD_CAS_MODEM_REPO}-efs-bin"
[ -n "${QCOM_VERSION_FILE}" ] && QCOM_METABUILD_STRING=$(grep -i METABUILD_ID ${QCOM_VERSION_FILE} | cut -d '"' -f2)
QCOM_BOOT_VERSION=$(git --git-dir="${QCOM_BOOT_DIR}/.git" describe)
echo "NAD_CAS_UPSTREAM=${NAD_CAS_UPSTREAM}"
echo "NAD_CAS_MODEM_STRING=${NAD_CAS_MODEM_STRING}"
echo "NAD_CAS_MODEM_BIN_REPO=${NAD_CAS_MODEM_BIN_REPO}"
echo "QCOM_METABUILD_STRING=${QCOM_METABUILD_STRING}"
echo "QCOM_BOOT_VERSION=${QCOM_BOOT_VERSION}"

header2 "PROMOTE ENV VARIABLES"
echo "Promoting to: ${WORKSPACE}/${JOB_NAME}.properties"
echo "BASELINE_NAME=${NAD_CAS_MODEM_STRING}"  >  ${WORKSPACE}/${JOB_NAME}.properties
echo "BUILD_FILES_URL=${WORKSPACE}"           >> ${WORKSPACE}/${JOB_NAME}.properties
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" >> ${WORKSPACE}/${JOB_NAME}.properties
cat "${WORKSPACE}/${JOB_NAME}.properties"

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log "${WORKSPACE}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}"

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to get a manifest file"

header2 "MAKE pull and compile latest"
echo "make qcom-modem ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW} V=1"
make qcom-modem ${PROD_STR} CAS_TARGET_HW="${CAS_TARGET_HW}" V=1
RET_CODE=$((RET_CODE + $?))

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}" | tee -a ${PROPERTIES_FILE}
[ ${RET_CODE} -ne 0 ] && bail "unable to compile"

header2 "Check untracked files"
repo_status -j8 repo_audit
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && ( [ -f repo_audit ] && cat repo_audit; bail "untracked files found" )

header2 "Get release-host version"
if [ -d "${RELEASE_HOST_DIR}" ]; then
    OTP_HOST_VERSION=$(git --git-dir=${RELEASE_HOST_DIR}/.git log -1 --oneline | cut -d " " -f2)
    [ $? -ne 0 ] && bail "while getting OTP_HOST_VERSION"
else
    OTP_HOST_VERSION="unknown"
    bail "release-host cannot be found at ${RELEASE_HOST_DIR}"
fi

# Start packaging steps
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make'"

# If conti-fs was nos built we won't have the correct timestamp
if [ "${UPDATE_BANNER}" == "true" ]; then
    header2 "Update banner"
    BASELINE_NAME="${NAD_CAS_MODEM_STRING}"
    echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}"
    bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}
    RET_CODE=$((RET_CODE + $?))
fi

# Create images
if [[ ! "${PROJECT}" =~ otp-toolchain ]]; then
    header2 "MAKE image${IMG_SZ}"
    echo "make image ${PROD_STR}${IMG_SZ}"
    make "image${IMG_SZ}" ${PROD_STR}
RET_CODE=$((RET_CODE + $?))
fi
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make image'"

# In some cases, when changes in the kernel are applied, multiple kernel
# version will be detected and cause warning during compilation and run
# time.
header2 "Check for multiple kernel presence"
check_multiple_kernel ${WORKSPACE} ${CAS_TARGET_HW} ${FLAVOR}
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to multiple kernel failure"

header2 "COMMITTING RELEASE"
echo "> commit_modem_release ${NAD_CAS_MODEM_BIN_REPO} ${NAD_CAS_UPSTREAM} ${NAD_CAS_MODEM_STRING} ${QCOM_METABUILD_STRING}"
commit_modem_release "${NAD_CAS_MODEM_BIN_REPO}" "${NAD_CAS_UPSTREAM}" "${NAD_CAS_MODEM_STRING}" "${QCOM_METABUILD_STRING}"
header2 "UPDATING/COMMITTING SVN INCREASE"
echo "MANIFEST_BRANCH=${MANIFEST_BRANCH}"
if [[ "${MANIFEST_BRANCH}" == "otp-mdm9x28-2.y" ]]; then
    echo "> Allowed for this repo branch"
    update_svn "${WORKSPACE}"
else
    echo "> Denied for this repo branch"
fi

header2 "SAVE versions"
OTP_VERSION=$(git --git-dir=${RELEASE_DIR}/.git log | grep -i otp- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1)
LAST_REL_DATE=$(git --git-dir=${MANIFESTS_DIR}/.git log origin/${PREVIOUS_BASELINE} -1 --format=%ad)
echo "OTP_VERSION=${OTP_VERSION}" | tee "${WORKSPACE}/otp_versions.txt"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "PREV_REL_DATE=${LAST_REL_DATE}" | tee -a "${WORKSPACE}/otp_versions.txt"

# On the fly arguments
[ -n "${LINUX_KERNEL_VERSION}" ] && echo "LINUX_KERNEL_VERSION=${LINUX_KERNEL_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${LINUX_VERSION}" ] && echo "LINUX_VERSION=${LINUX_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${NAD_CAS_MODEM_STRING}" ] && echo "NAD_CAS_MODEM_STRING=${NAD_CAS_MODEM_STRING}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${OTP_HOST_VERSION}" ] && echo "OTP_HOST_VERSION=${OTP_HOST_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${OTP_TOOLCHAIN_VERSION}" ] && echo "OTP_TOOLCHAIN_VERSION=${OTP_TOOLCHAIN_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${QCOM_BOOT_VERSION}" ] &&echo "QCOM_BOOT_VERSION=${QCOM_BOOT_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${QCOM_METABUILD_STRING}" ] &&  echo "QCOM_METABUILD_STRING=${QCOM_METABUILD_STRING}" | tee -a "${WORKSPACE}/otp_versions.txt"

popd >/dev/null
echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
