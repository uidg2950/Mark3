#!/bin/bash
# ******************************************************************************
# *   Copyright (c) 2019-2024 Continental Automotive Systems, Inc., all rights reserved
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: sdkc_constructor.sh
# *
# *   Description: Creates a build workspace from existing complete-sdk, toolchain,
# *                and host packaged tools and generate images disabling target goals.
# *      Features: +Control package revisions using manifest (otp/main, vivace/build, repo-admin).
# *                +Source environment variables from updated versions in mainline.
# *                +Disable target compilation goals.
# *                +Create workarea bootstrapping the system with newest toolchain and host tools.
# *                +Download and install comlete sdk from compressed version.
# *                +Create and upload images to sharedrive for testing.
# ******************************************************************************

LOGFILE="$(dirname "$0")/$(basename "$0" | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

#----------------------------------------------------------- #
#All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename "$0") $(date)"

# Command line parameters
export WORKSPACE=${1}
export PROJECT=${2}
export BASE_VERSION=${3}
export CAS_TARGET_HW=${4}
export FLAVOR=${5}
export RELEASE_ID_SDK=${6}
export BASELINE_VERSION=${7}
export JOB_NAME=${8}

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

if [ "$#" -lt 1 ] || [ "$#" -gt 8 ]; then
    bail "Illegal number of parameters: $#"
fi

# Sanitize inputs
RELEASE_ID="${RELEASE_ID_SDK//sdk-constructor-/''}"

# FIXME: Workaround for conmod-sa515m-3.y hosted in OTP Repositories
# sdktools & otp project branches.
PROJECT_NEST="${PROJECT}"
[[ "${RELEASE_ID}" =~ conmod-sa515m ]] && PROJECT_NEST="otp"
REMOTE="buic-scm:p1/project/${PROJECT_NEST}/manifest"

#Default values
RELEASE_REMOTE="buic-scm:p1/project/${PROJECT_NEST}/release-${CAS_TARGET_HW}"
TELEMATICS_DIR="/u01/app/jenkins/releases/${RELEASE_ID}"
BASELINE_DIR="${TELEMATICS_DIR}/${BASELINE_VERSION}-devel"
RET_CODE=0

#Script variables
RELEASE_HOST_DIR="${WORKSPACE}/release-host/fs/host"
RELEASE_TOOLCHAIN_DIR="${WORKSPACE}/release-toolchain/fs/devel"
MAIN_DIR="${WORKSPACE}/project"
BUILD_DIR="${WORKSPACE}/.build"
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
TOOLS_DIR="${WORKSPACE}/tools"
UNTAR_SDK_DIR="${WORKSPACE}/release/fs/devel"
BUILD_TOOLS_DIR="${TOOLS_DIR}/build"
ENV_BUILDSYS_FILE="${BUILD_DIR}/env-buildsys-static"
ENV_COMMON_FILE="${BUILD_DIR}/env-common"
SDKC_DIR="${WORKSPACE}/.launchers/linux/sdk"			#SDK Scripts for Constructor
ENV_OVERWRITE_FILE="${SDKC_DIR}/env-overwrite"
INSTALL_PRODFS_SDK_FILE="${SDKC_DIR}/install-prodfs-sdk"
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
PACKAGE_INFO_FILE="${BASELINE_DIR}/release/docs/package-info.txt"
IMG_SZ="4K"

#Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_VERSION=${BASELINE_VERSION}"  | tee "${PROPERTIES_FILE}"
    echo "BUILD_FILES_URL=${WORKSPACE}"          | tee -a "${PROPERTIES_FILE}"
    echo "SDK_OUTPUT=${SDK_OUTPUT}"              | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

header1 "DETAILS"
echo "WORKSPACE:     	   ${WORKSPACE}"
echo "PROJECT:       	   ${PROJECT}"
echo "BASE_VERSION:        ${BASE_VERSION}"
echo "CAS_TARGET_HW:       ${CAS_TARGET_HW}"
echo "BASELINE_VERSION:    ${BASELINE_VERSION}"
echo "RELEASE_ID:          ${RELEASE_ID}"
echo


## Environment checkups
# Shared Drive exist ? 
[[ ! -e "${TELEMATICS_DIR}" ]] && bail "shared drive ${TELEMATICS_DIR} is not available"

