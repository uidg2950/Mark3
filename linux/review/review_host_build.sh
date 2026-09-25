#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: review_host_build.sh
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
export JOB_NAME=${2}
export PROJECT=${3}
export BASE_VERSION=${4}
export BASELINE_NAME=${5}
export CAS_TARGET_HW=${6}
export FLAVOR=${7}
export BUILD_CLOBBER=${8}
export GERRIT_PROJECT=${9}
export GERRIT_BRANCH=${10}
export GERRIT_CHANGE_NUMBER=${11}
export GERRIT_PATCHSET_NUMBER=${12}
export GERRIT_REFSPEC=${13}
export REPO_DOWNLOAD_TYPE=${14}
export FRAMEWORK_ONLY=${15}
# Depends-On was handled as optional here, making impossible to handle more
# optional parameters. key=value is now introduced from this point to allow
# empty values for Depends-On and further unlimited flags as OTP_TOOLCHAIN_VERSION=
export DEPENDS_ON=${15#DEPENDS_ON=} # Strip is needed to pass CSV only
# Parameter OTP_TOOLCHAIN_VERSION not needed by HOST builds

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/review.lib"

# is able to handle FLAVOR="NOT_USED"
PROD_STR=$(check_and_get_prod_str ${FLAVOR})

if [[ "$#" -lt 14 ]] || [[ "$#" -gt 17 ]]; then
    bail "Illegal number of parameters: $#"
fi

## SCRIPT VARIABLES
# MANIFEST SOURCES
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
# PACKAGE SOURCES
RELEASE_DIR="${WORKSPACE}/release"
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
# FLOW CONTROL
FIRST_SYNC=

# Repo configuration
REPO_BRANCH="stable-conti"
REPO_URL="buic-scm:IIC_SW_Tools/git-repo"

# Default values
BASE_CHANGED=${BASE_CHANGED}    # Keeps record of base manifest changes to avoid overriding
CAS_PROJECT=$(echo "${GERRIT_PROJECT}" | rev | cut -d/ -f1 | rev)
RET_MAKE=0
RET_MAKE_IMAGE=0
UNTRACKED_FILES="0"
PACKAGES=

# Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    [ ${RET_MAKE} -ne 0 ] && RET_MAKE_IMAGE=$RET_MAKE
    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_NAME=${BASELINE_NAME}"         | tee "${PROPERTIES_FILE}"
    echo "BUILD_FILES_URL=${WORKSPACE}"           | tee -a "${PROPERTIES_FILE}"
    echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a "${PROPERTIES_FILE}"
    echo "RET_MAKE=${RET_MAKE}"                   | tee -a "${PROPERTIES_FILE}"
    echo "RET_MAKE_IMAGE=${RET_MAKE_IMAGE}"       | tee -a "${PROPERTIES_FILE}"
    echo "UNTRACKED_FILES=${UNTRACKED_FILES:-0}"     | tee -a "${PROPERTIES_FILE}"
    echo "PACKAGES=${PACKAGES[@]}"                | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename $0) [${RET_MAKE}|${RET_MAKE_IMAGE}]: $(date)"
}

trap on_exit EXIT

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "BASE_VERSION:         ${BASE_VERSION}"
echo "BASELINE_NAME:        ${BASELINE_NAME}"
echo "BUILD_CLOBBER         ${BUILD_CLOBBER}"
echo "CAS_PROJECT           ${CAS_PROJECT}"
echo "CAS_TARGET_HW:        ${CAS_TARGET_HW}"
echo "DEPENDS_ON:           ${DEPENDS_ON}"
echo "GERRIT_PROJECT:       ${GERRIT_PROJECT}"
echo "GERRIT_BRANCH:        ${GERRIT_BRANCH}"
echo "GERRIT_REFSPEC:       ${GERRIT_REFSPEC}"
echo "FRAMEWORK_ONLY:       ${FRAMEWORK_ONLY}"
echo "PROJECT:              ${PROJECT}"
echo "REPO_DOWNLOAD_TYPE:   ${REPO_DOWNLOAD_TYPE}"
echo "REPO_BRANCH           ${REPO_BRANCH}"
echo "WORKSPACE:            ${WORKSPACE}"
echo ""
echo "RELEASE_DIR:          ${RELEASE_DIR}"
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo


header1 "BUILD AREA"
pushd ${WORKSPACE} >/dev/null

MANIFEST_BRANCH=$(get_manifest_branch ${PROJECT} ${BASE_VERSION} ${CAS_TARGET_HW})

if [[ -n "${WORKSPACE}" ]]; then
    echo "Deleting previous contents"
    ERASE=('logs' '*.xml' '*.properties' '*.txt' '.build' '*.gz')
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf "${WORKSPACE}/${FILE}"

        # Verify artifacts got removed
        ls "${WORKSPACE}/${FILE}" 2>/dev/null
    done
