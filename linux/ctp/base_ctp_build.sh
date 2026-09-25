#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2018-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: base_ctp_build.sh
# *
# *  Description:
# *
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
export BASELINE_NAME=${3}
export CAS_TARGET_HW=${4}
export FLAVOR=${5}
export UPDATE_BANNER=${6}
export BUILD_RPM=${7}
export BUILD_CLOBBER=${8}
export PUSH_RESULTS=${9}
export BUILD_NUMBER=${10}
export RELEASE_ID=${11}
export OTP_PROJECT=${12}
export OTP_VERSION=${13}
export PRODUCT_VERSION=${14}

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/modem.lib"

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

if [ "$#" -lt 7 ] || [ "$#" -gt 14 ]; then
    bail "Illegal number of parameters: $#"
fi

# SCRIPT VARIABLES
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
# These are the default locations used by the 3.y lines, however previous release lines used a
# different location that can only be checked after the first repo sync is executed for them.
HAL_MANIFEST_DIR="${WORKSPACE}/manifests/platform-hal"
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/manifests/platform-framework"
# Default location for repo tools
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
LINUX_DIR="${WORKSPACE}/package/opensource/linux"
PROJECT_DIR="${WORKSPACE}/project"
RELEASE_DIR="${WORKSPACE}/release"
RELEASE_HOST_DIR="${WORKSPACE}/release-host"
RELEASE_TOOLCHAIN_DIR="${WORKSPACE}/release-toolchain"
# SUB-MANIFESTS
MODULES=('FRAMEWORK' 'HAL')
# Output consumed by pipelines
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"

# Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_NAME=${BASELINE_NAME}"         | tee -a ${PROPERTIES_FILE}
    echo "BUILD_FILES_URL=${WORKSPACE}"           | tee -a ${PROPERTIES_FILE}
    echo "END: $(basename $0) [${RET_CODE}]: $(date)"
}

trap on_exit EXIT

# Overall return status
RET_CODE=0

# BUILD VARIABLES
if [ "${PUSH_RESULTS}" == "true" ]; then
    export bld_version_number=$(echo ${BASELINE_NAME} | rev | cut -d- -f1 | rev)
fi

export BUILD_INFO=${BASELINE_NAME}  #Required for persistence verification

[[ ! "${PROJECT}" =~ otp-toolchain ]] && EFS_SHARED_DRIVE=$(get_efs_shared_drive "${CAS_TARGET_HW}" "${WORKSPACE}")

# Variant changes the behavior on modem and fetch along with FW and HAL
VARIANT=$(get_variant "${BASE_VERSION}")

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "WORKSPACE:            ${WORKSPACE}"
echo "PROJECT:              ${PROJECT}"
echo "BASELINE_NAME:        ${BASELINE_NAME}"
echo "OTP_PROJECT:          ${OTP_PROJECT}"
echo "OTP_VERSION:          ${OTP_VERSION}"
echo "PRODUCT_VERSION:      ${PRODUCT_VERSION}"
echo "CAS_TARGET_HW:        ${CAS_TARGET_HW}"
echo "UPDATE_BANNER:        ${UPDATE_BANNER}"
echo "BUILD_RPM:            ${BUILD_RPM}"
echo "BUILD_CLOBBER:        ${BUILD_CLOBBER}"
echo "PUSH_RESULTS:         ${PUSH_RESULTS}"
echo "RELEASE_ID:           ${RELEASE_ID}"
echo ""
echo "RELEASE_DIR:          ${RELEASE_DIR}"
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo "EFS_SHARED_DRIVE       ${EFS_SHARED_DRIVE}"
echo
echo "VARIANT:              ${VARIANT}"
echo "bld_version_number=${bld_version_number}"
echo

header1 "BUILD AREA"
pushd ${WORKSPACE} >/dev/null

if [ -n "${WORKSPACE}" ]; then
    # Force bootstrap
    ERASE=('logs' '*.properties' 'sdk' 'UPC' '*.tar.gz' '*.tar' '*.txt' '.build' 'release-host' 'release-toolchain')
    if [ "${BUILD_CLOBBER}" == "true" ]; then
        ERASE+=('.repo/local_manifests' '*')    # Delete all contents but hidden ones
    fi

    echo "Deleting previous contents"
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf ${WORKSPACE}/${FILE}
    done
fi

MANIFEST_BRANCH="${OTP_VERSION}"

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init ${OTP_PROJECT} ${MANIFEST_BRANCH}

header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')

header2 "REESTABLISH MANIFEST_DIR STATUS"
reestablish_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_BRANCH}

header2 "REPO SYNC"

