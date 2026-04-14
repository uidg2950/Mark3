#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: base_build.sh
# *
# *  Description: The one and only platform build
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
export UPDATE_BANNER=${7}
export BUILD_RPM=${8}
export BUILD_CLOBBER=${9}
export PUSH_RESULTS=${10}
export MODEM_TAG=${11}
export BUILD_NUMBER=${12}
export RELEASE_ID=${13}
export REFACTORING=${14}

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/modem.lib"
source "${WORKSPACE}/.launchers/linux/baselineplan_storage.lib"

if [ "$#" -lt 6 ] || [ "$#" -gt 14 ]; then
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
# This only applies for PD like builds
PLATFORM_MANIFEST_DIR="${WORKSPACE}/manifests/platform"
# Default location for repo tools
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
# PACKAGE SOURCES
LINUX_DIR="${WORKSPACE}/package/opensource/linux"
SCFW_DIR="${WORKSPACE}/package/nxp/imx-scfw-porting-kit"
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
# SHARED VARIABLES
M4_DEMO_IMAGE=''  # to show current m4 version

# Output consumed by pipelines
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)
TARGET_HW_VARIANTS=()  # Holds all the variants available so they can be consumed by the pipe
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"

# Repo configuration
REPO_BRANCH="stable-conti"
REPO_URL="buic-scm:IIC_SW_Tools/git-repo"

# Default values
fw_hal_target_hw_pattern=$(get_fw_hal_target_hw_pattern)

# Calculated values
# Variant changes the behavior on modem and fetch along with FW and HAL
# but at this moment we have two different variant for the FW and HAL
# so we can say that we have FW variant and HAL variant,
# therefore we  need to take the correct variant target to get then
# the correct varint for the APPROVED_MODEM_PUSH function
# for now, it seems that we're validating this function by the HAL variant
# so we will pass the HAL target for its calculation
# otherwise we would need to separate the variants
# respectively for which target it's calculated and evaluate the resulted
# APPROVED_MODEM_PUSH response through logical OR gate, when one is true then output is true,
# like this:
# VARIANT=$(get_variant "${BASE_VERSION}" "${CAS_TARGET_HW}" "HAL")
# APPROVED_MODEM_PUSH_LARG="$(approved_modem_push "${VARIANT}")"
# VARIANT=$(get_variant "${BASE_VERSION}" "${CAS_TARGET_HW}" "FRAMEWORK")
# APPROVED_MODEM_PUSH_RARG="$(approved_modem_push "${VARIANT}")"
# if [ "${APPROVED_MODEM_PUSH_LARG}" == "yes" ] || [ "${APPROVED_MODEM_PUSH_RARG}" == "yes" ]; then
#     APPROVED_MODEM_PUSH = "yes"
# else
#    APPROVED_MODEM_PUSH = ""
# fi
# where the APPROVED_MODEM_PUSH_LARG branch is to evaluete the response from the HAL variant
# and the APPROVED_MODEM_PUSH_RARG branch is to evaluete the response from the FW variant
VARIANT=$(get_variant "${BASE_VERSION}" "${CAS_TARGET_HW}" "HAL")
APPROVED_MODEM_PUSH="$(approved_modem_push "${VARIANT}")"                           # Only approved variants are allowed to save modem images
IS_RELEASE_CANDIDATE=$([[ "${BASE_VERSION}" =~ ^rc-.*$ ]] && echo "yes")            # release candidates do not re-generate values.
IS_TOOLCHAIN_PROJECT=$([[ "${PROJECT}" =~ ^otp-toolchain ]] && echo "true")  # Conditional to skip full build features
IMG_SZ=$(get_image_size "${RELEASE_ID}")                                            # make "image" creates only 2K images by default

