#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: review_build.sh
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
export JOB_NAME=${2}
export PROJECT=${3}
export BASE_VERSION=${4}
export BASELINE_NAME=${5}
export CAS_TARGET_HW=${6}
export BUILD_CLOBBER=${7}
export GERRIT_PROJECT=${8}
export GERRIT_BRANCH=${9}
export GERRIT_CHANGE_NUMBER=${10}
export GERRIT_PATCHSET_NUMBER=${11}
export GERRIT_REFSPEC=${12}
export REPO_DOWNLOAD_TYPE=${13}
export FRAMEWORK_ONLY=${14}
# Depends-On was handled as optional here, making impossible to handle more
# optional parameters. key=value is now introduced from this point to allow
# empty values for Depends-On and further unlimited flags as OTP_TOOLCHAIN_VERSION=
export DEPENDS_ON=${15#DEPENDS_ON=} # Strip is needed to pass CSV only

# The build system takes variables from the environment
BUILD_OPTS=(${16//,/ })

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/review.lib"

if [[ "$#" -lt 13 ]] || [[ "$#" -gt 16 ]]; then
    bail "Illegal number of parameters: $#"
fi

## SCRIPT VARIABLES
# MANIFEST SOURCES
# These are the default locations used by the 3.y lines, however previous release lines used a
# different location that can only be checked after the first repo sync is executed for them.
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/manifests/platform-framework"
HAL_MANIFEST_DIR="${WORKSPACE}/manifests/platform-hal"
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
# PACKAGE SOURCES
MODEM_DIR="${WORKSPACE}/package/qualcomm/qcom-modem"
RELEASE_DIR="${WORKSPACE}/release"
RELEASE_HOST_DIR="${WORKSPACE}/release-host"
REPO_FETCH_TIMES_FILE="${WORKSPACE}/.repo/.repo_fetchtimes.json"
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
# FLOW CONTROL
LEGACY=''       # Indicates if it uses the BELL/WATSON structure
FIRST_SYNC=''

# Repo configuration
REPO_BRANCH="stable-conti"
REPO_URL="buic-scm:IIC_SW_Tools/git-repo"

# Default values
BASE_CHANGED=${BASE_CHANGED}    # Keeps record of base manifest changes to avoid overriding
STRUCTURE_DEPENDENCIES=${STRUCTURE_DEPENDENCIES}  # Save the status of the packages to be re-created after a sync
BUILD_RPM="false"
CAS_PROJECT=$(echo "${GERRIT_PROJECT}" | rev | cut -d/ -f1 | rev)
RET_MAKE=0
RET_MAKE_IMAGE=0
DELAY_SYNC="false"
UNTRACKED_FILES="0"
FRAMEWORK_COMPILATION_ENABLED="false"
PACKAGES=
fw_hal_target_hw_pattern=$(get_fw_hal_target_hw_pattern)

# Handle exit codes to always promote variables
function on_exit {
    local BUILD_EXIT_CODE=$?
    echo "Trapping on exit code: ${BUILD_EXIT_CODE}"

    # Summarize the build output to catch external signals sent to the script
    RET_MAKE=$((RET_MAKE + BUILD_EXIT_CODE))
    [[ ${RET_MAKE} -ne 0 ]] && RET_MAKE_IMAGE="${RET_MAKE}"

    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "BASELINE_NAME=${BASELINE_NAME}"                                 | tee "${PROPERTIES_FILE}"
    echo "BUILD_FILES_URL=${WORKSPACE}"                                   | tee -a "${PROPERTIES_FILE}"
    echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"                         | tee -a "${PROPERTIES_FILE}"
    echo "RET_MAKE=${RET_MAKE}"                                           | tee -a "${PROPERTIES_FILE}"
    echo "RET_MAKE_IMAGE=${RET_MAKE_IMAGE}"                               | tee -a "${PROPERTIES_FILE}"
    echo "UNTRACKED_FILES=${UNTRACKED_FILES:-0}"                          | tee -a "${PROPERTIES_FILE}"
    echo "FRAMEWORK_COMPILATION_ENABLED=${FRAMEWORK_COMPILATION_ENABLED}" | tee -a "${PROPERTIES_FILE}"
    echo "PACKAGES=${PACKAGES[*]}"                                        | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename $0) [${BUILD_EXIT_CODE}|${RET_MAKE}|${RET_MAKE_IMAGE}]: $(date)"
}

trap on_exit EXIT

# CHECK IF RPM LICENCES ARE REQUIRED
if [[ "${GERRIT_PROJECT}" =~ .*qualcomm/qcom-.*$ ]] || [[ "${BUILD_CLOBBER}" == "true" ]] ; then
    BUILD_RPM="true" # Fixed till we get licenses
fi

export BUILD_INFO=${BASELINE_NAME}  #Required for persistence verification

# Special conditions apply for toolchain builds
if [[ "${PROJECT}" =~ ^otp-toolchain ]]; then
    # No incremental builds are available for toolchain as changes going to any of its package
    # are build sequentially
    BUILD_CLOBBER="true"
else
    EFS_SHARED_DRIVE=$(get_efs_shared_drive "${CAS_TARGET_HW}" "${WORKSPACE}")
fi

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "BASE_VERSION:         ${BASE_VERSION}"
echo "BASELINE_NAME:        ${BASELINE_NAME}"
echo "BUILD_CLOBBER:        ${BUILD_CLOBBER}"
echo "BUILD_RPM:            ${BUILD_RPM}"
echo "BUILD_OPTS:           ${BUILD_OPTS[*]}"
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
echo "MODEM_DIR:            ${MODEM_DIR}"
echo ""
echo "Build modifiers:"
# Export modifiers if their values are not empty
for build_opt in ${BUILD_OPTS[*]}; do
  if [[ "${build_opt: -1}" != '=' ]]; then
    echo "export ${build_opt}"
    export "${build_opt}"
  fi
done
echo ""

header1 "BUILD AREA"
pushd "${WORKSPACE}" >/dev/null

MANIFEST_BRANCH=$(get_manifest_branch "${PROJECT}" "${BASE_VERSION}" "${CAS_TARGET_HW}")

# For image creation (Size)
IMG_SZ=$(get_image_size "${BASELINE_NAME}")         # make "image" creates only 2K images by default
MAKE_IMAGE_TARGET="image${IMG_SZ}"
local_manifests_dir=".repo/local_manifests"

if [[ -n "${WORKSPACE}" ]]; then
    echo "Deleting previous contents"
    ERASE=('logs' '*.xml' '*.properties' '*.txt' '.build' 'kw_report*' 'sdk*' '*.gz' 'tools/unittest/fs/host/*')
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        #Do not quote as that will break wildcards
        rm -rf ${WORKSPACE}/${FILE}

        # Verify artifacts got removed. Do not quote.
        ls ${WORKSPACE}/${FILE} 2>/dev/null
    done

    # Just in case something is really wrong with the build ares
    clean_broken_link "${local_manifests_dir}"
fi

# If .repo is present this is not the first time we initialize the project
[[ -d "${MANIFESTS_DIR}" ]] || FIRST_SYNC="x"

# START PROJECT INITIALIZATION
header1 "New Repository for ${MANIFEST_BRANCH} will be created"
if [[ -d "${MANIFESTS_DIR}" ]]; then
    # This is not like the regular build. Changes to the manifest happen a lot so we need to
    # reset the areas even before a repo init can be applied.
    pushd "${MANIFESTS_DIR}"
        echo "> git fetch"
        git fetch

        echo "git reset --hard origin/${MANIFEST_BRANCH}"
        git reset --hard "origin/${MANIFEST_BRANCH}"
        RET_MAKE=$((RET_MAKE + $?))
    popd

    [[ "${RET_MAKE}" -ne 0 ]] && bail "unable to initialize project"
fi

echo "> repo_init ${PROJECT} ${MANIFEST_BRANCH} all ${REPO_BRANCH} ${REPO_URL}"
repo_init "${PROJECT}" "${MANIFEST_BRANCH}" all "${REPO_BRANCH}" "${REPO_URL}"

# FW build leaves broken links:
clean_broken_link "${local_manifests_dir}"

header2 "GET PREVIOUS_BASELINE"
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
IS_FERMI=""
case "${CAS_TARGET_HW}" in
    "sa415m"|"sa515m"|"imx8-xl-gm"|"imx8")
         RELEASE_REMOTE="${RELEASE_REMOTE}-lfs"
         IS_FERMI="YES"
    ;;
esac
echo "get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE}"
PREVIOUS_BASELINE=$(get_latest_remote_baseline "${CAS_TARGET_HW}" "${PROJECT}" "${BASE_VERSION}" "${RELEASE_REMOTE}")
PREVIOUS_HOST_BASELINE=$(get_latest_remote_host_baseline "${BASE_VERSION}")
PREVIOUS_HOST_BASELINE_HASH=$(get_latest_remote_host_baseline "${BASE_VERSION}" hash)
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "PREVIOUS_HOST_BASELINE=${PREVIOUS_HOST_BASELINE}"

header2 "OBTAIN  PREVIOUS A35 AND A7 BASELINES"

touch calculated_baselines.txt
imx_releases_label="-" # let's pass the "-" content to the file,
nad_releases_label="-" # so we can consider it as an absense of a baseline
if ! [[ -z ${IS_FERMI} ]]; then
  DB_URL="http://qh00380vmx.qh.us.int.automotive-wan.com:8000/api/baselineplan/?"
  DB=$(curl -s "${DB_URL}baseline=${PREVIOUS_BASELINE}")
  if ! [[ ${DB} =~ line ]]; then
    echo "the database doesn't have that baseline entry: ${PREVIOUS_BASELINE} the baselines will not be calculated"
  else
    platform_label=$(echo "${DB}" | tr ',' '\n' | grep 'platform_label' | cut -d ":" -f2 | tr -d '"')
    echo "platform_label = ${platform_label}"
    DB=$(curl -s "${DB_URL}platform_label=${platform_label}&ordering=baseline")
    if ! [[ ${DB} =~ line ]]; then
      echo "the database doesn't have that platform label: ${platform_label}"
    else
      if [[ ${PREVIOUS_BASELINE} =~ imx8 ]]; then
        imx_releases_label=${PREVIOUS_BASELINE}
        baselines=$(echo "${DB}" | tr ',' '\n' | grep '\"baseline\"' | cut -d ":" -f2 | tr -d '"')
        x=1
        while [ $x -le 10 ]
        do
          releases_label=$(echo "${baselines[@]}" | sed "${x}p;d")
          x=$(( x + 1 ))
          if ! [[  ${releases_label} =~ imx8  ]]; then
            nad_releases_label=${releases_label}
            break
          fi
        done
        if [[ -z ${nad_releases_label} ]]; then
          echo "the database doesn't contain the NAD baseline entry!"
        fi
        else
          nad_releases_label=${PREVIOUS_BASELINE}
          imx_releases_label=$(echo "${DB}" | tr ',' '\n' | grep 'imx_releases_label' | cut -d ":" -f2 | tr -d '["]')
          x=1
          while [ $x -le 10 ]
          do
            releases_label=$(echo "${imx_releases_label[@]}" | sed "${x}p;d")
            x=$(( x + 1 ))
            if ! [[  ${releases_label} =~ eb  ]]; then
              imx_releases_label=${releases_label}
              break
            fi
          done
          if [[ -z ${imx_releases_label} ]]; then
          echo "the database doesn't contain the IMX baseline entry!"
          fi
        fi
    fi
  fi
else
  echo "It's not a Fermi project, ignore that line, the default behavior is that"
  echo "we will take the images for NAD and SoC from the latest succsefful available build"
  echo "that is applicalbe for Bell&&Watson projects, and for those lines which are not in the DB"
  echo "we cannot take any entries from there and thus we can only take the latest available image"
fi
echo "AUX_A7_VERSION=${nad_releases_label}" | tee "${WORKSPACE}/calculated_baselines.txt"
echo "AUX_IMX8_VERSION=${imx_releases_label}" | tee -a "${WORKSPACE}/calculated_baselines.txt"

header2 "REPO SYNC"
echo "> repo_sync ${FIRST_SYNC:+hard} ${FIRST_SYNC:+full}"
repo_sync ${FIRST_SYNC:+hard} ${FIRST_SYNC:+full}
RET_MAKE=$((RET_MAKE + $?))
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to initialize project"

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
        RET_MAKE=$((RET_MAKE + $?))
    fi

    header2 "Update remote references for sub-manifests"
    if [[ -d "${HAL_MANIFEST_DIR}" ]]; then
        echo ">> Checking for ${FRAMEWORK_MANIFEST_DIR} updates"
        git_update_remote ${FRAMEWORK_MANIFEST_DIR} || ( echo "${FRAMEWORK_MANIFEST_DIR} has been updated, repo_sync is needed"; repo_sync )
    else
        echo "Skipping FW manifest as it's not present"
    fi

    if [[ -d "${HAL_MANIFEST_DIR}" ]]; then
        echo ">> Checking for ${HAL_MANIFEST_DIR} updates"
        git_update_remote ${HAL_MANIFEST_DIR} || ( echo "${HAL_MANIFEST_DIR} has been updated, repo_sync is needed"; repo_sync )
        RET_MAKE=$((RET_MAKE + $?))
    else
        echo "Skipping HAL manifest update due to possible framework only compilation"
    fi
else
    [[ ! "${BASE_VERSION}" =~ 1.y ]] && echo "${CAS_TARGET_HW} is not a valid CAS_TARGET_HW. Consider to add it to the fw_hal_target_hw_pattern"
fi

# Sanity checkups
header2 "Fetched projects"
if [[ -f "${REPO_FETCH_TIMES_FILE}" ]]; then
    fetched_projects=($(grep ':' "${REPO_FETCH_TIMES_FILE}" | cut -d'"' -f2))
    print_array "${fetched_projects[@]}"
else
    bail "Unable to locate ${REPO_FETCH_TIMES_FILE}: required to enable framework-only compilation for review builds"
fi

if [[ "${FRAMEWORK_ONLY}" == "true" ]] && [[ "${BASE_VERSION}" =~ .*framework.* ]]; then
    # If GERRIT_PROJECT does not match with fetched projects, framework-only compilation makes no sense
    pattern="(^|\s)${GERRIT_PROJECT}($|\s)"
    if [[ "${fetched_projects[*]}" =~ ${pattern} ]] || [[ "${GERRIT_PROJECT}" =~ .*otp(-toolchain)?/manifest.* ]]; then
        FRAMEWORK_COMPILATION_ENABLED="true"
    else
        echo "FRAMEWORK_COMPILATION is disabled"
        exit ${RET_MAKE}
    fi
fi
# END PROJECT INITIALIZATION

# START: DEPENDENCY CHECKING FOR MANIFESTS
if [[ "${CAS_PROJECT}" == "manifest" ]]; then
    echo "CAS_PROJECT=${CAS_PROJECT}"
    if [[ "${GERRIT_PROJECT}" =~ .*otp(-toolchain)?/manifest.* ]]; then
        header2 "Modifying manifest base"
        echo "> modify_base ${MANIFESTS_DIR} ${GERRIT_CHANGE_NUMBER} ${GERRIT_PROJECT} ${FRAMEWORK_COMPILATION_ENABLED}"
        modify_base "${MANIFESTS_DIR}" "${GERRIT_CHANGE_NUMBER}" "${GERRIT_PROJECT}" "${FRAMEWORK_COMPILATION_ENABLED}"
        RET_MAKE=$((RET_MAKE + $?))

        # There are cases where two syncs are required, for now I can only thing off is checking if
        # the root manifest is affecting HAL or Middleware. For now we'll stick to double repo sync
        cycles=$([[ -z "${LEGACY}" ]] && echo 1 || echo 2)
        for (( i = 0; i < cycles; i++ )); do
            echo "> repo_sync"; repo_sync
            RET_MAKE=$((RET_MAKE + $?))
        done

        # If the manifest has changed, there are some cases in which they remove packages
        # So we need to force bootstrap to avoid cleaning empty paths
        FORCE_BOOTSTRAP="true"
    elif [[ "${GERRIT_PROJECT}" =~ otp(-hal|-framework)/manifest$ ]]; then
        # If there's a dependency with the base manifests containing the sub-manifest changes
        # as otp-framework of otp-hal implementations.
        if [[ "${DEPENDS_ON}" =~ .*otp(-toolchain)?/manifest.* ]]; then
            header2 "Dependency list include a change in the root manifest"
            IFS=',' read -ra DEPENDENCIES <<< "${DEPENDS_ON}"
            for dependency in "${DEPENDENCIES[@]}"; do
                dependency_project=$(echo "${dependency}" | cut -d':' -f1)
                dependency_change=$(echo "${dependency}" | cut -d':' -f2)
                if [[ "${dependency_project}" =~ .*otp(-toolchain)?/manifest.* ]]; then
                    # Main manifest needs cherry-pick
                    echo "modify_base ${MANIFESTS_DIR} ${dependency_change} ${dependency_project} ${FRAMEWORK_COMPILATION_ENABLED}"
                    modify_base ${MANIFESTS_DIR} ${dependency_change} ${dependency_project} ${FRAMEWORK_COMPILATION_ENABLED}
                    RET_MAKE=$((RET_MAKE + $?))
                fi
            done
            BASE_CHANGED="yes"
        fi

        # Prevent duplicated paths
        if [[ "${DEPENDS_ON}" =~ .*otp-hal/manifest.* ]] && [[ "${DEPENDS_ON}" =~ .*otp-framework/manifest.* ]]; then
            header2 "Dependency between HAL and FW found"
            DELAY_SYNC="true"
            [[ -z "${LEGACY}" ]] && REPO_DOWNLOAD_TYPE="checkout"
            [[ -n "${LEGACY}" ]] && backup_local_manifests
        elif [[ "${GERRIT_PROJECT}" =~ "hal" ]] && [[ "${DEPENDS_ON}" =~ .*otp-framework/manifest.* ]]; then
            header2 "Dependency from HAL to FW found"
            DELAY_SYNC="true"
            [[ -z "${LEGACY}" ]] && REPO_DOWNLOAD_TYPE="checkout"
            [[ -n "${LEGACY}" ]] && backup_local_manifests
        elif [[ "${GERRIT_PROJECT}" =~ "framework" ]] && [[ "${DEPENDS_ON}" =~ .*otp-hal/manifest.* ]]; then
            header2 "Dependency from FW to HAL found"
            DELAY_SYNC="true"
            [[ -z "${LEGACY}" ]] && REPO_DOWNLOAD_TYPE="checkout"
            [[ -n "${LEGACY}" ]] && backup_local_manifests
        else
            # All projects supporting <include-project> require a checkout instead of cherry-pick
            [[ -z "${LEGACY}" ]] && REPO_DOWNLOAD_TYPE="checkout"
        fi

        # checkout is mandatory in on legacy modes as cherry-pick would generate a new hash every
        # time and since the repos from .repo/remote_manifests and path= are now connected we need
        # consistency between them. Having only the remote as connection point we'll go for the
        # checkout.
        header2 "Modifying sub manifest"
        echo "> repo_download ${GERRIT_PROJECT} ${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER} ${REPO_DOWNLOAD_TYPE} ${GERRIT_BRANCH} ${DELAY_SYNC}"
        repo_download "${GERRIT_PROJECT}" "${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}" "${REPO_DOWNLOAD_TYPE}" "${GERRIT_BRANCH}" "${DELAY_SYNC}"
        RET_MAKE=$((RET_MAKE + $?))

        # Save the dependency to have the project available in the future
        echo "Add STRUCTURE_DEPENDENCIES=${GERRIT_PROJECT}:${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}:${REPO_DOWNLOAD_TYPE}:${GERRIT_BRANCH}"
        STRUCTURE_DEPENDENCIES="${GERRIT_PROJECT}:${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}:${REPO_DOWNLOAD_TYPE}:${GERRIT_BRANCH}"
    fi

    # Sync at this moment if the DELAY_SYNC is not set as "sync now!" with no further dependencies
    if [[ "x${DELAY_SYNC}" == x"false" ]]; then
        # It's safe to sync if there are no more changes affecting the manifests
        if [[ -z "${DEPENDS_ON}" ]] || [[ ! "${DEPENDS_ON}" =~ otp-(hal|framework)/manifest ]]; then
            echo "> repo_sync soft"
            repo_sync "soft"
            RET_MAKE=$((RET_MAKE + $?))

            echo "> Recalculate the fetched projects"
            fetched_projects=($(grep ':' "${REPO_FETCH_TIMES_FILE}" | cut -d'"' -f2))
        else
            echo "Further processing is required in sub-manifest to sync: ignoring DELAY_SYNC"
        fi
    else
        # In case there's a dependency between hal and fw we need to delay the sync as there could
        # be a conflict with duplicated packages.
        echo "> Delaying sync after further manifest modifications"
    fi

fi  # end "${CAS_PROJECT}" == "manifest"
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to initialize project"

if [[ -n "${DEPENDS_ON}" ]]; then
    header2 "Check dependencies affecting manifest"
    IFS=',' read -ra DEPENDENCIES <<< "${DEPENDS_ON}"
    # Sort dependencies, we need otp/manifest to be applied before otp-hal or otp-framework
    DEPENDENCIES=($(for d in "${DEPENDENCIES[@]}"; do echo $d; done | sort -r))
    for dependency in "${DEPENDENCIES[@]}"; do
        echo "dependency=${dependency}"
        dependency_project=$(echo "${dependency}" | cut -d':' -f1)
        dependency_change=$(echo "${dependency}" | cut -d':' -f2)
        repo_download_type=$(echo "${dependency}" | cut -d':' -f3)
        dependency_branch=$(echo "${dependency}" | cut -d':' -f4)

        if [[ "${dependency_project}" =~ .*otp(-toolchain)?/manifest.* ]]; then
            header2 "Modifying manifest base for ${dependency_project}"
            if [[ -z "${BASE_CHANGED}" ]]; then
                # Main manifest needs 'git-pull'
                echo "> modify_base ${MANIFESTS_DIR} ${dependency_change} ${dependency_project} ${FRAMEWORK_COMPILATION_ENABLED}"
                modify_base ${MANIFESTS_DIR} ${dependency_change} ${dependency_project} ${FRAMEWORK_COMPILATION_ENABLED}
                RET_MAKE=$((RET_MAKE + $?))

                # There are cases where two syncs are required, for now I can only thing on checking if the root manifest
                # is affecting HAL or Middleware. For now we'll stick to double repo sync
                cycles=$([[ -z "${LEGACY}" ]] && echo 1 || echo 2)
                for (( i = 0; i < cycles; i++ )); do
                    echo "> repo_sync"; repo_sync
                    RET_MAKE=$((RET_MAKE + $?))
                done
            else
                echo "Base already patched, skipping cherry-pick for ${dependency_change}"
                continue
            fi
        elif [[ "${dependency_project}" =~ otp(-hal|-framework)/manifest$ ]]; then
            # Local manifest can be updated via repo download command
            pattern="(^|\s)${dependency_project}($|\s)"
            if [[ "${fetched_projects[*]}" =~ ${pattern} ]]; then

                # checkout is mandatory as cherry-pick would generate a new hash every time and since the
                # repos from .repo/remote_manifests and path= are now connected we need consistency
                # between them. Having only the remote as connection point we'll go for the checkout
                repo_download_type="checkout"

                # Prevent duplicated paths
                # checkout is mandatory as cherry-pick would generate a new hash every time and since the
                # repos from .repo/remote_manifests and path= are now connected we need consistency
                # between them. Having only the remote as connection point we'll go for the checkout
                if [[ "${DEPENDS_ON}" =~ .*otp-hal/manifest.* ]] && [[ "${DEPENDS_ON}" =~ .*otp-framework/manifest.* ]]; then
                    header2 "Dependency between HAL and FW found"
                    REPO_DOWNLOAD_TYPE="checkout"
                elif [[ "${GERRIT_PROJECT}" =~ "hal" ]] && [[ "${DEPENDS_ON}" =~ .*otp-framework/manifest.* ]]; then
                    header2 "Dependency from HAL to FW found"
                    REPO_DOWNLOAD_TYPE="checkout"
                elif [[ "${GERRIT_PROJECT}" =~ "framework" ]] && [[ "${DEPENDS_ON}" =~ .*otp-hal/manifest.* ]]; then
                    header2 "Dependency from FW to HAL found"
                    REPO_DOWNLOAD_TYPE="checkout"
                fi

                # The value set to 'true' forces the cycle to sync at the end of the loop
                DELAY_SYNC="true"

                echo "Applying manifest dependency for '${dependency_project}'"
                echo "> repo_download ${dependency_project} ${dependency_change} ${repo_download_type} ${dependency_branch} ${DELAY_SYNC}"
                repo_download "${dependency_project}" "${dependency_change}" "${repo_download_type}" "${dependency_branch}" "${DELAY_SYNC}"
                RET_MAKE=$((RET_MAKE + $?))

                # Save the dependency to have the project available in the future
                echo "Add STRUCTURE_DEPENDENCIES=${dependency_project}:${dependency_change}:${repo_download_type}:${dependency_branch}"
                STRUCTURE_DEPENDENCIES="${dependency_project}:${dependency_change}:${repo_download_type}:${dependency_branch},${STRUCTURE_DEPENDENCIES}"
            else
                echo "Dependency of project ${dependency_project} not downloaded as is not from a fetched package"
            fi
        else
            echo "Dependency not related to manifest"
        fi

        # If the manifest has changed, there are some cases in which they remove packages
        # So we need to force bootstrap to avoid cleaning empty paths.
        FORCE_BOOTSTRAP="true"
    done # end for dependency in DEPENDENCIES

    # We check to a 'true' value since this is the last point where changes affecting the manifest
    # can be synced.
    if [[ "x${DELAY_SYNC}" == x"true" ]] && [[ "${DEPENDS_ON}" =~ "manifest" ]]; then

        # Restore previous local_manifest structure
        [ -e .repo/local_manifests_bk ] && reestablish_local_manifests

        echo "> repo_sync soft ${FIRST_SYNC:+full}"
        repo_sync "soft" "${FIRST_SYNC:+full}"
        RET_MAKE=$((RET_MAKE + $?))

        echo "> Recalculate fetched_projects"
        fetched_projects=($(grep ':' "${REPO_FETCH_TIMES_FILE}" | cut -d'"' -f2))
    fi
fi  # end [ -n "${DEPENDS_ON}" ]
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to initialize project"
# END: DEPENDENCY CHECKING FOR MANIFESTS

if [[ -d "${RELEASE_DIR}/.git" ]]; then
    header2 "Check for release-host version"
    # Check if release-host is registered as a project
    RELEASE_HOST_PROJECT=$(repo list | grep release-host)
    if [[ -z "${RELEASE_HOST_PROJECT}" ]]; then
        # Get the released host build used in the current area, if it's outdated
        # remote the current release-host so the build system can fetch a new area
        RELEASE_HOST_BASELINE="NA"
        # At this moment only mdm9x28 has removed the release-host from the
        # manifest in all other cases we're still relaying on repo capabilities
        if [[ -e "${RELEASE_HOST_DIR}/.git/FETCH_HEAD" ]]; then
            # FETCH_HEAD should look like: 24719 branch 'otp-1.17.1.0' of
            # buic-scm:p1/project/otp/release-generic
            RELEASE_HOST_BASELINE=$(cat "${RELEASE_HOST_DIR}/.git/FETCH_HEAD" | cut -d"'" -f2)
            RELEASE_HOST_BASELINE_HASH=$(cat "${RELEASE_HOST_DIR}/.git/FETCH_HEAD" | cut -f1)
            echo "PREVIOUS_HOST_BASELINE=${PREVIOUS_HOST_BASELINE}"
            echo "RELEASE_HOST_BASELINE=${RELEASE_HOST_BASELINE}"

            if [[ "x${PREVIOUS_HOST_BASELINE_HASH}" != "x${RELEASE_HOST_BASELINE_HASH}" ]]; then
                echo "Outdated release host directory, deleting current otp-host"
                rm -rf "${RELEASE_HOST_DIR}"
            fi
        fi
    else
        echo "release-host is maintained by repo, no need to manually update"
    fi

    # Get the release name from the release area, FETCH_HEAD should look like:
    # 24719 branch 'otp-1.17.1.0' of buic-scm:p1/project/otp/release-generic
    RELEASE_BASELINE=$(cat "${RELEASE_DIR}/.git/FETCH_HEAD" | cut -d"'" -f2)
    echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
    echo "RELEASE_BASELINE=${RELEASE_BASELINE}"

    header3 "Cleaning/Clobber the system"
    if [[ "x${PREVIOUS_BASELINE}" != "x${RELEASE_BASELINE}" ]]; then
        echo "Outdated release version found: ${PREVIOUS_BASELINE}"
        rm -rf "${RELEASE_DIR}"
        FORCE_BOOTSTRAP="yes"
    else
        echo "Release area ${RELEASE_BASELINE} is up to date"
    fi

    # If the manifest has changed, there are some cases in which they remove packages
    # So we need to force bootstrap to avoid cleaning empty paths.
    # Except when the clobber has been explicitly required, on which case it'd be called by the clobber command
    if [[ -n "${FORCE_BOOTSTRAP}" ]] && [[ "${BUILD_CLOBBER}" != "true" ]]; then
        header2 "Forced bootstrap found, manifest has changed or release is missing"
        make_bootstrap "${CAS_TARGET_HW}"
    fi
fi

header2 "Check for UNTRACKED_FILES before the compilation"
clean_repo_workspaces

header2 "Clean/Clobber/Purge packages"
if [[ "${BUILD_CLOBBER}" == "true" ]]; then
    # A clobber might be enough but then we wouldn't know about untracked files
    # TODO: WE could speed thing up by creating a release/.git repository instead of fetching the latest release
    # TODO: However we'd need to leave the release area to an stable point at the end be deleting it.

    make_clobber "${CAS_TARGET_HW}"
    RET_MAKE=$((RET_MAKE + $?))
elif [[ "${BUILD_CLOBBER}" == "false" ]]; then
    header2 "Reestablish release to the previous known stable state"
    make_clean "${CAS_TARGET_HW}"
    RET_MAKE=$((RET_MAKE + $?))

    # Reset UNTRACKED_FILES state
    UNTRACKED_FILES="0"
elif [[ "${BUILD_CLOBBER}" == "skip" ]]; then
    echo "Skipping clobber phase"
fi

[[ ${RET_MAKE} -ne 0 ]] && bail "unable to Download structure dependencies"

if [[ -n "${STRUCTURE_DEPENDENCIES}" ]]; then
    header2 "Download structure dependencies"
    echo "STRUCTURE_DEPENDENCIES=${STRUCTURE_DEPENDENCIES}"
    IFS=',' read -ra DEPENDENCIES <<< "${STRUCTURE_DEPENDENCIES}"

    # Structure dependencies need to be executed in two steps
    # 1) repo_download to apply the patches in the 'path' and prepare for step 2 on which we'll
    #    need the SHA1 to be patched in the manifest.xml. It's really important that DELAY_SYNC
    #    is set to 'true' at this moment so they replacement in place can be delayed.
    header3 "Update manifest path"
    for dependency in "${DEPENDENCIES[@]}"; do
        [[ -z ${dependency} ]] && continue

        # Consider that repo_download_type might have been changed to 'checkout' in previous steps
        dependency_project=$(echo "${dependency}" | cut -d':' -f1)
        dependency_change=$(echo "${dependency}"  | cut -d':' -f2)
        repo_download_type=$(echo "${dependency}" | cut -d':' -f3)
        dependency_branch=$(echo "${dependency}"  | cut -d':' -f4)

        # Skip manifest as it cannot be downloaded through repo
        [[ "${dependency_project}" =~ .*otp(-toolchain)?/manifest.* ]] && continue

        # Prevent duplicated paths
        sync_status_file=$(mktemp /tmp/review_build.XXXXXXXXX)
        echo "> repo_download ${dependency_project} ${dependency_change} ${repo_download_type} ${dependency_branch} ${DELAY_SYNC}"
        repo_download "${dependency_project}" "${dependency_change}" "${repo_download_type}" "${dependency_branch}" "${DELAY_SYNC}" 2> ${sync_status_file}
        if [ $? -ne 0 ]; then
            echo "Problem while applying STRUCTURE_DEPENDENCIES at ${sync_status_file}, cleaning area"
            backup_local_manifests
            echo "> repo_download ${dependency_project} ${dependency_change} ${repo_download_type} ${dependency_branch} ${DELAY_SYNC}"
            repo_download "${dependency_project}" "${dependency_change}" "${repo_download_type}" "${dependency_branch}" "${DELAY_SYNC}"
        fi
        RET_MAKE=$((RET_MAKE + $?))
    done

    if [[ -z "${LEGACY}" ]]; then
        # 2) Now that we patched the 'path' properties of each manifest package we can proceed to
        #    replace the manifest in place.
        header3 "Modify manifest in place"
        DELAY_SYNC="false"
        for dependency in "${DEPENDENCIES[@]}"; do
            [[ -z ${dependency} ]] && continue

            dependency_project=$(echo "${dependency}" | cut -d':' -f1)
            dependency_change=$(echo "${dependency}" | cut -d':' -f2)

            # Skip manifest as it cannot be downloaded through repo
            [[ "${dependency_project}" =~ .*otp(-toolchain)?/manifest.* ]] && continue

            echo "> include_project_manifest ${dependency_project} ${dependency_change} ${DELAY_SYNC}"
            include_project_manifest "${dependency_project}" "${dependency_change}" "${DELAY_SYNC}"
            RET_MAKE=$((RET_MAKE + $?))
        done

        # Finally sync the code
        repo_sync "soft" ${FIRST_SYNC:+full}
        RET_MAKE=$((RET_MAKE + $?))

        echo "> Recalculate the fetched projects"
        fetched_projects=($(grep ':' "${REPO_FETCH_TIMES_FILE}" | cut -d'"' -f2))
    fi

    # Re-establish package structure
    [ -e .repo/local_manifests_bk ] && reestablish_local_manifests

    # Once we are done we're ready to modify the manifest
    [[ ${RET_MAKE} -ne 0 ]] && bail "unable to Download structure dependencies"
fi # STRUCTURE_DEPENDENCIES

header2 "Filtering dependencies"
if [[ -n "${DEPENDS_ON}" ]]; then
    IFS=',' read -ra DEPENDENCIES <<< "${DEPENDS_ON}"
    for dependency in "${DEPENDENCIES[@]}"; do
        dependency_project=$(echo "${dependency}" | cut -d':' -f1)
        dependency_change=$(echo "${dependency}" | cut -d':' -f2)
        pattern="(^|\s)${dependency_project}($|\s)"
        if [[ ! "${fetched_projects[*]}" =~ ${pattern} ]] && [[ ! "${dependency_project}" =~ .*otp(-toolchain)?/manifest.* ]]; then
            # If pattern is not found in the fetched projects proceed to replace the token with a comma
            DEPENDS_ON=$(echo "${DEPENDS_ON}" | sed -E "s@(^|,)${dependency}($|,)@,@g")
            echo "> Ignoring ${dependency_project} ${dependency_change}"
        fi
    done
    # At the end of the execution delete trailing commas
    DEPENDS_ON=$(echo "${DEPENDS_ON}" | sed -E "s@(^,|,$)@@g")
    IFS=',' read -ra DEPENDENCIES <<< "${DEPENDS_ON}"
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
            echo "Build dependency already patched: ${dependency_project}"
            continue
        elif [[ "${dependency_project}" =~ .*qcom-.* ]]; then
            BUILD_RPM="true" # Fixed till we get licenses
        fi

        # Apply the code patch, then calculate the actual compilation targets
        echo "> repo_download ${dependency_project} ${dependency_change} ${repo_download_type} ${dependency_branch} ${DELAY_SYNC}"
        repo_download "${dependency_project}" "${dependency_change}" "${repo_download_type}" "${dependency_branch}" "${DELAY_SYNC}"
        RET_MAKE=$((RET_MAKE + $?))

        # Uninstall is unnecessary on BUILD_CLOBBER
        if [[ "${BUILD_CLOBBER}" == "false" ]]; then
            # Get the last part of the string, e.g.:  p1/project/vivace/specs
            project=$(basename "${dependency_project}")
            echo "> translate_targets ${WORKSPACE} ${project} ${CAS_TARGET_HW} ${FRAMEWORK_ONLY} ${GERRIT_BRANCH}"
            project=$(translate_targets "${WORKSPACE}" "${project}" "${CAS_TARGET_HW}" "${FRAMEWORK_ONLY}" "${GERRIT_BRANCH}")

            if [[ -n "${project}" ]]; then
                project=(${project})
                echo "Checking for [${project[*]}] ..."
                for meta_project in "${project[@]}"; do
                    header2 "${meta_project}"
                    make "${meta_project}-clobber" && make "${meta_project}-uninstall"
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

if [[ "${CAS_TARGET_HW}" == "generic" ]]; then
    header2 "ENABLING RPM"
    enable_rpm "${WORKSPACE}"
fi

if [[ -d "${MODEM_DIR}" ]]; then
    header2 "GET MODEM VERSION VERSIONS"
    NAD_CAS_MODEM_REPO=$(git --git-dir="${MODEM_DIR}/.git" config --get remote.origin.url)
    echo "NAD_CAS_MODEM_REPO=${NAD_CAS_MODEM_REPO}"
    NAD_CAS_MODEM_BIN_REPO="${NAD_CAS_MODEM_REPO}-bin"
    echo "NAD_CAS_MODEM_BIN_REPO=${NAD_CAS_MODEM_BIN_REPO}"
    NAD_CAS_MODEM_EFS_BIN_REPO="${NAD_CAS_MODEM_REPO}-efs-bin"
    echo "NAD_CAS_MODEM_EFS_BIN_REPO=${NAD_CAS_MODEM_EFS_BIN_REPO}"


    header2 "COMPARE METABUILD_ID"
    QCOM_VERSION_FILE=$(get_qcom_version_file "${CAS_TARGET_HW}" "${MODEM_DIR}")
    QCOM_METABUILD_STRING=$(grep -i METABUILD_ID "${QCOM_VERSION_FILE}" | cut -d '"' -f2)
    METABUILD_ID=$(get_qcom_metabuild_id "${MODEM_DIR}")
    if [[ "${QCOM_METABUILD_STRING}" == "${METABUILD_ID}" ]]; then
        echo "QCOM_METABUILD_STRING=${QCOM_METABUILD_STRING}"
    else
        RET_MAKE=$((RET_MAKE + 1))
    fi

    [[ ${RET_MAKE} -ne 0 ]] && bail "${METABUILD_ID} DOES NOT MATCH WITH ${QCOM_METABUILD_STRING}"
fi

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log "${WORKSPACE}" "${PREVIOUS_BASELINE}"1
RET_MAKE=$((RET_MAKE + $?))
[ ${RET_MAKE} -ne 0 ] && bail "unable to generate_change_log"

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml
RET_MAKE=$((RET_MAKE + $?))
[ ${RET_MAKE} -ne 0 ] && bail "unable to get a manifest file"


# There's a chance that changes to the build system need to re-executed from the clobber command
# e.g.:  changes to the bootstrap or set_targets scripts
build_system_changed=$(is_build_system_changed "${PROJECT}" "${GERRIT_PROJECT}" "${DEPENDS_ON}")
if [[ "xyes" == x"${build_system_changed}" ]]; then
    header2 "Force clobber and bootstrap build system"
    make_clobber "${CAS_TARGET_HW}"
    RET_MAKE=$((RET_MAKE + $?))
else
    header2 "Bootstrap the system"
    make_bootstrap "${CAS_TARGET_HW}"
    RET_MAKE=$((RET_MAKE + $?))
    [[ ${RET_MAKE} -ne 0 ]] && bail "unable to bootstrap the project"
fi

header2 "Populate package list"
PACKAGES=$(get_package_list "${WORKSPACE}")
echo "PACKAGES=${PACKAGES}"

if [[ "${BUILD_CLOBBER}" == "false" ]]; then

    # If the build system was modified then the system is already clobbered and bootstrapped
    if [[ "xyes" != x"${build_system_changed}" ]]; then
        header2 "Uninstall conti packages"
        uninstall_group_packages "${WORKSPACE}" conti

        header2 "Uninstall opensource packages"
        uninstall_group_packages "${WORKSPACE}" "opensource" "linux"

        # Check if linux package exists and includes cert directory (only FERMI lines contains linux/certs)
        LINUX_DIR="${WORKSPACE}/package/opensource/linux"
        CERTS_DIR="${LINUX_DIR}/certs"
        SIGN_KEY_DIR="${CERTS_DIR}/conti"
        if [[ -d "${LINUX_DIR}" ]] && [[ -d "${CERTS_DIR}" ]]; then
            # Check if signing keys are present after linux clobbering. Perform bootstrap to generate keys again in case required
            if [[ -z "$(ls -A "${SIGN_KEY_DIR}")" ]]; then
                echo "Linux signing keys are not found. Bootstrap required"
                make_bootstrap "${CAS_TARGET_HW}"
            else
                echo "Linux signing keys are present"
            fi
        fi
    fi

    # If conti-fs was not built we won't have the correct timestamp
    # Every time we uninstall conti-fs the ld.so.conf is removed
    # ld.so.conf is needed by the linker to set the default search directory
    header2 "Make conti-fs"
    pattern="(^|\s)conti-fs($|\s)"
    if [[ ${PACKAGES} =~ ${pattern} ]]; then
        echo "make conti-fs CAS_TARGET_HW=${CAS_TARGET_HW}"
        make conti-fs "CAS_TARGET_HW=${CAS_TARGET_HW}"
        RET_MAKE=$((RET_MAKE + $?))
    else
        echo "Warning: package conti-fs is not present"
    fi

    header2 "Translate project into buildable targets"
    echo "> translate_targets ${WORKSPACE} ${CAS_PROJECT} ${CAS_TARGET_HW} ${FRAMEWORK_ONLY} ${GERRIT_BRANCH}"
    CAS_PROJECT=$(translate_targets "${WORKSPACE}" "${CAS_PROJECT}" "${CAS_TARGET_HW}" "${FRAMEWORK_ONLY}" "${GERRIT_BRANCH}")
    echo "CAS_PROJECT=${CAS_PROJECT[*]}"

    for project in ${CAS_PROJECT}; do
        echo "make ${project}-clobber && make ${project}-uninstall"
        make "${project}-clobber" && make "${project}-uninstall"
    done

    header2 "MAKE pull and compile latest"
    for project in ${CAS_PROJECT}; do
        header2 "Building ${project}"
        echo "make ${project} CAS_TARGET_HW=${CAS_TARGET_HW} V=1"
        make "${project}" "CAS_TARGET_HW=${CAS_TARGET_HW}" V=1
        RET_MAKE=$((RET_MAKE + $?))

        header2 "Building ${project} dependant packages"
        echo "make ${project}-deps CAS_TARGET_HW=${CAS_TARGET_HW}"
        make "${project}-deps" "CAS_TARGET_HW=${CAS_TARGET_HW}"
    done
else
    header2 "Current revisions"
    current_revisions

    header2 "Compile whole platform"
    echo "make CAS_TARGET_HW=${CAS_TARGET_HW}"
    make CAS_TARGET_HW="${CAS_TARGET_HW}"
    RET_MAKE=$((RET_MAKE + $?))
fi
[[ ${RET_MAKE} -ne 0 ]] && bail "unable to commit results due to 'make'"

# Interesting part
if [[ "${PROJECT}" =~ ^otp-toolchain ]]; then
    header2 "Make all"
    make CAS_TARGET_HW="${CAS_TARGET_HW}"
    RET_MAKE_IMAGE=$((RET_MAKE_IMAGE + $?))
    echo "RET_MAKE_IMAGE=${RET_MAKE_IMAGE}"
elif [[ "${BASE_VERSION}" =~ .*framework.* ]]; then
    header2 "Make sdk"
    make sdk CAS_TARGET_HW="${CAS_TARGET_HW}"
    RET_MAKE_IMAGE=$((RET_MAKE_IMAGE + $?))
    echo "RET_MAKE_IMAGE=${RET_MAKE_IMAGE}"
else
    # Start packaging steps
    header2 "Update BANNER"
    echo "> bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false"
    bash "${WORKSPACE}/.launchers/linux/build_update_banner.sh" ${WORKSPACE} ${BASELINE_NAME} DEVEL false
    RET_MAKE_IMAGE=$((RET_MAKE_IMAGE + $?))
    echo "RET_MAKE_IMAGE=${RET_MAKE_IMAGE}"

    header2 "MAKE ${MAKE_IMAGE_TARGET}"
    echo "make ${MAKE_IMAGE_TARGET} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make ${MAKE_IMAGE_TARGET} CAS_TARGET_HW=${CAS_TARGET_HW}
    RET_MAKE_IMAGE=$((RET_MAKE_IMAGE + $?))
    echo "RET_MAKE_IMAGE=${RET_MAKE_IMAGE}"

    # In some cases, when changes in the kernel are applied, multiple kernel
    # version will be detected and cause warning during compilation and run
    # time.
    header2 "check for multiple kernel presence"
    echo "check_multiple_kernel ${WORKSPACE} ${CAS_TARGET_HW}"
    check_multiple_kernel ${WORKSPACE} ${CAS_TARGET_HW}
    RET_MAKE_IMAGE=$((RET_MAKE_IMAGE + $?))
    echo "RET_MAKE_IMAGE=${RET_MAKE_IMAGE}"

    if [[ "${CAS_TARGET_HW}" =~ ${fw_hal_target_hw_pattern} ]]; then
        header2 "COPYING xQCN FILES TO THE RELEASE AREA"
        if [[ ! "${CAS_TARGET_HW}" =~ imx8 ]]; then
            if [[ -d "${EFS_SHARED_DRIVE}" ]]; then
                copy_xqcn_files "${RELEASE_DIR}" "${EFS_SHARED_DRIVE}" "${CAS_TARGET_HW}"
            else
                echo "xQCN directory is not available at: '${EFS_SHARED_DRIVE}'"
            fi
        else
            echo "copy_xqcn_files is not required for ${CAS_TARGET_HW} builds"
        fi
    fi
    # End packaging steps
fi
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
[[ -d "${RELEASE_DIR}" ]] && OTP_VERSION=$(git --git-dir="${RELEASE_DIR}/.git" log | grep -i otp- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1)
[[ -d "${RELEASE_HOST_DIR}" ]] && OTP_HOST_VERSION=$(git --git-dir="${RELEASE_HOST_DIR}/.git" log | grep -i otp- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1)
[[ -d "${MANIFESTS_DIR}" ]] && LAST_REL_DATE=$(git --git-dir="${MANIFESTS_DIR}/.git" log "origin/${PREVIOUS_BASELINE}" -1 --format=%ad)
echo "OTP_VERSION=${OTP_VERSION}" | tee "${WORKSPACE}/otp_versions.txt"
echo "OTP_HOST_VERSION=${OTP_HOST_VERSION}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "PREV_REL_DATE=${LAST_REL_DATE}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "GERRIT_PROJECT=${GERRIT_PROJECT}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "GERRIT_CHANGE_NUMBER=${GERRIT_CHANGE_NUMBER}" | tee -a "${WORKSPACE}/otp_versions.txt"
echo "GERRIT_PATCHSET_NUMBER=${GERRIT_PATCHSET_NUMBER}" | tee -a "${WORKSPACE}/otp_versions.txt"
# ----------------------------------------------------------- #
