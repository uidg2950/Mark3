#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2015-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: base_hal_build.sh
# *
# *  Description:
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
export BUILD_NUMBER=${12}
export RELEASE_ID=${13}

echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/modem.lib

if [ "$#" -lt 7 ] || [ "$#" -gt 13 ]; then
    bail "Illegal number of parameters: $#"
fi

if [ "${BUILD_RPM}" == "false" ] && [ "${PUSH_RESULTS}" == "true" ]; then
    bail "Building RPM is required to PUSH RESULTS"
fi

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

# SCRIPT VARIABLES
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
# MANIFEST SOURCES
# These are the default locations used by the 3.y lines, however previous release lines used a
# different location that can only be checked after the first repo sync is executed for them.
HAL_MANIFEST_DIR="${WORKSPACE}/manifests/platform-hal"
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/manifests/platform-framework"
# Default location for repo tools
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
LINUX_DIR="${WORKSPACE}/package/opensource/linux"
QCOM_BASE_DIR="${WORKSPACE}/package/qualcomm"
QCOM_BOOT_DIR="${QCOM_BASE_DIR}/qcom-boot"
QCOM_BSP_DIR="${QCOM_BASE_DIR}/qcom-bsp"
MODEM_DIR="${QCOM_BASE_DIR}/qcom-modem"
RELEASE_DIR="${WORKSPACE}/release"
RELEASE_HOST_DIR="${WORKSPACE}/release-host"
RELEASE_TOOLCHAIN_FSDIR="${WORKSPACE}/release-toolchain/fs/devel"
# SUB-MANIFESTS
MODULES=('FRAMEWORK' 'HAL')
SDK_DIR="${WORKSPACE}/sdk"
#FIXME
CAS_TARGET_HW_FW="mdm9x28"

# Repo configuration
REPO_BRANCH="stable-conti"
REPO_URL="buic-scm:IIC_SW_Tools/git-repo"

# Overall return status
RET_CODE=0

# Default values
fw_hal_target_hw_pattern=$(get_fw_hal_target_hw_pattern)

# BUILD VARIABLES
if [ "${PUSH_RESULTS}" == "true" ]; then
    export bld_version_number=$(echo ${BASELINE_NAME} | rev | cut -d- -f1 | rev)
fi

export BUILD_INFO=${BASELINE_NAME}

[[ ! "${PROJECT}" =~ otp-toolchain ]] && EFS_SHARED_DRIVE=$(get_efs_shared_drive "${CAS_TARGET_HW}" "${WORKSPACE}")

# Variant changes the behavior on modem and fetch
VARIANT=$(get_variant "${BASE_VERSION}")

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
echo "EFS_SHARED_DRIVE       ${EFS_SHARED_DRIVE}"
echo "RELEASE_DIR:          ${RELEASE_DIR}"
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo "QCOM_BOOT_DIR:        ${QCOM_BOOT_DIR}"
echo "QCOM_BSP_DIR:         ${QCOM_BSP_DIR}"
echo "MODEM_DIR:            ${MODEM_DIR}"
echo
echo "VARIANT:              ${VARIANT}"
echo "bld_version_number=${bld_version_number}"
echo


header1 "BUILD AREA"
pushd ${WORKSPACE} >/dev/null

MANIFEST_BRANCH=$(get_manifest_branch ${PROJECT} ${BASE_VERSION} ${CAS_TARGET_HW})

if [ -n "${WORKSPACE}" ]; then
    # Force bootstrap
    ERASE=('logs' 'sdk' 'UPC' '*.tar.gz' '*.tar' '*.txt' '.build' 'platform-framework' 'platform-hal' '.repo/local_manifests/' 'release-host')
    if [ "${BUILD_CLOBBER}" == "true" ]; then
        ERASE+=('*')    # Delete all contents but hidden ones
    fi

    echo "Deleting previous contents"
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf ${WORKSPACE}/${FILE}
    done
fi

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init "${PROJECT}" "${MANIFEST_BRANCH}" default,hal "${REPO_BRANCH}" "${REPO_URL}"

header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE_FW="${RELEASE_REMOTE}"
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
RELEASE_REMOTE_FW="${RELEASE_REMOTE_FW}-${CAS_TARGET_HW_FW}"