# Handle exit codes to always promote variables
function on_exit {
    local BUILD_EXIT_CODE=$?
    echo "Trapping on exit code: ${BUILD_EXIT_CODE}"

    # Convert arrays to str
    TARGET_HW_VARIANTS=${TARGET_HW_VARIANTS[@]//${CAS_TARGET_HW}}

    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_NAME=${BASELINE_NAME}"                 | tee -a "${PROPERTIES_FILE}"
    echo "BUILD_FILES_URL=${WORKSPACE}"                   | tee -a "${PROPERTIES_FILE}"
    echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"         | tee -a "${PROPERTIES_FILE}"
    echo "TARGET_HW_VARIANTS=${TARGET_HW_VARIANTS}"       | tee -a "${PROPERTIES_FILE}"
    echo "BUILD_EXIT_CODE=${BUILD_EXIT_CODE}"             | tee -a "${PROPERTIES_FILE}"
    echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
}

trap on_exit EXIT

# Overall return status
RET_CODE=0

# BUILD VARIABLES
if [ "${PUSH_RESULTS}" == "true" ]; then
    if [[ -z "${IS_TOOLCHAIN_PROJECT}" ]]; then
        export bld_version_number=$(echo "${BASELINE_NAME}" | rev | cut -d- -f1 | rev)
    fi
fi

export BUILD_INFO="${BASELINE_NAME}"  # Required for persistence verification

if [[ -z "${IS_TOOLCHAIN_PROJECT}" ]]; then
    EFS_SHARED_DRIVE=$(get_efs_shared_drive "${CAS_TARGET_HW}" "${WORKSPACE}")
fi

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
echo "UPDATE_BANNER:        ${UPDATE_BANNER}"
echo "BUILD_RPM:            ${BUILD_RPM}"
echo "BUILD_CLOBBER:        ${BUILD_CLOBBER}"
echo "PUSH_RESULTS:         ${PUSH_RESULTS}"
echo "MODEM_TAG:            ${MODEM_TAG}"
echo "RELEASE_ID:           ${RELEASE_ID}"
echo "REFACTORING:          ${REFACTORING}"
echo ""
echo "EFS_SHARED_DRIVE       ${EFS_SHARED_DRIVE}"
echo "RELEASE_DIR:          ${RELEASE_DIR}"
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo "QCOM_BOOT_DIR:        ${QCOM_BOOT_DIR}"
echo "QCOM_BSP_DIR:         ${QCOM_BSP_DIR}"
echo "QCOM_EAP_DIR:         ${QCOM_EAP_DIR}"
echo "MODEM_DIR:            ${MODEM_DIR}"
echo
echo "VARIANT:              ${VARIANT}"
echo "APPROVED_MODEM_PUSH:  ${APPROVED_MODEM_PUSH}"
echo "bld_version_number=${bld_version_number}"
echo


header1 "BUILD AREA"
pushd "${WORKSPACE}" >/dev/null

# Base Dev Branch or Refactoring Branch
MANIFEST_BRANCH=$(get_manifest_branch "${PROJECT}" "${BASE_VERSION}" "${CAS_TARGET_HW}" "${REFACTORING}")

if [ -n "${WORKSPACE}" ]; then
    # Force bootstrap
    ERASE=('logs' '*.properties' 'sdk' 'UPC' '*.tar.gz' '*.tar' '*.txt' '.build' 'platform-framework' 'platform-hal' '.repo/local_manifests/' 'release-host')


    if [ "${BUILD_CLOBBER}" == "true" ]; then
        ERASE+=('*')    # Delete all contents but hidden ones
    fi

    echo "Deleting previous contents"
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf "${WORKSPACE:?}/${FILE:?}"

        #Verify artifacts got removed
        ls "${WORKSPACE}/${FILE}" 2>/dev/null
    done
fi

# If .repo is present this is not the first time we initialize the project
[[ -d "${MANIFESTS_DIR}" ]] || FIRST_SYNC="x"

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init "${PROJECT}" "${MANIFEST_BRANCH}" all "${REPO_BRANCH}" "${REPO_URL}"

# otp-oss.* release are tracking a release line based on an otp product which needs to get
# updated for every weekly execution. Since the map is arbitrarily created we need to maintain the
# steps for each otp-oss
if [[ "${MANIFEST_BRANCH}" =~ ${PROJECT}-oss.* ]]; then
    echo "> update_oss_release ${MANIFESTS_DIR} ${MANIFEST_BRANCH}"
    update_oss_release "${MANIFESTS_DIR}" "${MANIFEST_BRANCH}"
    RET_CODE=$((RET_CODE + $?))


    echo "> Generating empty area for release"
    PUSH_RESULTS=""
    [[ -d "${RELEASE_DIR}" ]] && rm -rf "${RELEASE_DIR}"
    mkdir -pv "${RELEASE_DIR}"
    pushd "${RELEASE_DIR}" || bail "${RELEASE_DIR} not present"
        git init
    popd
fi

header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
case "${CAS_TARGET_HW}" in
    "sa415m"|"sa515m"|"imx8-xl-gm"|"imx8")    RELEASE_REMOTE="${RELEASE_REMOTE}-lfs"    ;;
esac

if [ -z "${PREVIOUS_BASELINE}" ] ||  [ "${PREVIOUS_BASELINE}" == "-" ]; then
    echo "get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE}"
    PREVIOUS_BASELINE=$(get_latest_remote_baseline "${CAS_TARGET_HW}" "${PROJECT}" "${BASE_VERSION}" "${RELEASE_REMOTE}")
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

# Check if sub-manifest references need to be re-calculated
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

        header1 "GET ${module}_PREVIOUS_BASELINE"
        eval MODULE_MANIFEST_DIR="\${${module}_MANIFEST_DIR}"

        if [[ ! -d "${MODULE_MANIFEST_DIR}" ]]; then
            echo "${MODULE_MANIFEST_DIR} not found"
            continue
        fi

        # Complete the history of the manifests
        git_update_remote "${MODULE_MANIFEST_DIR}"

        # we need to re-calculate VARIANT each time when we changing the module value
        # for framework and for hal we have different predefined output values
        VARIANT=$(get_variant "${BASE_VERSION}" "${CAS_TARGET_HW}" "${module}")

        # Calculate remote repositories
        MODULE_MANIFEST_REMOTE=$(git --git-dir="${MODULE_MANIFEST_DIR}/.git" config --get remote.origin.url)
        RET_CODE=$((RET_CODE + $?))

        # Calculate the branch to push
        # Original conception assumed the CAS_TARGET_HW not listed in the framework branch name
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

# Disable the SUB-MODULE processes in case of a Product Build (PD like)
# In the future we might need to enable it so we can track the Functional Center addition
[[ -d "${PLATFORM_MANIFEST_DIR}" ]] && MODULES=()