# Baseline exist ?
BASELINE_VERIFICATION=$(git ls-remote --heads buic-scm:p1/project/${PROJECT_NEST}/manifest "${BASELINE_VERSION}")
[[ -z "${BASELINE_VERIFICATION}" ]] && bail "${BASELINE_VERSION} baseline doesn't exist"

header1 "Deleting previous contents"
# Reuse of workspace
if [[ ! -z "${WORKSPACE}" ]]; then
    ERASE=('.build' 'sdk.tar.gz' 'sdk-internal.tar.gz' 'otp-host.tar.gz' 'toolchain.tar.gz' 'sdk-constructor.tar.gz')

    for FILE in "${ERASE[@]}"; do
        echo "rm -rf \"${WORKSPACE}/${FILE}\""
        rm -rf "${WORKSPACE}/${FILE}" &>/dev/null
    done
fi

header1 "BUILD AREA"
pushd "${WORKSPACE}" &>/dev/null

header1 "New Repository for ${BASELINE_VERSION} will be created"
repo_init "${PROJECT_NEST}" "${BASELINE_VERSION}"
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "Unable to repo_init due to sync errors"

header1 "Fixing Manifest for SDK Generation"
refs_to_remove=( "platform-framework" "platform-hal" "specs" "telematics-ut" )

# removing unnecessary references from Manifest
for ref in "${refs_to_remove[@]}"; do
  echo "Removing ${ref} reference"
  sed -i "/${ref}/d" "${MANIFESTS_DIR}/default.xml"
done

header2 "REPO SYNC"
echo "repo_sync soft full"
repo_sync soft full
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "Unable to commit results due to sync errors"

header2 "PREPARE WORK AREA"
header3 "Disabling target compilation goals"
sed -Ei '/export (bld_goals|bld_target_goals|bld_target_s_goals|\
bld_packages|bld_target_packages)/d' "${BUILD_TOOLS_DIR}"/scripts/misc/bootstrap

pattern=". \$(bld_build_dir)\/paths"
pattern_new="touch \$(bld_build_dir)\/paths"
[[ -f "${BUILD_TOOLS_DIR}/main.mk" ]] && sed -i "s/$pattern/$pattern_new/" "${BUILD_TOOLS_DIR}/main.mk"

echo "make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make clean ${PROD_STR} CAS_TARGET_HW="${CAS_TARGET_HW}"
[[ ${RET_CODE} -ne 0 ]] && bail "Unable to commit results due to make clean"

echo "make M=1 bootstrap ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make M=1 bootstrap ${PROD_STR} CAS_TARGET_HW="${CAS_TARGET_HW}"
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "Unable to commit results due to make bootstrap"

header3 "Install from compressed SDK"
echo "BASELINE_VERSION=${BASELINE_VERSION}"
SDK_REMOTE_PATH="${TELEMATICS_DIR}/${BASELINE_VERSION}-devel/sdk"
SDK_ARTIFACTS=("sdk.tar.gz" "otp-host.tar.gz" "toolchain.tar.gz")
SDK_ARTIFACTS_PATHS=( ${UNTAR_SDK_DIR} ${RELEASE_HOST_DIR} ${RELEASE_TOOLCHAIN_DIR} )
SACOUNT=${#SDK_ARTIFACTS_PATHS[@]} # Artifacts an Paths MUST have the same number of elements.
for (( c=0;c<SACOUNT;c++ )); do
    [[ ! -f "${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]}" ]] && bail "Unable to locate ${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]}"
    mkdir -p "${SDK_ARTIFACTS_PATHS[${c}]}"

    # Force soft link release/fs/host to point to downloaded release-host/fs/host
    if [[ "${SDK_ARTIFACTS[${c}]}" =~ host ]] && [[ -d release/fs ]]; then
        echo "Fix soft link at release/fs/host"
        pushd release/fs
        rm host &>/dev/null && ln -s ../../release-host/fs/host
        popd
    fi
    echo "rsync --stats --checksum ${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]} ${WORKSPACE}"
    rsync --stats --checksum "${SDK_REMOTE_PATH}/${SDK_ARTIFACTS[${c}]}" "${WORKSPACE}"
    echo "tar -zxf ${WORKSPACE}/${SDK_ARTIFACTS[${c}]} -C ${SDK_ARTIFACTS_PATHS[${c}]}"
    tar -zxf "${WORKSPACE}/${SDK_ARTIFACTS[${c}]}" -C "${SDK_ARTIFACTS_PATHS[${c}]}"
done

header3 "Update banner"
VERSION=$(echo ${BASELINE_VERSION} | sed 's/\(.*-\)//g')
BANNER_SDK_VERSION="${PROJECT}-${CAS_TARGET_HW}-sdk-${VERSION}"
echo "BANNER_SDK_VERSION=${BANNER_SDK_VERSION}"
echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BANNER_SDK_VERSION} DEVEL false ${PROD_STR}"
bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BANNER_SDK_VERSION} DEVEL false ${PROD_STR}
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "Unable to update banner"