echo "RELEASE_REMOTE_FW=${RELEASE_REMOTE_FW}"

if [ -z "${PREVIOUS_BASELINE}" ] ||  [ "${PREVIOUS_BASELINE}" == "-" ]; then
    # FIXME: BASE_VERSION should come from pipeline
    PREVIOUS_BASELINE=$(get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE})
    PREVIOUS_FRAMEWORK=$(get_latest_remote_baseline ${CAS_TARGET_HW_FW} ${PROJECT} "framework-2.y" ${RELEASE_REMOTE_FW})
fi
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
[ "${PREVIOUS_BASELINE}" == "${BASELINE_NAME}" ] && bail "PREVIOUS_BASELINE and BASELINE_NAME are the same"
echo "PREVIOUS_FRAMEWORK=${PREVIOUS_FRAMEWORK}"

header2 "REESTABLISH MANIFEST_DIR STATUS"
reestablish_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_BRANCH} ${PREVIOUS_BASELINE}

header2 "REPO SYNC"

# Check if sub-manifest references need to be re-calculated
[[ -d "${HAL_MANIFEST_DIR}" ]] || { HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"; LEGACY="x"; }
[[ -d "${FRAMEWORK_MANIFEST_DIR}" ]] || { FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"; LEGACY="x"; }

if [[ "${CAS_TARGET_HW}" =~ ${fw_hal_target_hw_pattern} ]]; then
    # Double sync is only needed the first time
    if [ ! -d "${FRAMEWORK_MANIFEST_DIR}" ] && [ ! -d "${HAL_MANIFEST_DIR}" ]; then
        echo "Incomplete area found, doing first sync"
        echo "repo_sync soft full"
        repo_sync "soft" "full"
        RET_CODE=$((${RET_CODE} + $?))
    fi

    for module in "${MODULES[@]}"; do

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
fi

# Main repo_sync
header2 "Main sync"
echo "repo_sync soft full"
repo_sync soft full
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to sync errors"

# The version file gets calculated once the repo sync is complete
QCOM_VERSION_FILE=$(get_qcom_version_file ${CAS_TARGET_HW} ${MODEM_DIR})
echo "QCOM_VERSION_FILE=${QCOM_VERSION_FILE}"

# FIXME: workarounds
header1 "Prepare SDK"
[ -d "${SDK_DIR}" ] && rm -rf "${SDK_DIR}"
mkdir -p "${SDK_DIR}"
pushd "${SDK_DIR}"

SDK_TARBALLS=(sdk.tar.gz sdk-internal.tar.gz toolchain.tar.gz)
for tarball in "${SDK_TARBALLS[@]}"; do
    wget "http://dpvx024x.auto.contiwan.com/builds/DSU/${JOB_NAME}/sdk/${tarball}"
    if [[ ! ${tarball}  =~ toolchain ]]; then
        tar zxf ${tarball} && rm ${tarball}
        [ -e target-fsdir ] && sh target-fsdir && rm target-fsdir
    fi
done
popd

# FIXME: pointing to sdk folder
echo "PATCH build system"
echo "repo download --cherry-pick p1/project/vivace/build 527834/1"
repo download --cherry-pick p1/project/vivace/build 527834/1

header2 "PROMOTE ENV VARIABLES"
echo "Promoting to: ${WORKSPACE}/${JOB_NAME}.properties"
echo "BASELINE_NAME=${BASELINE_NAME}"         >  ${WORKSPACE}/${JOB_NAME}.properties
echo "BUILD_FILES_URL=${WORKSPACE}"           >> ${WORKSPACE}/${JOB_NAME}.properties
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" >> ${WORKSPACE}/${JOB_NAME}.properties
cat "${WORKSPACE}/${JOB_NAME}.properties"


if [ "${BUILD_RPM}" == "true" ]; then
    header2 "ENABLING RPM"
    enable_rpm ${WORKSPACE}
elif [ "${BUILD_RPM}" == "false" ]; then
    header2 "DISABLING RPM"
    disable_rpm ${WORKSPACE}
else
    echo "Nothing to do with ARM licenses"
fi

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

if [ -d "${LINUX_DIR}" ]; then
    LINUX_VERSION=$(git --git-dir="${LINUX_DIR}/.git" describe --tags --always --dirty 2>/dev/null)
fi

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log ${WORKSPACE} ${PREVIOUS_BASELINE}

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml

# FIXME
echo "make conti-ipc ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make conti-ipc ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make conti-ipc'"
# END conti-ipc

header2 "MAKE pull and compile latest"
echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
RET_CODE=$((${RET_CODE} + $?))

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}" | tee -a ${WORKSPACE}/${JOB_NAME}.properties

# Start packaging steps
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make'"

header2 "Check untracked files"
repo_status -j8 repo_audit
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && ( [ -f repo_audit ] && cat repo_audit; bail "untracked files found" )

# If conti-fs was nos built we won't have the correct timestamp
if [ "${UPDATE_BANNER}" == "true" ]; then
    header2 "Update banner"
    echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}"
    bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}
    RET_CODE=$((${RET_CODE} + $?))