if [[ "${BUILD_RPM}" == "true" ]]; then
    header2 "ENABLING RPM"
    enable_rpm "${WORKSPACE}"
elif [[ "${BUILD_RPM}" == "false" ]]; then
    header2 "DISABLING RPM"
    disable_rpm "${WORKSPACE}"
else
    echo "Nothing to do with ARM licenses"
fi

header2 "CLOBBER WORK AREA"
if [[ "${BUILD_CLOBBER}" == "false" ]]; then
    echo "make clean CAS_TARGET_HW=${CAS_TARGET_HW}"
    make clean CAS_TARGET_HW="${CAS_TARGET_HW}"
else
    echo "make M=1 clobber CAS_TARGET_HW=${CAS_TARGET_HW}"
    make M=1 clobber CAS_TARGET_HW="${CAS_TARGET_HW}"
    RET_CODE=$((RET_CODE + $?))
    [[ ${RET_CODE} -ne 0 ]] && bail "unable to commit results due to make clobber"
fi

if [[ -d "${PROJECT_DIR}" ]]; then
    header2 "GET TARGET_HW_VARIANTS"
    pushd "${PROJECT_DIR}"
        TARGET_HW_VARIANTS=($(ls -l | grep ^d | awk '{ print $9 }'))
    popd

    # Remove the current CAS_TARGET_HW being built
    echo "TARGET_HW_VARIANTS=${TARGET_HW_VARIANTS[*]//${CAS_TARGET_HW}}"

    # Get SVN version
    qcom_modem_config=($(find "${PROJECT_DIR}/" -name qcom-modem.config))
    [[ -n "${qcom_modem_config[*]}" ]] && qcom_modem_config=${qcom_modem_config[-1]}
    [[ -f "${qcom_modem_config}" ]] && NAD_SVN_VERSION=$(grep SVN "${qcom_modem_config}" | sed 's@.*=@@g')
    #NAD_SVN_VERSION=$((8#$NAD_SVN_VERSION))

fi

if [[ -d "${LINUX_DIR}" ]]; then
    header2 "GET LINUX AND KERNEL VERSION"
    pushd "${LINUX_DIR}"
        LINUX_VERSION=$(git describe --tags --always --dirty 2>/dev/null)
        echo "LINUX_VERSION=${LINUX_VERSION}"
        LINUX_KERNEL_VERSION=$(make -s kernelversion)
        echo "LINUX_KERNEL_VERSION=${LINUX_KERNEL_VERSION}"
    popd
fi

header2 "GET NXP VERSIONS"
for token in "SCFW" "SECO"; do
    token_dir=${token}_DIR && token_dir="${!token_dir}" #Expand path with variable indirection
    if [[ -d "${token_dir}" ]]; then
        token_ver=$(git --git-dir="${token_dir}/.git" describe --tags --always 2>/dev/null)
        echo "${token}_VERSION=${token_ver}"
        declare "${token}_VERSION"="${token_ver}"
    fi
done

if [[ -d "${MODEM_DIR}" ]]; then
    header2 "GET MODEM VERSION VERSIONS"
    # The version file gets calculated once the repo sync is complete
    QCOM_VERSION_FILE=$(get_qcom_version_file "${CAS_TARGET_HW}" "${MODEM_DIR}")
    echo "QCOM_VERSION_FILE=${QCOM_VERSION_FILE}"

    if [[ "${PUSH_RESULTS}" == "true" ]] && [[ ! "${BUILD_CLOBBER}" == "false" ]]; then
        echo "check_modem_tag ${MODEM_DIR} ${MODEM_TAG} ${APPROVED_MODEM_PUSH}"
        check_modem_tag ${MODEM_DIR} ${MODEM_TAG} "${APPROVED_MODEM_PUSH}"
        RET_CODE=$((RET_CODE + $?))
    fi

    # Depending on the build qcom-boot can exist or not
    if [[ ! -d "${QCOM_BOOT_DIR}" ]]; then
        echo "${QCOM_BOOT_DIR} does not exist, using QCOM_BSP_DIR instead"
        QCOM_BOOT_DIR="${QCOM_BSP_DIR}"
    fi

    NAD_CAS_UPSTREAM=$(git --git-dir="${MODEM_DIR}/.git" name-rev --name-only --refs "*remotes/origin*" HEAD)
    NAD_CAS_UPSTREAM="${NAD_CAS_UPSTREAM//remotes\/origin\/}"
    echo "NAD_CAS_UPSTREAM=${NAD_CAS_UPSTREAM}"
    NAD_CAS_MODEM_STRING=$(git --git-dir="${MODEM_DIR}/.git" describe 2>/dev/null)
    echo "NAD_CAS_MODEM_STRING=${NAD_CAS_MODEM_STRING}"
    NAD_CAS_MODEM_REPO=$(git --git-dir="${MODEM_DIR}/.git" config --get remote.origin.url)
    echo "NAD_CAS_MODEM_REPO=${NAD_CAS_MODEM_REPO}"
    NAD_CAS_MODEM_BIN_REPO="${NAD_CAS_MODEM_REPO}-bin"
    echo "NAD_CAS_MODEM_BIN_REPO=${NAD_CAS_MODEM_BIN_REPO}"
    QCOM_BOOT_VERSION=$(git --git-dir="${QCOM_BOOT_DIR}/.git" describe 2>/dev/null)
    echo "QCOM_BOOT_VERSION=${QCOM_BOOT_VERSION}"

    [[ -z "${QCOM_VERSION_FILE}" ]] && bail "No QCOM_VERSION_FILE is defined"

    QCOM_METABUILD_STRING="$(grep -i METABUILD_ID ${QCOM_VERSION_FILE} | cut -d '"' -f2)"
    echo "QCOM_METABUILD_STRING=${QCOM_METABUILD_STRING}"

    # Lets compare that metabuild matches
    echo "> get_qcom_metabuild_id ${MODEM_DIR}"
    METABUILD_ID=$(get_qcom_metabuild_id "${MODEM_DIR}")
    if [[ "${QCOM_METABUILD_STRING}" != "${METABUILD_ID}" ]]; then
        bail "${METABUILD_ID} DOES NOT MATCH WITH ${QCOM_METABUILD_STRING}"
    fi

    TELUX_VERSION=$(get_telux_version "${QCOM_BSP_DIR}")