fi

# If .repo is present this is not the first time we initialize the project
[[ -d "${MANIFESTS_DIR}" ]] || FIRST_SYNC="x"

header1 "New Repository for ${MANIFEST_BRANCH} will be created"
if [[ -d "${MANIFESTS_DIR}" ]]; then
    # This is not like the regular build. Changes to the manifest happen a lot so we need to
    # reset the areas even before a repo init can be applied.
    pushd ${MANIFESTS_DIR}
        echo "> git fetch"
        git fetch
    echo "git reset --hard origin/${MANIFEST_BRANCH}"
    git reset --hard origin/${MANIFEST_BRANCH}
    popd
fi

repo_init "${PROJECT}" "${MANIFEST_BRANCH}" all "${REPO_BRANCH}" "${REPO_URL}"

header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
PREVIOUS_BASELINE=$(get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE})
PREVIOUS_HOST_BASELINE=$(get_latest_remote_host_baseline "${BASE_VERSION}")
PREVIOUS_HOST_BASELINE_HASH=$(get_latest_remote_host_baseline "${BASE_VERSION}" hash)
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "PREVIOUS_HOST_BASELINE=${PREVIOUS_HOST_BASELINE}"

header2 "REPO SYNC"
echo "repo_sync soft ${FIRST_SYNC:+full}"
repo_sync soft ${FIRST_SYNC:+full}
RET_MAKE=$((RET_MAKE + $?))
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to initialize project"

# Once we have an stable repo directory we can modify the base if necessary
if [ "${CAS_PROJECT}" == "manifest" ]; then
        header2 "Modifying manifest base"
        echo "> modify_base ${MANIFESTS_DIR} ${GERRIT_CHANGE_NUMBER} ${GERRIT_PROJECT}"
        modify_base "${MANIFESTS_DIR}" "${GERRIT_CHANGE_NUMBER}" "${GERRIT_PROJECT}"
        RET_MAKE=$((RET_MAKE + $?))

        echo "> repo_sync"; repo_sync
        RET_MAKE=$((RET_MAKE + $?))

        # If the manifest has changed, there are some cases in which they remove packages
        # So we need to force bootstrap to avoid cleaning empty paths
        FORCE_BOOTSTRAP="true"
fi  # end "${CAS_PROJECT}" == "manifest"
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to initialize project"

if [[ -n "${DEPENDS_ON}" ]]; then
    header2 "Check dependencies affecting manifest"
    IFS=',' read -ra DEPENDENCIES <<< "${DEPENDS_ON}"
    # Sort dependencies, we need otp/manifest to be applied before otp-hal or otp-framework
    DEPENDENCIES=($(for d in "${DEPENDENCIES[@]}"; do echo $d; done | sort -r))
    for dependency in "${DEPENDENCIES[@]}"; do
        dependency_project=$(echo "${dependency}" | cut -d':' -f1)
        dependency_change=$(echo "${dependency}" | cut -d':' -f2)
        repo_download_type=$(echo "${dependency}" | cut -d':' -f3)
        dependency_branch=$(echo "${dependency}" | cut -d':' -f4)

        if [[ "${dependency_project}" =~ .*otp(-host)?/manifest.* ]]; then
            header2 "Modifying manifest base for ${dependency_project}"
            if [[ -z "${BASE_CHANGED}" ]]; then
                # Main manifest needs 'git-pull'
                echo "> modify_base ${MANIFESTS_DIR} ${dependency_change} ${dependency_project} ${FRAMEWORK_COMPILATION_ENABLED}"
                modify_base ${MANIFESTS_DIR} ${dependency_change} ${dependency_project} ${FRAMEWORK_COMPILATION_ENABLED}
                RET_MAKE=$((RET_MAKE + $?))
            else
                echo "Base already patched, skipping cherry-pick for ${dependency_change}"
                continue
            fi
        fi

        # If the manifest has changed, there are some cases in which they remove packages
        # So we need to force bootstrap to avoid cleaning empty paths
        FORCE_BOOTSTRAP="true"

        echo "> repo_sync soft ${FIRST_SYNC:+full}"
        repo_sync "soft" "${FIRST_SYNC:+full}"
        RET_MAKE=$((RET_MAKE + $?))
    done
fi

[[ ${RET_MAKE} -ne 0 ]] && bail "unable to initialize project"