fi

# Installation of the sdk version of release-toolchain
header2 "Unpacking release-toolchain"
pushd "${RELEASE_TOOLCHAIN_FSDIR}"
    # tar into the release-toolchain
    cp "${SDK_DIR}"/toolchain.tar.gz "${RELEASE_TOOLCHAIN_FSDIR}"
    tar vzxf toolchain.tar.gz -C "${RELEASE_TOOLCHAIN_FSDIR}"
    [ -e target-fsdir ] && sh target-fsdir
popd

# Create images
if [[ ! "${PROJECT}" =~ otp-toolchain ]]; then
    header2 "MAKE image"
    echo "make image ${PROD_STR}"
    make image ${PROD_STR}
    RET_CODE=$((${RET_CODE} + $?))
fi

[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make image'"
# In some cases, when changes in the kernel are applied, multiple kernel
# version will be detected and cause warning during compilation and run
# time.
header2 "Check for multiple kernel presence"
check_multiple_kernel ${WORKSPACE} ${CAS_TARGET_HW} ${FLAVOR}
RET_CODE=$((${RET_CODE} + $?))

[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to multiple kernel failure"

# Update the OTP_HOST_VERSION for daily builds
if [[ "${BASELINE_NAME}}" =~ .*JENKINS.*  ]]; then
    if [ -n "${platform_config}" ]; then
        header1 "Update OTP_HOST_VERSION in ${MANIFEST_BRANCH} manifest"
        echo "update_otp_host_version ${WORKSPACE} ${PROJECT} ${MANIFEST_BRANCH} ${platform_config_build}"
        update_otp_host_version ${WORKSPACE} ${PROJECT} ${MANIFEST_BRANCH} ${platform_config_build}
    fi
fi

# NOTE: This section affects the release area contents
header2 "COPYING xQCN FILES TO THE RELEASE AREA"
if [ -d "${EFS_SHARED_DRIVE}" ]; then
    copy_xqcn_files ${RELEASE_DIR} ${EFS_SHARED_DRIVE} ${CAS_TARGET_HW}
else
    echo "No '${EFS_SHARED_DRIVE}' directory is available"
fi
# End packaging steps


header2 "SAVE versions"
OTP_VERSION=$(git --git-dir=${RELEASE_DIR}/.git log | grep -i otp- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1)
LAST_REL_DATE=$(git --git-dir=${MANIFESTS_DIR}/.git log origin/${PREVIOUS_BASELINE} -1 --format=%ad)
[ -n "${OTP_VERSION}" ] && echo "OTP_VERSION=${OTP_VERSION}" | tee ${WORKSPACE}/otp_versions.txt
[ -n "${OTP_HOST_VERSION}" ] && echo "OTP_HOST_VERSION=${OTP_HOST_VERSION}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${LINUX_VERSION}" ] && echo "LINUX_VERSION=${LINUX_VERSION}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${NAD_CAS_MODEM_STRING}" ] && echo "NAD_CAS_MODEM_STRING=${NAD_CAS_MODEM_STRING}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${QCOM_BOOT_VERSION}" ] && echo "QCOM_BOOT_VERSION=${QCOM_BOOT_VERSION}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${PREVIOUS_BASELINE}" ] && echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${PREV_REL_DATE}" ] && echo "PREV_REL_DATE=${LAST_REL_DATE}" | tee -a ${WORKSPACE}/otp_versions.txt

popd >/dev/null
echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