header3 "Generating images"
[[ ${CAS_TARGET_HW} =~ mdm9x28 ]] && IMG_SZ="2K"
echo ". $INSTALL_PRODFS_SDK_FILE --workspace ${WORKSPACE} --image_size ${IMG_SZ}"
. $INSTALL_PRODFS_SDK_FILE --workspace "${WORKSPACE}" --image_size "${IMG_SZ}"
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "Image creation failed at i9nstall-prodfs-sdk"

header3 "replacing package-info.txt file"
# package-info.txt file generated through the sdk-constructor pipeline has some lacks
# due the environment used for generate this.
if [[ -f "${PACKAGE_INFO_FILE}" ]]; then
   echo "> replacing package-info.txt file"
   echo "cp ${PACKAGE_INFO_FILE} ${WORKSPACE}/release/docs/"
   cp "${PACKAGE_INFO_FILE}"  "${WORKSPACE}/release/docs/"
else
   echo "${PACKAGE_INFO_FILE} not found for replacement"
fi

# .build/env- files need to be sanitized to avoid including paths
# from the builder machine. This must be done after generating images
header3 "Updating env-buildsys-static"
echo "Overwriting ${ENV_BUILDSYS_FILE}"
[[ ! -f "${ENV_BUILDSYS_FILE}" ]] && bail "Unable to locate ${ENV_BUILDSYS_FILE}"
while read var; do
    var_name=$(echo "${var}" | awk -F '[ =]' '{print $2}')
    [[ ! -z "${var_name}" ]] && sed -i "s@.*$var_name=.*@$var@" "${ENV_BUILDSYS_FILE}"
done <$ENV_OVERWRITE_FILE

header3 "Updating env-common"
echo "Overwriting ${ENV_COMMON_FILE}"
[[ ! -f ${ENV_COMMON_FILE} ]] && bail "Unable to locate ${ENV_COMMON_FILE}"
sed -i "s@.*CAS_WORKDIR=.*@@" "${ENV_COMMON_FILE}"

header2 "Copying IMAGES"
SDK_OUTPUT="${TELEMATICS_DIR}/../${RELEASE_ID_SDK}/${BASELINE_VERSION}/release"
mkdir -p "${SDK_OUTPUT}"
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "Can't create ${SDK_OUTPUT}"

ARTIFACTS=(metrics docs images)
for ARTIFACT in "${ARTIFACTS[@]}"; do
    header3 "Copying ${ARTIFACT}"
    if [[ -d "${WORKSPACE}/release/${ARTIFACT}" ]]; then
        echo "rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/release/${ARTIFACT} ${SDK_OUTPUT}"
        rsync -av --no-o --no-g --no-perms --no-links --omit-dir-times --delete --partial ${WORKSPACE}/release/${ARTIFACT} ${SDK_OUTPUT}
    else
        echo "Directory ${WORKSPACE}/release/${ARTIFACT} is not available"
    fi
done
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && bail "Unable to complete upload of images to ${SDK_OUTPUT}"

# copying xqcn_mcfg_versions.txt
if [[ -f "${WORKSPACE}/xqcn_mcfg_versions.txt" ]]; then
    header3 "copying xqcn_mcfg_versions.txt file"
    echo "cp ${WORKSPACE}/xqcn_mcfg_versions.txt ${SDK_OUTPUT}/../"
    cp "${WORKSPACE}/xqcn_mcfg_versions.txt" "${SDK_OUTPUT}/../"
    [[ $? -ne 0 ]] && bail "Unable to copy ${WORKSPACE}/xqcn_mcfg_versions.txt file"
fi

popd
# ----------------------------------------------------------- #
