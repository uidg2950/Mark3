#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2018-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: base_ctp_pd_build.sh
# *
# *  Description:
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
export PROJECT=${2}                   # ford_tcu
export BASELINE_NAME=${3}             # ${CAS_TARGET_HW}_ctp_${BUILD_NUMBER} / ${NEW_VERSION} = ford-na_ctp_1234
export PRODUCT_VERSION=${4}           # - / ford-na-4.y / ford-na-4.6.3.4
export CAS_TARGET_HW=${5}             # ford-na
export FLAVOR=${6}                    # devel or prod
export UPDATE_BANNER=${7}             # 1
export BUILD_RPM=${8}                 # 1
export BUILD_CLOBBER=${9}             # 1
export PUSH_RESULTS=${10}              # 1
export BUILD_NUMBER=${11}             # 234##
export OTP_PROJECT=${12}
export OTP_VERSION=${13}              # - / otp-mdm9x28-2.37.3.0 / otp-mdm9x28-2.y
export FORD_EXTERNAL_PROJECT=${14}    # ford_g3/manifest
export FORD_EXTERNAL_BRANCH=${15}     # bundle4-int
export FORD_TCU_BASELINE=${16}        # TCU_B4_07.00.012 (Golden Baseline)

echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/modem.lib

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

if [ "$#" -lt 7 ] || [ "$#" -gt 16 ]; then
    bail "Illegal number of parameters: $#"
fi

# SCRIPT VARIABLES
# MUST recheck these variables
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
PROJECT_MANIFEST_DIR="${WORKSPACE}/.repo/project-manifest"
PLATFORM_MANIFEST_DIR="${WORKSPACE}/platform/manifest"
LINUX_DIR="${WORKSPACE}/package/opensource/linux"
PROJECT_DIR="${WORKSPACE}/project"
RELEASE_DIR="${WORKSPACE}/release"
RELEASE_HOST_DIR="${WORKSPACE}/release-host"
RELEASE_TOOLCHAIN_DIR="${WORKSPACE}/release-toolchain"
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
echo "FLAVOR:               ${FLAVOR}"
echo "UPDATE_BANNER:        ${UPDATE_BANNER}"
echo "BUILD_RPM:            ${BUILD_RPM}"
echo "BUILD_CLOBBER:        ${BUILD_CLOBBER}"
echo "PUSH_RESULTS:         ${PUSH_RESULTS}"
echo ""
echo "RELEASE_DIR:          ${RELEASE_DIR}"
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo "EFS_SHARED_DRIVE       ${EFS_SHARED_DRIVE}"
echo "PROJECT_MANIFEST_DIR: ${PROJECT_MANIFEST_DIR}"
echo "PLATFORM_MANIFEST_DIR:${PLATFORM_MANIFEST_DIR}"
echo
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

MANIFEST_BRANCH="${PRODUCT_VERSION}"

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init ${PROJECT} ${MANIFEST_BRANCH}

header2 "REESTABLISH MANIFEST_DIR STATUS"
reestablish_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_BRANCH}

# Modify Change Platform Baseline
header1 "Change Platform Baseline to '${OTP_VERSION}'"
pushd ${MANIFESTS_DIR}
    previous_platform_revision=$(grep "p1/project/${OTP_PROJECT}/manifest" default.xml | sed -n 's/.*revision="\([^"]*\)".*/\1/p')
    sed -i "s@${previous_platform_revision}@${OTP_VERSION}@g" default.xml
    git diff --unified=0
popd
# END: Change Platform Baseline

header2 "REPO SYNC"
header2 "Download Platform + Platform Overrides"
repo_sync
RET_CODE=$((${RET_CODE} + $?))

header2 "Download HAL and FW Manifests + Overrides packages"
repo_sync
RET_CODE=$((${RET_CODE} + $?))

# Main repo_sync
header2 "Download HAL and FW packages"
repo_sync
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to sync errors"

header1 "Return original manifest"
pushd ${MANIFESTS_DIR}
    echo "git reset --hard"
    git reset --hard
popd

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
    RET_CODE=$((${RET_CODE} + $?))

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
    RET_CODE=$((${RET_CODE} + $?))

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
    RET_CODE=$((${RET_CODE} + $?))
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

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to get a manifest file"

header2 "make pull and compile latest"
echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
RET_CODE=$((${RET_CODE} + $?))
[ ${RET_CODE} -ne 0 ] && bail "unable to compile"

# if a FORD project was specified, we download their external packages and set
# the corresponding variable "CAS_EXTERNAL_PACKAGE"
if [ -n "${FORD_EXTERNAL_PROJECT}" ]; then

    # Create a temporary directory to store the external packages
    SOC_WORKSPACE=$(mktemp -d)

    # Export the location of the packages
    export CAS_EXTERNAL_PACKAGE_PATH="${SOC_WORKSPACE}/soc/PRJ_SOC/ford"

    echo "##################################################################"
    echo "                         FORD DETAILS"
    echo
    echo "Build description: "
    echo
    echo "FORD_EXTERNAL_PROJECT:        ${FORD_EXTERNAL_PROJECT}"
    echo "FORD_EXTERNAL_BRANCH:         ${FORD_EXTERNAL_BRANCH}"
    echo "FORD_TCU_BASELINE:            ${FORD_TCU_BASELINE}"
    echo
    echo "SOC_WORKSPACE:                ${SOC_WORKSPACE}"
    echo "CAS_EXTERNAL_PACKAGE_PATH:    ${CAS_EXTERNAL_PACKAGE_PATH}"

    # Move to the SOC_WS directory to download the soc packages
    pushd ${SOC_WORKSPACE}

        header1 "Downloading Ford External Packages"
        echo "Repo Init Ford Packages"
        echo "repo init -u ${FORD_EXTERNAL_PROJECT} -b ${FORD_EXTERNAL_BRANCH} -g soc --quiet"
        repo init -u ${FORD_EXTERNAL_PROJECT} -b ${FORD_EXTERNAL_BRANCH} -g soc --quiet
        RET_CODE=$((${RET_CODE} + $?))

        # This download the latest project
        echo "repo sync --quiet"
        repo sync --quiet
        RET_CODE=$((${RET_CODE} + $?))

        echo 'Downloading "Golden" Baseline'
        repo forall -c git checkout ${FORD_TCU_BASELINE}
        RET_CODE=$((${RET_CODE} + $?))

    # Return to the main directory
    popd
fi
[ ${RET_CODE} -ne 0 ] && bail "unable to complete FORD_EXTERNAL_PROJECT"

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}" | tee -a ${PROPERTIES_FILE}

header2 "Check untracked files"
repo_status -j8 repo_audit

# Start packaging steps
[ ${RET_CODE} -ne 0 ] && bail "unable to commit results due to 'make'"

# If conti-fs was nos built we won't have the correct timestamp
if [ "${UPDATE_BANNER}" == "true" ]; then
    header2 "Update banner"
    echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}"
    bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}
    RET_CODE=$((${RET_CODE} + $?))
fi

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

# if this directory was generated for Ford, we should delete it
echo "Remove SOC_WORKSPACE"
[ -d ${SOC_WORKSPACE} ] && rm -rf ${SOC_WORKSPACE}

popd >/dev/null
# ----------------------------------------------------------- #