# Check if sub-manifest references need to be re-calculated
[[ -d "${HAL_MANIFEST_DIR}" ]] || { HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"; LEGACY="x"; }
[[ -d "${FRAMEWORK_MANIFEST_DIR}" ]] || { FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"; LEGACY="x"; }

if [[ 1 ]]; then
    # Double sync is only needed the first time
    if [ ! -d "${FRAMEWORK_MANIFEST_DIR}" ] && [ ! -d "${HAL_MANIFEST_DIR}" ]; then
        echo "Incomplete area found, doing first sync"
        echo "repo_sync soft full"
        repo_sync "soft" "full"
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

    [[ ${RET_CODE} -ne 0 ]] && bail "unable to sync repositories"
fi

# Main repo_sync
header2 "Main sync"
echo "repo_sync soft"
repo_sync soft
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to sync errors"
# END: repo sync

header1 "Replace project configuration"
pushd ${PROJECT_DIR}
    project_remotes=($(git remote))
    remote_project_pattern="(^|\s)${CAS_TARGET_HW}($|\s)"
    if [[ "${project_remotes[@]}" =~ ${remote_project_pattern} ]]; then
        echo "> Remote for '${CAS_TARGET_HW}' is already present"
        git remote -v
    else
        remote_project="$(git remote get-url origin | sed "s@/${OTP_PROJECT}/@/${PROJECT}/@g")"
        echo "> Adding remote for '${CAS_TARGET_HW}' as ${remote_project}"
        git remote add ${CAS_TARGET_HW} ${remote_project}
    fi


    echo "> git fetch ${CAS_TARGET_HW} --prune"
    git fetch ${CAS_TARGET_HW} --prune
    RET_CODE=$((RET_CODE + $?))

    # Calculate the reference
    header2 "Calculate project revision"
    tmp_pd_dir=$(mktemp -d /tmp/${PROJECT}-XXXX)
    platform_dir="platform/manifest"
    pushd ${tmp_pd_dir}
        let sync_try=0
        let max_retries=5

        echo "> repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PRODUCT_VERSION} -g all --quiet"
        repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PRODUCT_VERSION} -g all --quiet
        until [[ -d "project" && -d "platform/manifest" ]]; do
            echo "> repo sync --quiet"
            repo sync --quiet
            sync_try=$((${sync_try}+1))
            [ ${sync_try} -gt ${max_retries} ] && bail "Unable to calculate project references"
        done
        project_revision=$(repo info project/ | grep 'Current revision' | sed 's/.*: //g')
        previous_platform_version_revision=$(repo info platform/manifest | grep 'Current revision' | sed 's/.*: //g')

        # Calculate the differences between platform versions in a patch
        pushd platform/manifest
            echo "> git remote update"
            git remote update
            otp_version_revision=$(git rev-parse origin/${OTP_VERSION})

            # --unified=0 is used to display only the +/- differences
            echo "> git diff --unified=0 ${previous_platform_version_revision}..${otp_version_revision} -- default.xml"
            platform_revisions=($(git diff --unified=0 ${previous_platform_version_revision}..${otp_version_revision} -- default.xml | grep 'otp/main' | sed -n 's/.*revision="\([^"]*\)" .*/\1/p'))
            echo "platform_revisions=${platform_revisions[@]}"
            previous_platform_main=${platform_revisions[0]}
            current_platform_main=${platform_revisions[1]}
        popd
    popd
    rm -rf ${tmp_pd_dir}

    header2 "Generate platform differences"
    if [ -n "${current_platform_main}" ]; then
        diff_file=$(mktemp /tmp/XXXXXXXXX.patch)
        echo "> git diff ${previous_platform_main}..${current_platform_main} > ${diff_file}"
        git diff ${previous_platform_main}..${current_platform_main} > ${diff_file}
    else
        echo "> No platform changes found under otp/main"
    fi

    header2 "> Moving to project revision ${project_revision}"
    # Check if the references exists first
    if git show-ref ${CAS_TARGET_HW}/${project_revision} > /dev/null; then
        echo "Updating project_revision: ${project_revision} -> ${CAS_TARGET_HW}/${project_revision}"
        project_revision=${CAS_TARGET_HW}/${project_revision}
    fi

    git checkout ${project_revision}
    RET_CODE=$((RET_CODE + $?))

    header2 "Apply platform patch"
    if [ -n "${diff_file}" ]; then
        pushd ${CAS_TARGET_HW}
            echo "patch -p2 -f < ${diff_file}"
            patch -p2 -f < ${diff_file}
        popd

        header3 "Promote platform patch"
        install --verbose ${diff_file} ${WORKSPACE}/${BASELINE_NAME}.patch
    else
        echo "> No platform changes found under otp/main"
        touch ${WORKSPACE}/${BASELINE_NAME}.patch
    fi

    # DRT FIXES; FIXES MERGED ON NEWEST BUILDS
    if [ "${CAS_TARGET_HW}" == "drt-entry" ]; then
        header2 "Specific patches for DRT"

        if [ -n "$(find -name install_patches)" ]; then
            header2 "Remove install_patches file"
            find -name install_patches -delete
        fi

        header2 "Removing override specs"
        find -name *.mk -delete

        header2 "Removing OTP_BASELINE_VERSION"
        sed -i '/OTP_BASELINE_VERSION/d' ${CAS_TARGET_HW}/config/board
    fi
    # END: drt fixes

    echo "> Current status"
    git status

    echo "> Differences"
    git diff
popd
[ ${RET_CODE} -ne 0 ] && bail "unable to Replace project configuration"

if [ "${BUILD_RPM}" == "true" ]; then
    header2 "ENABLING RPM"
    enable_rpm ${WORKSPACE}
elif [ "${BUILD_RPM}" == "false" ]; then
    header2 "DISABLING RPM"
    disable_rpm ${WORKSPACE}
else
    echo "Nothing to do with ARM licenses"
fi

header2 "Create empty release area"
mkdir -pv ${RELEASE_DIR}
pushd ${RELEASE_DIR}
    git init
popd

header2 "CLOBBER WORK AREA"
if [ "${BUILD_CLOBBER}" == "false" ]; then
    echo "make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
else
    echo "make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
    RET_CODE=$((RET_CODE + $?))
    [ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to make clobber"
fi

if [ -d "${LINUX_DIR}" ]; then
    header2 "GET LINUX AND KERNEL VERSION"
    pushd ${LINUX_DIR}
        LINUX_VERSION=$(git describe --tags --always --dirty 2>/dev/null)
        echo "LINUX_VERSION=${LINUX_VERSION}"
        LINUX_KERNEL_VERSION=$(make ${PROD_STR} -s kernelversion)
        echo "LINUX_KERNEL_VERSION=${LINUX_KERNEL_VERSION}"
    popd
fi

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log ${WORKSPACE} ${OTP_VERSION}

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to get a manifest file"

header2 "make pull and compile latest"
echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
RET_CODE=$((RET_CODE + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to compile"

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}" | tee -a ${PROPERTIES_FILE}

header2 "Check untracked files"
repo_status -j8 repo_audit

# Calculate the current release-host version and release-toolchain version used
# and update the env-platform-config to be promoted

if [ -d "${RELEASE_HOST_DIR}" ] || [ -d "${RELEASE_TOOLCHAIN_DIR}" ]; then
    header2 "Updating release-host/toolchain versions"
    # Directory does not contain any local branch reference besides *.y

    if [ -d "${RELEASE_TOOLCHAIN_DIR}" ]; then
        echo "Get/Update release-toolchain"
        OTP_TOOLCHAIN_VERSION=$(git --git-dir=${RELEASE_TOOLCHAIN_DIR}/.git log -1 --oneline | cut -d " " -f2)
        [ $? -ne 0 ] && bail "while getting OTP_TOOLCHAIN_VERSION"
    fi

    if [ -d "${RELEASE_HOST_DIR}" ]; then
        echo "Get/Update release-host"
        OTP_HOST_VERSION=$(git --git-dir=${RELEASE_HOST_DIR}/.git log -1 --oneline | cut -d " " -f2)
        [ $? -ne 0 ] && bail "while getting OTP_HOST_VERSION"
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
    echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}"
    bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}
    RET_CODE=$((RET_CODE + $?))
fi

# Create images
if [[ ! "${PROJECT}" =~ otp-toolchain ]]; then
    header2 "MAKE image"
    echo "make image ${PROD_STR}"
    make image ${PROD_STR}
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

# NOTE: This area affects the manifest contents
# NOTE: This section affects the release area contents
header2 "COPYING xQCN FILES TO THE RELEASE AREA"
if [ -d "${EFS_SHARED_DRIVE}" ]; then
    echo "copy_xqcn_files ${RELEASE_DIR} ${EFS_SHARED_DRIVE}"
    copy_xqcn_files ${RELEASE_DIR} ${EFS_SHARED_DRIVE}
else
    echo "No '${EFS_SHARED_DRIVE}' directory is available"
fi
# END: release manipulation area
# End packaging steps


header2 "SAVE versions"
echo "OTP_VERSION=${OTP_VERSION}" | tee ${WORKSPACE}/otp_versions.txt

# On the fly arguments
[ -n "${LINUX_KERNEL_VERSION}" ] && echo "LINUX_KERNEL_VERSION=${LINUX_KERNEL_VERSION}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${LINUX_VERSION}" ] && echo "LINUX_VERSION=${LINUX_VERSION}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${OTP_HOST_VERSION}" ] && echo "OTP_HOST_VERSION=${OTP_HOST_VERSION}" | tee -a ${WORKSPACE}/otp_versions.txt
[ -n "${OTP_TOOLCHAIN_VERSION}" ] && echo "OTP_TOOLCHAIN_VERSION=${OTP_TOOLCHAIN_VERSION}" | tee -a ${WORKSPACE}/otp_versions.txt

popd >/dev/null
# ----------------------------------------------------------- #