if [[ -d "${RELEASE_DIR}/.git" ]]; then
    header2 "CLOBBER WORK AREA"
    # Get the release name from the release area, FETCH_HEAD should look like:
    # 24719 branch 'otp-1.17.1.0' of buic-scm:p1/project/otp/release-generic
    RELEASE_BASELINE=$(cat "${RELEASE_DIR}/.git/FETCH_HEAD" | cut -d"'" -f2)
    RELEASE_BASELINE_HASH=$(cat "${RELEASE_DIR}/.git/FETCH_HEAD" | cut -f1)
    echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
    echo "RELEASE_BASELINE=${RELEASE_BASELINE}"

    header3 "Cleaning/Clobber the system"
    if [ "x${PREVIOUS_HOST_BASELINE_HASH}" != "x${RELEASE_BASELINE_HASH}" ]; then
        echo "Outdated release version found: ${PREVIOUS_BASELINE}"
        rm -rf "${RELEASE_DIR}"
        FORCE_BOOTSTRAP="yes"
    else
        echo "Release area ${RELEASE_BASELINE} is up to date"
    fi

    # If the manifest has changed, there are some cases in which they remove packages
    # So we need to force bootstrap to avoid cleaning empty paths
    if [ -n "${FORCE_BOOTSTRAP}" ]; then
        header2 "Forced bootstrap found, manifest has changed or release is missing"
        make_bootstrap ${CAS_TARGET_HW} ${PROD_STR}
    fi
fi

header2 "Check for UNTRACKED_FILES before the compilation"
clean_repo_workspaces

header2 "Clean/Clobber/Purge packages"
if [[ "${BUILD_CLOBBER}" == "true" ]]; then
    # A clobber might be enough but then we wouldn't know about untracked files
    # TODO: WE could speed thing up by creating a release/.git repository instead of fetching the latest release
    # TODO: However we'd need to leave the release area to an stable point at the end be deleting it.

    make_clobber ${CAS_TARGET_HW} ${PROD_STR}
    RET_MAKE=$((RET_MAKE + $?))
else
    header2 "Reestablish release to the previous known stable state"
    make_clean ${CAS_TARGET_HW} ${PROD_STR}
    RET_MAKE=$((RET_MAKE + $?))

    # Reset UNTRACKED_FILES state
    UNTRACKED_FILES="0"
fi

if [[ -n "${DEPENDS_ON}" ]]; then
    header2 "Download package dependencies"
    IFS=',' read -ra DEPENDENCIES <<< "${DEPENDS_ON}"
    for dependency in "${DEPENDENCIES[@]}"; do
        dependency_project=$(echo "${dependency}" | cut -d':' -f1)
        dependency_change=$(echo "${dependency}" | cut -d':' -f2)
        repo_download_type=$(echo "${dependency}" | cut -d':' -f3)
        dependency_branch=$(echo "${dependency}" | cut -d':' -f4)

        if [[ "${dependency_project}" =~ "manifest" ]]; then
            # Since manifest projects cannot be downloaded but cherry-picked
            # we'll just skip then for the meantime
            echo "Build dependency already pathed: ${dependency_project}"
            continue
        fi

        # Apply the code patch, then calculate the actual compilation targets
        echo "> repo_download ${dependency_project} ${dependency_change} ${repo_download_type} ${dependency_branch}"
        repo_download "${dependency_project}" "${dependency_change}" "${repo_download_type}" "${dependency_branch}"
        RET_MAKE=$((RET_MAKE + $?))

        # Uninstall is unnecessary on BUILD_CLOBBER
        if [ "${BUILD_CLOBBER}" == "false" ]; then
            # Get the last part of the string, e.g.:  p1/project/vivace/specs
            project=$(basename "${dependency_project}")
            echo "> translate_targets ${WORKSPACE} ${project} ${CAS_TARGET_HW} ${FRAMEWORK_ONLY} ${GERRIT_BRANCH}"
            project=$(translate_targets ${WORKSPACE} ${project} ${CAS_TARGET_HW} ${FRAMEWORK_ONLY} ${GERRIT_BRANCH})

            if [[ -n "${project}" ]]; then
                project=(${project})
                echo "Checking for [${project[@]}] ..."
                for meta_project in "${project[@]}"; do
                    header2 "${meta_project}"
                    make ${meta_project}-clobber ${PROD_STR} && make ${meta_project}-uninstall ${PROD_STR}
                    RET_MAKE=$((RET_MAKE + $?))
                done
            else
                echo "No rule to uninstall $(basename "${dependency_project}")"
            fi
        fi # BUILD_CLOBBER
    done # for dependency
    [[ ${RET_MAKE} -ne 0 ]] && bail "unable to Download package dependencies"
fi # DEPENDS_ON