elif [[ -d "${QCOM_EAP_DIR}" ]]; then
    # In case this is an IMX build we can calculate the values from the about file
    QCOM_METABUILD_STRING=$(get_qcom_metabuild_id "${QCOM_EAP_DIR}")
    QCOM_EAP_VERSION=$(get_qcom_metabuild_id "${QCOM_EAP_DIR}" "eap")

    TELUX_VERSION=$(get_telux_version "${QCOM_EAP_DIR}")
else
    echo "No MODEM_DIR|QCOM_EAP_DIR available for NAD versions"
fi

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log "${WORKSPACE}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}"

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to get a manifest file"

header2 "MAKE pull and compile latest"
echo "make CAS_TARGET_HW=${CAS_TARGET_HW}"
make CAS_TARGET_HW=${CAS_TARGET_HW}
RET_CODE=$((RET_CODE + $?))

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}" | tee -a "${PROPERTIES_FILE}"
[ ${RET_CODE} -ne 0 ] && bail "unable to compile"

header2 "Check untracked files"
repo_status -j8 repo_audit
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && ( [ -f repo_audit ] && cat repo_audit; bail "untracked files found" )

# Calculate the current release-host version and release-toolchain version used
# and update the env-platform-config to be promoted

if [ -d "${RELEASE_HOST_DIR}" ] || [ -d "${RELEASE_TOOLCHAIN_DIR}" ]; then
    header2 "Updating release-host/toolchain versions"
    # Directory does not contain any local branch reference besides *.y
    # TODO: check if rev-parse contains a remote branch

    if [ -d "${RELEASE_TOOLCHAIN_DIR}" ]; then
        echo "Get/Update release-toolchain"
        OTP_TOOLCHAIN_VERSION=$(git --git-dir="${RELEASE_TOOLCHAIN_DIR}"/.git log -1 --oneline | cut -d " " -f2)
        [ $? -ne 0 ] && bail "while getting OTP_TOOLCHAIN_VERSION"
    fi

    if [ -d "${RELEASE_HOST_DIR}" ]; then
        echo "Get/Update release-host"
        # FIXME: this method became un-reliable, we could switch to
        # FIXME: git branch -r --contains HEAD
        # FIXME: filter and use the latest
        OTP_HOST_VERSION=$(git --git-dir=${RELEASE_HOST_DIR}/.git log -1 --oneline | cut -d " " -f2)
        [ $? -ne 0 ] && bail "while getting OTP_HOST_VERSION"
    fi

    if [ -f "${WORKSPACE}/tools/build/scripts/misc/bootstrap" ]; then
        export bld_script_dir=${WORKSPACE}/tools/build/scripts
        source ${WORKSPACE}/tools/build/scripts/misc/bootstrap
        # 3rd parameter 'force' let us pick from env-plf-config instead of env-target
        platform_config=$(get_platform_configuration_file ${WORKSPACE} ${CAS_TARGET_HW} force)
    else
        # Using default location for platform
        platform_config="${MANIFESTS_DIR}/env-plf-config"
    fi

    echo "Trying with platform_config=${platform_config}"
    if [ -f "${platform_config}" ]; then
        otp_host_version=$(get_otp_host_version ${platform_config})
        otp_toolchain_version=$(get_otp_toolchain_version ${platform_config})
        platform_config_build="${WORKSPACE}/.build/$(basename ${platform_config})"


        if [[ -z "${IS_RELEASE_CANDIDATE}" ]]; then
            # compare the current value against the new one to see if an update is required
            if [ "${OTP_HOST_VERSION}" != "${otp_host_version}" ]; then
                echo "${PROJECT}-host needs to be updated [${OTP_HOST_VERSION} != ${otp_host_version}]"
                # Copy original file to .build
                cp -v ${platform_config} ${platform_config_build}

                # Update the value of toolchain and show result
                echo "sed -i 's/${otp_host_version}/${OTP_HOST_VERSION}/g' ${platform_config_build}"
                sed -i "s/${otp_host_version}/${OTP_HOST_VERSION}/g" ${platform_config_build}
                grep 'OTP_HOST_VERSION' ${platform_config_build}
            else
                echo "NOTE: no changes on ${PROJECT}-host found"
            fi

            if [ "${OTP_TOOLCHAIN_VERSION}" != "${otp_toolchain_version}" ]; then
                echo "${PROJECT}-toolchain needs to be updated [${OTP_TOOLCHAIN_VERSION} != ${otp_toolchain_version}]"

                # Copy original file to .build
                cp -v ${platform_config} ${platform_config_build}

                # Update the value of toolchain and show result
                echo "sed -i 's/${otp_toolchain_version}/${OTP_TOOLCHAIN_VERSION}/g' ${platform_config_build}"
                sed -i "s/${otp_toolchain_version}/${OTP_TOOLCHAIN_VERSION}/g" "${platform_config_build}"
                grep 'OTP_TOOLCHAIN_VERSION' ${platform_config_build}
            else
                echo "NOTE: no changes on ${PROJECT}-toolchain found"
            fi
        else
            echo "NOTE: release candidates do not update versions"
        fi
    else
        echo "NOTE: no platform_config found under ${platform_config}"
        unset platform_config
    fi
