#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2017-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Script: sync.sh
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"
# Command line arguments
[[ "$#" -ne 4 ]] && usage

usage(){
  echo "Usage: "
  echo -e "\t${SCRIPT_NAME} REPOSITORY BUILD_TAG BUILD_ID JOB_BASE_NAME"
  exit 13
}

# Command line arguments
REPOSITORY="$1"
BUILD_TAG="$2"
BUILD_ID="$3"
JOB_BASE_NAME="$4"

# Calculate parameters
WORKSPACE=${PWD}

source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/sync/sync.lib"
source "${WORKSPACE}/.launchers/linux/qualcomm/qualcomm.lib"

echo "Adding proxy variables"
export http_proxy="cntlm:3128"
export https_proxy="cntlm:3128"

# Download local repo if not already available
header1 "Install repo tool"
install_repo

CHIPSET=$(echo "${BUILD_ID//-/ }" | awk '{print $NF}')
[[ "${CHIPSET}" == "ERROR" ]] && echo "ERROR: Missing chipset configuration" && exit 10

SHARED_DRIVE="/u01/app/jenkins/builds/qualcomm/${JOB_BASE_NAME}/${BUILD_ID}"
BASELINE_DOC_DIR="/u01/app/jenkins/documents/qualcomm/${JOB_BASE_NAME}/${BUILD_ID}"
mkdir -pv "${SHARED_DRIVE}" "${BASELINE_DOC_DIR}"

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_ID=${BUILD_ID}"
echo "BUILD_TAG=${BUILD_TAG}"
echo "CHIPSET=${CHIPSET}"
echo "REPOSITORY=${REPOSITORY}"
echo "SHELL=${SHELL}"
echo
echo "CLOBBER=${CLOBBER}"
echo "WORKSPACE=${WORKSPACE}"
echo "SHARED_DRIVE=${SHARED_DRIVE}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo
echo "***************************************"

RET_CODE=0
header3 "Calculate Base Directory"
base_directory=$(calculate_base_directory "${WORKSPACE}")

pushd "${base_directory}"

    header1 "Save Build artifacts"
    if [[ -d "poky" ]]; then
        BUILD_BASE="poky/"
    elif [[ -d "oe-core" ]]; then
        BUILD_BASE="oe-core/"
    else
        BUILD_BASE=""
    fi

    header3 "About"
    ABOUT_HTML=($(find "${WORKSPACE}" -maxdepth 1 -type f -name about.html))
    if [[ -f "${ABOUT_HTML[0]}" ]]; then
        for destination in ${SHARED_DRIVE} ${BASELINE_DOC_DIR}; do
          cp -vf "${ABOUT_HTML[0]}" "${destination}"
        done
    fi

    header3 "bitbake info"
    [[ -f "${WORKSPACE}/bitbake_env" ]] && cp -vf "${WORKSPACE}/bitbake_env" "${BASELINE_DOC_DIR}"

    header3 "Manifest"
    IMAGE_DIR=($(find "${base_directory}/${BUILD_BASE}build"/tmp*/deploy -name images -type d -print -quit))
    if [[ -d "${IMAGE_DIR[0]}" ]]; then
        echo "> rsync -av --no-l --include='*.manifest' --include='*.cfg' --include='*/' --exclude='*' ${IMAGE_DIR[0]} ${BASELINE_DOC_DIR}"
        rsync -av --no-l --include='*.manifest' --include='*.cfg' --include='*/' --exclude='*' "${IMAGE_DIR[0]}" "${BASELINE_DOC_DIR}"
    else
        echo "IMAGE_DIR not found under: '${base_directory}/${BUILD_BASE}/build'"
    fi

    header3 "Build History"
    BUILD_HISTORY_DIR="${base_directory}/${BUILD_BASE}build/buildhistory"
    if [[ -d "${BUILD_HISTORY_DIR}" ]]; then
        echo "> rsync -av --exclude='.git' ${BUILD_HISTORY_DIR} ${BASELINE_DOC_DIR}"
        rsync -av --exclude='.git' "${BUILD_HISTORY_DIR}" "${BASELINE_DOC_DIR}"
    else
        echo "BUILD_HISTORY_DIR not found under: '${BUILD_HISTORY_DIR}'"
    fi

    header3 "Kernel Build Artifacts"
    STAGING_KERNEL_BUILD_DIR=($(find "${base_directory}/${BUILD_BASE}build" -name 'kernel-build-artifacts' -type d -print -quit))
    if [[ -n "${STAGING_KERNEL_BUILD_DIR[0]}" ]]; then
        echo "> rsync -a --no-l --exclude='*.cmd' --exclude='*.tmp' ${STAGING_KERNEL_BUILD_DIR[0]} ${BASELINE_DOC_DIR}"
        rsync -a --no-l --exclude='*.cmd' --exclude='*.tmp' "${STAGING_KERNEL_BUILD_DIR[0]}" "${BASELINE_DOC_DIR}"
    else
        echo "No kernel-build-artifacts ara available"
    fi

    header1 "Push TAGS"
    # This syncs the repositories fetched by repo tool
    for repo_pair in $(get_associative_list "${CHIPSET}"); do
        conti_repo=$(echo "${repo_pair}" | cut -d':' -f1)
        caf_repo=$(echo "${repo_pair}" | cut -d':' -f2)

        echo "> sync_repo ${caf_repo} ${conti_repo} ${BUILD_ID}"
        sync_repo "${caf_repo}" "${conti_repo}" "${BUILD_ID}"
    done

    # Additionally we're trying to sum efforts into a single branch (when possible) for matching HWs
    header1 "Push CAF-UPSTREAMS"
    echo "> get_associative_list_for_upstreams ${CHIPSET}"
    for repo_pair in $(get_associative_list_for_upstreams "${CHIPSET}"); do
        conti_repo=$(echo "${repo_pair}" | cut -d':' -f1)
        caf_path=$(echo "${repo_pair}" | cut -d':' -f3)

        # This deviates to the previous routine from the fact that we need to calculate the upstream
        # based in the current manifest
        caf_upstream=$(repo manifest | grep "${caf_path}" | sed -n 's@.*upstream="\(.*\)"/>@\1@p' | sed 's@refs/heads/@@g')

        echo "> sync_repo ${caf_path} ${conti_repo} ${caf_upstream} UPSTREAM"
        sync_repo "${caf_path}" "${conti_repo}" "${caf_upstream}" 'UPSTREAM'
    done

    if [[ -d "poky" ]]; then
        header1 "Push POKY Branches"
        echo "> sync_repo_map_packages ${base_directory} poky oe-init-build-env ${BUILD_ID} ${CHIPSET} poky"
        sync_repo_map_packages "${base_directory}" poky oe-init-build-env "${BUILD_ID}" "${CHIPSET}" poky
        ## TODO: count the number of succeed packages and print a summary
    fi

    header1 "Push META recipes"
    [[ -d "poky" ]] && META_DIR_BASE="poky" || META_DIR_BASE="sources"
    if [[ -d "${META_DIR_BASE}" ]]; then
        echo "> push_meta_recipes ${base_directory} ${META_DIR_BASE} ${BUILD_ID}"
        push_meta_recipes "${base_directory}" "${META_DIR_BASE}" "${BUILD_ID}"
    else
        echo "Recipe codebase not found at: '${META_DIR_BASE}'"
    fi
popd
echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
exit ${RET_CODE}
# ----------------------------------------------------------- #