header2 "APPLY MAIN PATCH"
if [[ "${CAS_PROJECT}" != "manifest" ]]; then
    echo "> repo_download ${GERRIT_PROJECT} ${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER} ${REPO_DOWNLOAD_TYPE} ${GERRIT_BRANCH} ${DELAY_SYNC}"
    repo_download "${GERRIT_PROJECT}" "${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}" "${REPO_DOWNLOAD_TYPE}" "${GERRIT_BRANCH}" "${DELAY_SYNC}"
    RET_MAKE=$((RET_MAKE + $?))
else
    echo "Manifest changes for '${GERRIT_PROJECT}' do not require download but a pull/sed command"
fi
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to repo_download "

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log ${WORKSPACE} ${PREVIOUS_BASELINE}

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml
RET_MAKE=$((RET_MAKE + $?))
[ ${RET_MAKE} -ne 0 ] && bail "unable to get a manifest file"

header2 "Bootstrap the system"
make_bootstrap ${CAS_TARGET_HW} ${PROD_STR}
RET_MAKE=$((RET_MAKE + $?))
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to bootstrap the project"


if [ "${BUILD_CLOBBER}" == "false" ]; then

    header2 "Translate project into buildable targets"
    echo "> translate_targets ${WORKSPACE} ${CAS_PROJECT} ${CAS_TARGET_HW} ${FRAMEWORK_ONLY} ${GERRIT_BRANCH}"
    CAS_PROJECT=$(translate_targets "${WORKSPACE}" "${CAS_PROJECT}" "${CAS_TARGET_HW}" "${FRAMEWORK_ONLY}" "${GERRIT_BRANCH}")
    echo "CAS_PROJECT=${CAS_PROJECT[*]}"

    for project in ${CAS_PROJECT}; do
        echo "make ${project}-clobber ${PROD_STR} && make ${project}-uninstall ${PROD_STR}"
        make "${project}-clobber" ${PROD_STR} && make "${project}-uninstall" ${PROD_STR}
    done

    header2 "MAKE pull and compile latest"
    for project in ${CAS_PROJECT}; do
        header2 "Building ${project}-host"
        echo "make ${project}-host ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW} V=1"
        make "${project}-host" ${PROD_STR} "CAS_TARGET_HW=${CAS_TARGET_HW}" V=1
        RET_MAKE=$((RET_MAKE + $?))

        header2 "Building ${project}-host dependant packages"
        echo "make ${project}-host-deps ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
        make "${project}-host-deps" ${PROD_STR} "CAS_TARGET_HW=${CAS_TARGET_HW}"
    done
else
    header2 "Current revisions"
    current_revisions

    header2 "Compile whole platform"
    echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make ${PROD_STR} "CAS_TARGET_HW=${CAS_TARGET_HW}"
    RET_MAKE=$((RET_MAKE + $?))
fi
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to commit results due to 'make'"

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}"

header2 "MAKE"
echo "make"
make ${PROD_STR}
RET_MAKE_IMAGE=$((RET_MAKE_IMAGE + $?))

[[ ${RET_MAKE_IMAGE} -ne 0 ]] && bail "unable to commit results due to 'make image'"

header2 "Check untracked files"
UNTRACKED_SCOPE=$(calculate_untracked_scope "${BUILD_CLOBBER}" "${GERRIT_PROJECT}" "${DEPENDS_ON}")
echo "> repo_status ${UNTRACKED_SCOPE}"
UNTRACKED_FILES=$(repo_status "${UNTRACKED_SCOPE}")
RET_MAKE_IMAGE=$((RET_MAKE_IMAGE + $?))
[[ -z "${UNTRACKED_FILES}" ]] && UNTRACKED_FILES="0"
echo "UNTRACKED_FILES=${UNTRACKED_FILES}"
# END: Check untracked files

[[ ${RET_MAKE} -ne 0 ]] && exit ${RET_MAKE}
[[ ${RET_MAKE_IMAGE} -ne 0 ]] && exit ${RET_MAKE_IMAGE}

header2 "SAVE versions"
OTP_VERSION=$(git --git-dir=${RELEASE_DIR}/.git log | grep -i otp- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1)
LAST_REL_DATE=$(git --git-dir=${MANIFESTS_DIR}/.git log origin/${PREVIOUS_BASELINE} -1 --format=%ad)
echo "OTP_VERSION=${OTP_VERSION}" | tee "${WORKSPACE}/otp_versions.txt"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "PREVIOUS_HOST_BASELINE=${PREVIOUS_HOST_BASELINE}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "PREV_REL_DATE=${LAST_REL_DATE}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "GERRIT_PROJECT=${GERRIT_PROJECT}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "GERRIT_CHANGE_NUMBER=${GERRIT_CHANGE_NUMBER}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "GERRIT_PATCHSET_NUMBER=${GERRIT_PATCHSET_NUMBER}" | tee -a "${WORKSPACE}/otp_versions.txt"
# ----------------------------------------------------------- #