else
    OTP_HOST_VERSION="unknown"
    bail "release-host cannot be found at ${RELEASE_HOST_DIR}"
fi
# END Get/Update release-host release-toolchain version

# Start packaging steps
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make'"

# If conti-fs was nos built we won't have the correct timestamp
if [ "${UPDATE_BANNER}" == "true" ]; then
    header2 "Update banner"
    echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false"
    bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false
    RET_CODE=$((RET_CODE + $?))
fi

# Modem triggers
if [ "${PUSH_RESULTS}" == "true" ] && [ ! "${BUILD_CLOBBER}" == "false" ] && [ -n "${NAD_CAS_MODEM_STRING}" ]; then
    header2 "COMMITTING MODEM RELEASE"
    TRIGGER_MODEM_PIPELINE=false
    echo "> git ls-remote --tags --exit-code ${NAD_CAS_MODEM_BIN_REPO} refs/tags/${NAD_CAS_MODEM_STRING}"
    git ls-remote --tags --exit-code ${NAD_CAS_MODEM_BIN_REPO} "refs/tags/${NAD_CAS_MODEM_STRING}"
    if [ $? -eq 2 ]; then
        # For now variants do not trigger modem pipelines for KW
        [ -z "${VARIANT}" ] && TRIGGER_MODEM_PIPELINE=true

        echo "commit_modem_release ${NAD_CAS_MODEM_BIN_REPO} ${NAD_CAS_UPSTREAM} ${NAD_CAS_MODEM_STRING} ${QCOM_METABUILD_STRING}"
        commit_modem_release "${NAD_CAS_MODEM_BIN_REPO}" "${NAD_CAS_UPSTREAM}" "${NAD_CAS_MODEM_STRING}" "${QCOM_METABUILD_STRING}"
        RET_CODE=$((RET_CODE + $?))

        header2 "PUSHING MODEM RELEASE"
        if [ -n "${APPROVED_MODEM_PUSH}" ]; then
            echo "push_modem_release ${NAD_CAS_MODEM_BIN_REPO} ${NAD_CAS_UPSTREAM} ${NAD_CAS_MODEM_STRING} ${QCOM_METABUILD_STRING}"
            push_modem_release "${NAD_CAS_MODEM_BIN_REPO}" "${NAD_CAS_UPSTREAM}" "${NAD_CAS_MODEM_STRING}" "${QCOM_METABUILD_STRING}"
        else
            echo "This variant '${VARIANT}' is not approved to push modem images"
        fi
    elif [ $? -eq 128 ]; then
        bail "Project not found: ${NAD_CAS_MODEM_BIN_REPO}"
    else
        echo "Tag ${NAD_CAS_MODEM_STRING} already exists on ${NAD_CAS_MODEM_BIN_REPO}"
    fi

    header1 "FETCH MODEM IMAGES"
    if [ -n "${APPROVED_MODEM_PUSH}" ]; then
        echo "fetch_modem_images ${WORKSPACE} ${NAD_CAS_MODEM_BIN_REPO} ${NAD_CAS_MODEM_STRING} ${MODEM_DIR} ${RELEASE_DIR} ${CAS_TARGET_HW}"
        fetch_modem_images "${WORKSPACE}" "${NAD_CAS_MODEM_BIN_REPO}" "${NAD_CAS_MODEM_STRING}" "${MODEM_DIR}" "${RELEASE_DIR}" "${CAS_TARGET_HW}"
        RET_CODE=$((RET_CODE + $?))
    else
        echo "This variant '${VARIANT}' is not approved to fetch modem images, otherwise the modem images could lead to unpredicted results"
    fi
    echo "TRIGGER_MODEM_PIPELINE=${TRIGGER_MODEM_PIPELINE}" >> "${PROPERTIES_FILE}"
else
    echo "Using local images for ${NAD_CAS_MODEM_STRING}"
fi
[ ${RET_CODE} -ne 0 ] && bail "unable to process modem images"

# Prepare image delivery
if [[ -z "${IS_TOOLCHAIN_PROJECT}" ]]; then

    # Update M4_DEMO_IMAGE so version can be tracked
    if [[ "${CAS_TARGET_HW}" =~ imx8 ]]; then
        header1 "Retrieve M4-version"
        M4_DEMO_IMAGE=$(get_current_m4_version "${WORKSPACE}")
        echo "M4_DEMO_IMAGE=${M4_DEMO_IMAGE}"
        if [[ -z "${M4_DEMO_IMAGE}" ]]; then
            bail "Unable to retrieve M4 version"
        else
            # Compare the M4 version with the version in the Release Plan
            header1 "Compare M4-version"
            M4_COMPARISON_RESULT=$(get_m4_comparison_result "${M4_DEMO_IMAGE}" "${BASELINEPLAN_URL}" "${BASELINEPLAN_TIMEOUT}" "${BASELINEPLAN_MAX_RETRIES}" "${BASELINE_NAME}")
            M4_COMPARISON_RESULT_CODE=$(echo "${M4_COMPARISON_RESULT}" | cut -d "*" -f1)
            M4_COMPARISON_RESULT_VALUE=$(echo "${M4_COMPARISON_RESULT}" | cut -d "*" -f2)
            M4_COMPARISON_RESULT_MESSAGE=$(echo "${M4_COMPARISON_RESULT}" | cut -d "*" -f3)

            echo "${M4_COMPARISON_RESULT_MESSAGE}"
            echo "${M4_COMPARISON_RESULT_VALUE}"

            case ${M4_COMPARISON_RESULT_CODE} in
                "-1")
                    bail "There is no response from the Release Plan database!"
                    ;;
                "-2")
                    bail "M4 version in binary and in the Release Plan does not match!"
                    ;;
            esac
        fi
    fi

    header2 "MAKE image${IMG_SZ}"
    echo "make image${IMG_SZ}"
    make "image${IMG_SZ}"
    RET_CODE=$((RET_CODE + $?))
    [ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make image'"
fi

# In some cases, when changes in the kernel are applied, multiple kernel
# version will be detected and cause warning during compilation and run
# time.
header2 "Check for multiple kernel presence"
check_multiple_kernel "${WORKSPACE}" "${CAS_TARGET_HW}"
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to multiple kernel failure"

# Update the OTP_HOST_VERSION for daily builds (not for refactoring mode)
if [[ $RELEASE_ID != *"sa515m-le-2-1"* ]]; then
    if [[ "${BASELINE_NAME}}" =~ .*JENKINS.*  ]] && [[ "${REFACTORING}" == "-" ]]; then
        if [ -n "${platform_config}" ]; then
            header1 "Update OTP_HOST_VERSION in ${MANIFEST_BRANCH} manifest"
            echo "update_otp_versions ${WORKSPACE} ${PROJECT} ${MANIFEST_BRANCH} ${platform_config_build}"
            update_otp_versions "${WORKSPACE}" "${PROJECT}" "${MANIFEST_BRANCH}" "${platform_config_build}"
        fi
    fi
fi

if [[ "${REFACTORING}" == "-" ]]; then
    # NOTE: This area affects the manifest contents
    # For rc-2.y version, there is already a manifest.
    if [[ "${CAS_TARGET_HW}" =~ ${fw_hal_target_hw_pattern} ]] && [[ -z "${IS_RELEASE_CANDIDATE}" ]]; then
        # We need to commit and push manifests for sub-components fw and hal
        if [[ -d "${FRAMEWORK_MANIFEST_DIR}" ]] || [[ -d "${HAL_MANIFEST_DIR}" ]]; then

            # This section generates: manifest-hal.xml manifest-framework.xml manifest-main.xml
            header2 "Creating HAL and FW manifests"
            create_hal_fw_manifest=$(find "${WORKSPACE}/tools" -name 'create-hal-fw-manifest*' | tail -1)
            if [[ -f "${create_hal_fw_manifest}" ]]; then
                echo "> bash ${create_hal_fw_manifest}"
                bash "${create_hal_fw_manifest}"
            else
                echo "${create_hal_fw_manifest} is not available"
            fi
            RET_CODE=$((RET_CODE + $?))
        fi
        [[ ${RET_CODE} -ne 0 ]] && bail "Unable to generate HAL and FW manifests"

        for module in "${MODULES[@]}"; do
            header2 "Committing ${module} manifest"
            eval MODULE_FETCH_BRANCH="\${${module}_FETCH_BRANCH}"
            eval MODULE_MANIFEST_DIR="\${${module}_MANIFEST_DIR}"
            eval MODULE_MANIFEST_REMOTE="\${${module}_MANIFEST_REMOTE}"
            eval PREVIOUS_MODULE_BASELINE="\${PREVIOUS_${module}_BASELINE}"

            if [[ -d "${MODULE_MANIFEST_DIR}" ]]; then
                echo "> commit_hal_fw_manifest '${WORKSPACE}' '${PROJECT}' '${MODULE_MANIFEST_DIR}' '${MODULE_MANIFEST_REMOTE}' '${PREVIOUS_MODULE_BASELINE}' '${MODULE_FETCH_BRANCH}' '${PUSH_RESULTS}' '${BUILD_NUMBER}' '${BASELINE_NAME}' '${VARIANT}'"
                commit_hal_fw_manifest "${WORKSPACE}" "${PROJECT}" "${MODULE_MANIFEST_DIR}" "${MODULE_MANIFEST_REMOTE}" "${PREVIOUS_MODULE_BASELINE}" "${MODULE_FETCH_BRANCH}" "${PUSH_RESULTS}" "${BUILD_NUMBER} ${BASELINE_NAME}" "${VARIANT}"
                RET_CODE=$((RET_CODE + $?))
            fi
        done
    fi
fi # No committing manifest changes due refactoring #

# Now commit the main manifest
# NOTE (1): Builds created from Stable branch doesn't need modifications on the manifest
# NOTE (2): Don't do this for Refactoring executions.
if [[ -z "${IS_RELEASE_CANDIDATE}" ]] && [[ "${REFACTORING}" == "-" ]] ; then
    header2 "Committing manifest"
    echo "> commit_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${RELEASE_DIR} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
    commit_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${RELEASE_DIR}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
    RET_CODE=$((RET_CODE + $?))
fi

# I'm not sure if the RET_CODE can be done after the 'Verifying manifest' at this moment.
[ ${RET_CODE} -ne 0 ] && bail "Unable to commit all manifests"

# Skip this verification for rc-2.y builds.
# NOTE: Don't do this for Refactoring executions.
if [[ -z "${IS_RELEASE_CANDIDATE}" ]] && [[ "${REFACTORING}"  == "-" ]] ; then
    header2 "Verifying manifest"
    echo "> verify_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${PREVIOUS_BASELINE} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
    verify_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
fi
# END: manifest manipulation area

# NOTE: This section affects the release area contents
header2 "COPYING xQCN FILES TO THE RELEASE AREA"
if [ -d "${EFS_SHARED_DRIVE}" ]; then
    echo "copy_xqcn_files ${RELEASE_DIR} ${EFS_SHARED_DRIVE} ${CAS_TARGET_HW}"
    copy_xqcn_files "${RELEASE_DIR}" "${EFS_SHARED_DRIVE}" "${CAS_TARGET_HW}"
else
    echo "No '${EFS_SHARED_DRIVE}' directory is available"
fi

header2 "committing release"
echo "commit_release ${WORKSPACE} ${RELEASE_DIR} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW}"
commit_release "${WORKSPACE}" "${RELEASE_DIR}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${CAS_TARGET_HW}"
RET_CODE=$((RET_CODE+$?))

if [[ ! "${BASE_VERSION}" =~ .*(oss|framework).* ]]; then
    header2 "Verifying release"
    echo "> verify_release ${WORKSPACE} ${RELEASE_DIR} '${CAS_TARGET_HW}-${BASE_VERSION}' ${CAS_TARGET_HW}"
    verify_release "${WORKSPACE}" "${RELEASE_DIR}" "${CAS_TARGET_HW}-${BASE_VERSION}" "${CAS_TARGET_HW}"

    RET_CODE=$((RET_CODE+$?))
    [ ${RET_CODE} -ne 0 ] && bail "missing files in the manifest/release commit"
fi
# END: release manipulation area

if [[ "${REFACTORING}" == "-" ]]; then
    # All set for pushing
    if [[ "${CAS_TARGET_HW}" =~ ${fw_hal_target_hw_pattern} ]] && [[ -z "${IS_RELEASE_CANDIDATE}" ]]; then
        for module in "${MODULES[@]}"; do
            header2 "Pushing ${module} manifest"
            eval MODULE_FETCH_BRANCH="\${${module}_FETCH_BRANCH}"
            eval MODULE_MANIFEST_DIR="\${${module}_MANIFEST_DIR}"
            eval MODULE_MANIFEST_REMOTE="\${${module}_MANIFEST_REMOTE}"
            eval PREVIOUS_MODULE_BASELINE="\${PREVIOUS_${module}_BASELINE}"

            if [[ -d "${MODULE_MANIFEST_DIR}" ]]; then
                echo "> push_hal_fw_manifest '${WORKSPACE}' '${MODULE_MANIFEST_DIR}' '${MODULE_MANIFEST_REMOTE}' '${PREVIOUS_MODULE_BASELINE}' '${MODULE_FETCH_BRANCH}' '${PUSH_RESULTS}' '${BASELINE_NAME}' '${VARIANT}'"
                push_hal_fw_manifest "${WORKSPACE}" "${MODULE_MANIFEST_DIR}" "${MODULE_MANIFEST_REMOTE}" "${PREVIOUS_MODULE_BASELINE}" "${MODULE_FETCH_BRANCH}" "${PUSH_RESULTS}" "${BASELINE_NAME}" "${VARIANT}"
                RET_CODE=$((RET_CODE + $?))
            fi
        done
    fi
    [[ ${RET_CODE} -ne 0 ]] && bail "unable to push_hal_fw_manifest"

    header2 "PUSHING MANIFEST"
    echo "> push_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_REMOTE} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${RELEASE_ID} ${PUSH_RESULTS}"
    push_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${MANIFEST_REMOTE}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${RELEASE_ID}" "${PUSH_RESULTS}"
    RET_CODE=$((RET_CODE+$?))

    if [[ "${PUSH_RESULTS}" == "true" ]]; then
        regexes=(
            "^p1/fc/pss-v2x/soc/conti-v2x-stack$"
            "^p1/package/codeaurora/caf-open-avb$"
            "^p1/package/conti/audio-controller$"
            "^p1/package/conti/conti(-hal)?-fs(-[-\w]+)?$"
            "^p1/package/conti/conti-.*-sepolicy$"
            "^p1/package/conti/conti-.*hal.*$"
            "^p1/package/conti/conti-location-mgr$"
            "^p1/package/conti/conti-mcm$"
            "^p1/package/conti/conti-nad.*$"
            "^p1/package/conti/conti-openssl-engine$"
            "^p1/package/conti/conti-persistence$"
            "^p1/package/conti/conti-power-mgr$"
            "^p1/package/conti/conti-psapcall$"
            "^p1/package/conti/conti-swl.*$"
            "^p1/package/conti/conti-vcs$"
            "^p1/package/conti/conti-v2x-apps$"
            "^p1/package/conti/conti-v2x-mgr$"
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

if [[ "${PUSH_RESULTS}" == "true" ]] || [[ "${REFACTORING}" == "${BASELINE_NAME}" ]]; then
    echo "> verify_reference ${MANIFESTS_DIR} ${MANIFEST_REMOTE} ${BASELINE_NAME}"
    verify_reference "${MANIFESTS_DIR}" "${MANIFEST_REMOTE}" "${BASELINE_NAME}"
    RET_CODE=$((RET_CODE+$?))
    [[ ${RET_CODE} -ne 0 ]] && bail "unable to find release reference"

    header2 "PUSHING RELEASE"
    # Toolchain build also push to a development branch so they can be used by developers
    [[ -n "${IS_TOOLCHAIN_PROJECT}" ]] && _MANIFEST_BRANCH="${MANIFEST_BRANCH}"

    push_release "${WORKSPACE}" "${RELEASE_DIR}" "${RELEASE_REMOTE}" "${BASELINE_NAME}" "${_MANIFEST_BRANCH}"

    echo "> verify_reference ${RELEASE_DIR} ${RELEASE_REMOTE} ${BASELINE_NAME}"
    verify_reference "${RELEASE_DIR}" "${RELEASE_REMOTE}" "${BASELINE_NAME}"
    RET_CODE=$((RET_CODE+$?))
    [[ ${RET_CODE} -ne 0 ]] && bail "unable to find release reference"
fi
# End packaging steps

header2 "SAVE versions"
OTP_VERSION=$(git --git-dir="${RELEASE_DIR}/.git" log | grep -i otp- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1)
LAST_REL_DATE=$(git --git-dir="${MANIFESTS_DIR}/.git" log "origin/${PREVIOUS_BASELINE}" -1 --format=%ad)
echo "OTP_VERSION=${OTP_VERSION}" | tee "${WORKSPACE}/otp_versions.txt"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "PREV_REL_DATE=${LAST_REL_DATE}" | tee -a "${WORKSPACE}/otp_versions.txt"

# On the fly arguments
[ -n "${LINUX_KERNEL_VERSION}" ] && echo "LINUX_KERNEL_VERSION=${LINUX_KERNEL_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${LINUX_VERSION}" ] && echo "LINUX_VERSION=${LINUX_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${NAD_CAS_MODEM_STRING}" ] && echo "NAD_CAS_MODEM_STRING=${NAD_CAS_MODEM_STRING}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${NAD_SVN_VERSION}" ] && echo "NAD_SVN_VERSION=${NAD_SVN_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${OTP_HOST_VERSION}" ] && echo "OTP_HOST_VERSION=${OTP_HOST_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${OTP_TOOLCHAIN_VERSION}" ] && echo "OTP_TOOLCHAIN_VERSION=${OTP_TOOLCHAIN_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${QCOM_BOOT_VERSION}" ] && echo "QCOM_BOOT_VERSION=${QCOM_BOOT_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${QCOM_EAP_VERSION}" ] && echo "QCOM_EAP_VERSION=${QCOM_EAP_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${TELUX_VERSION}" ] &&  echo "TELUX_VERSION=${TELUX_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${QCOM_METABUILD_STRING}" ] &&  echo "QCOM_METABUILD_STRING=${QCOM_METABUILD_STRING}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${M4_DEMO_IMAGE}" ] &&  echo "M4_DEMO_IMAGE=${M4_DEMO_IMAGE}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${SCFW_VERSION}" ] &&  echo "SCFW_VERSION=${SCFW_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
[ -n "${SECO_VERSION}" ] &&  echo "SECO_VERSION=${SECO_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"

#Get API versions
#read API Versions from coti-tp-common Makefile
echo "Getting API Versions"
API_FILE=${WORKSPACE}/package/conti/conti-tp-common/Makefile
if [[ -f "${API_FILE}" ]]; then
    API_HAL_VERSION=$(grep "^TP_HAL_API_VERSION" "${API_FILE}" | cut -d '=' -f 2 | sed 's/[[:space:]]*//g' | head -n1)
    API_FW_VERSION=$(grep "^TP_FW_API_VERSION" "${API_FILE}" | cut -d '=' -f 2 | sed 's/[[:space:]]*//g'  | head -n1)
    [[ -n "$API_HAL_VERSION" ]] && echo "API_HAL_VERSION=${API_HAL_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
    [[ -n "$API_FW_VERSION" ]] && echo "API_FW_VERSION=${API_FW_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
else
    echo "No API_FILE is available"
fi

popd >/dev/null
echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
