#!/bin/bash
#******************************************************************************
#*
#*   (c) 2017-2021 Continental Automotive Systems, Inc., all rights reserved
#*
#*   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
#*   Any reproduction of this material without written consent from
#*   Continental Automotive Systems, Inc. is strictly forbidden.
#*
#*   Filename: KWModem.sh
#*
#*   Description: Set of steps for KW's Analysis on OTP Generic Build.
#*                This Analysis covers all Conti Packages included in OTP Build
#*                This sequence is based on get a "clear" result analysis.
#*
# *****************************************************************************
echo "START: $(basename $0) $(date)"

function on_exit {
    echo "END: $(basename $0) [${RET_CODE}]: $(date)"
}
trap on_exit EXIT


if [[ "$#" -ne 6 ]]; then
    echo "Usage: "
    echo "$0  BUILD_FILES_URL KLOCWORK_PROJECT KLOCWORK_BUILD KLOCWORK_SERVER RELEASE_ID BASE_VERSION"
    exit 1
fi

# Command line arguments
export WORKSPACE=${1}
export KLOCWORK_PROJECT=${2}
export KLOCWORK_BUILD=${3}
export KLOCWORK_SERVER=${4}
export RELEASE_ID=${5}
export BASE_VERSION=${6}

echo "Importing ${WORKSPACE}/.launchers/linux/[common|klocwork].lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/klocwork.lib"

SEQUENTIAL="J=1"  # To avoid issues with parallelism we're sticking to a sequential build
KLOCWORK_BUILD=$(echo "${KLOCWORK_BUILD}" | tr '[:lower:]' '[:upper:]')
KLOCWORK_BUILDS_FILE="kwbuilds"
KLOCWORK_RESOURCES=$(realpath "${WORKSPACE}/.launchers/linux/klocwork" --relative-to="${PWD}")
# This location is a backup intended to later use by OTP consumers
KLOCWORK_KB_DIRECTORY="/u01/app/jenkins/documents/${RELEASE_ID}/${KLOCWORK_PROJECT}/${KLOCWORK_BUILD}"
KLOCWORK_LOG="${WORKSPACE}/kwtables/build.log"

# Build maintenance
KW_MAX_BUILDS=10
DRY_RUN="dry_run"


# Sanity checks
KW_LTOKEN=${KW_LTOKEN}  # KW_LTOKEN is created by kw_init
[ ! -f "$HOME/.klocwork/ltoken" ] && bail "There isn't klocwork ltoken file"
kw_init ${KLOCWORK_SERVER} ${KLOCWORK_PROJECT}
[ -z "${KW_LTOKEN}" ] && bail "KW_LTOKEN cannot be empty! did you auth?"

klocwork_server_version=$(get_kw_server_version)
[[ $(verify_klocwork_version "${klocwork_server_version}") =~ .+ ]] && bail "${BASH_REMATCH[0]}"
echo "Server reported version is ${klocwork_server_version}"

klocwork_version=$(get_kw_version "${klocwork_server_version}")
echo "Using Klocwork version ${klocwork_version}"
export PATH="${PATH}:/PROJ/oip/LinuxTools/SCC/Klocwork/${klocwork_version}/user64/bin"
export PATH="${PATH}:/PROJ/oip/LinuxTools/SCC/Klocwork/${klocwork_version}/build64/bin"

# Check for tools availability
kw_sanity_check || bail "Klocwork tools are not available"
# End Sanity checks

# Start execution
IFS=' ' read -ra PACKAGES <<< "$(kw_modules)"
echo
echo "################################################"
echo "  KLOCWORK_PROJECT=${KLOCWORK_PROJECT}"
echo "  KLOCWORK_BUILD=${KLOCWORK_BUILD}"
echo "  KLOCWORK_SERVER=${KLOCWORK_SERVER}"
echo "  KLOCWORK_SERVER_VERSION=${klocwork_server_version}"
echo "  PACKAGES=${PACKAGES[*]}"
echo "################################################"
echo

[[ -z "${PACKAGES}" ]] && bail "list package [PACKAGES] cannot be empty!"

header1 "List previous builds"
echo "> kwadmin --url https://${KLOCWORK_SERVER} list-builds ${KLOCWORK_PROJECT} | tee ${KLOCWORK_BUILDS_FILE}"
kwadmin --url "https://${KLOCWORK_SERVER}" list-builds "${KLOCWORK_PROJECT}" | tee "${KLOCWORK_BUILDS_FILE}"

# Check if the build is already present
echo "grep -e \"^${KLOCWORK_BUILD}$\" ${KLOCWORK_BUILDS_FILE}"
grep -e "^${KLOCWORK_BUILD}$" ${KLOCWORK_BUILDS_FILE}
[[ $? == 0 ]] && (echo "WARNING: Build ${KLOCWORK_BUILD} is already present on server"; exit 0)

header1 "Verifying package to be analyzed"
pushd "${WORKSPACE}"

    if [[ ! -d ".build" ]]; then
        header1 "Bootstrap the system"
        ssh -tt localhost "cd ${WORKSPACE} && make M=1 bootstrap CAS_TARGET_HW=${CAS_TARGET_HW}"
    fi

    header1 "Cleaning previous compilation"
    echo "make qcom-modem-clobber && make qcom-modem-uninstall"
    make qcom-modem-clobber && make qcom-modem-uninstall

    header1 "Checking for kwtables directory"
    if [[ -d  kwtables ]] && [[ "${BUILD_CLOBBER}" != "false" ]]; then
        echo "rm -rfv kwtables kw.trace kwinject.out ${KLOCWORK_BUILDS_FILE}"
        rm -rfv kwtables kw.trace kwinject.out ${KLOCWORK_BUILDS_FILE}
    else
        echo "No kwtables found"
    fi

    header1 "Generate Build Specification"
    IGNORE_FILES=$(get_kw_exclude_patterns_modem ${KLOCWORK_PROJECT})
    [ -n "${IGNORE_FILES}" ] && IGNORE_FILES="--ignore-files ${IGNORE_FILES}"

    echo "> kwinject ${IGNORE_FILES} -o buildspec.out make qcom-modem V=1"
    kwinject ${IGNORE_FILES} -o buildspec.out make qcom-modem V=1

    RET_CODE=$?
    if [ "${RET_CODE}" -gt 0 ]; then
        [ -f "${KLOCWORK_LOG}" ] && grep 'Exception' "${KLOCWORK_LOG}"
        echo "Build ended with errors, skipping INTEGRATION BUILD ANALYSIS"
        echo "ret_code=${RET_CODE}"
        exit ${RET_CODE}
    fi

    header1 "INTEGRATION BUILD ANALYSIS"
    STRICT=$(kwbuildproject --help | grep '\--strict' | awk {'print $1'})
    REPLACE_PATH="--replace-path ${WORKSPACE}=/workspace"
    TABLES="--tables-directory kwtables/"
    URL="--url https://${KLOCWORK_SERVER}/${KLOCWORK_PROJECT}"

    if [[ ! "${RELEASE_ID}" =~ otp-oss.* ]]; then
        header2 "Looking for OSS KB"
        # All non-oss projects need to import a KB for generic includes
        # FERMI projects have CAS_OTP_HARDWARE_TYPE which defines the purpose of the processor.
        CAS_OTP_HARDWARE_TYPE=$(
            source .build/env-buildsys-static
            source tools/build/scripts/misc/bootstrap
            platform_config=$(get_platform_configuration_file "${WORKSPACE}" "${CAS_TARGET_HW}")
            if [[ -n "$(type -t get_token)" ]] && [[ -n "${platform_config}" ]]; then
                get_token CAS_OTP_HARDWARE_TYPE "${platform_config}"
            fi
        )
        OSS_SEARCH_DIR_SUFFIX="${BASE_VERSION}"
        if [[ -n "${CAS_OTP_HARDWARE_TYPE}" ]]; then
            OSS_SEARCH_DIR_SUFFIX="${CAS_OTP_HARDWARE_TYPE}-${OSS_SEARCH_DIR_SUFFIX}"
        fi

        OSS_SEARCH_DIR="/u01/app/jenkins/documents/otp-oss-${OSS_SEARCH_DIR_SUFFIX}"
        if [[ -d "${OSS_SEARCH_DIR}" ]]; then
            LATEST_KB="$(find "${OSS_SEARCH_DIR}" -type f -name '*.kb' -printf '%T@ %p\n' | sort -n | tail -1 | cut -f2- -d' ')"
            if [[ -n "${LATEST_KB}" ]]; then
                cp -v "${LATEST_KB}" "${WORKSPACE}"
                USE_FBKB="--use-fbkb $(basename "${LATEST_KB}")"
            else
                echo "WARNING: No KB base found at ${OSS_SEARCH_DIR}"
            fi
        else
            echo "OSS_SEARCH_DIR not found at ${OSS_SEARCH_DIR}"
        fi
    fi

    header2 "Verifying connectivity"
    ping $(echo "${KLOCWORK_SERVER}" | cut -d: -f1) -c3 -W5
    [[ $? -ne 0 ]] && bail "Unable to reach KLOCWORK_SERVER=${KLOCWORK_SERVER}"

    # TODO: check for corresponding KW feature, e.g.: 'kwbuildproject2018' in case of KW18.3
    # TODO: that information can be retrieved from the kwadmin info command family

    header2 "Start analysis"
    echo "> kwbuildproject ${URL} --no-color --verbose ${STRICT} ${REPLACE_PATH} ${USE_FBKB} ${TABLES} buildspec.out"
    kwbuildproject ${URL} --no-color --verbose ${STRICT} ${REPLACE_PATH} ${USE_FBKB} ${TABLES} buildspec.out
    RET_CODE=$?
    echo "RET_CODE=${RET_CODE}"

    if [ ${RET_CODE} -ne 0 ]; then
        if [ -f "${KLOCWORK_LOG}" ]; then
            [ ${RET_CODE} -eq 1 ] && grep -i 'Error occurred during build' "${KLOCWORK_LOG}"
            [ ${RET_CODE} -gt 1 ] && grep 'Exception' "${KLOCWORK_LOG}"

            # Display parsing errors for not found headers
            [ ${RET_CODE} -gt 2 ] && grep 'Cannot' "${KLOCWORK_LOG}"

            # Copy klocwork logs
            mkdir -pv "${WORKSPACE}/klocwork"
            rsync -armv --include="*/" --include="*.log" --exclude="*" "${WORKSPACE}/kwtables/" "${WORKSPACE}/klocwork/"
        fi
        echo "Integration build analysis ended with errors, skipping Loading phase"
        exit ${RET_CODE}
    fi

    # Run Emenda_Parse_Error_Check
    emenda_parse_error_check "${klocwork_version}"

    header1 "Promote Knowledge base"
    if [[ -e "kwtables/clef/generated.kb" ]]; then
        mkdir -pv "${KLOCWORK_KB_DIRECTORY}"
        cp -v "kwtables/clef/generated.kb" "${KLOCWORK_KB_DIRECTORY}/${KLOCWORK_BUILD}.kb"

        # Promote the file to the build folders
        mkdir -pv "${WORKSPACE}/klocwork"
        cp -v "kwtables/clef/generated.kb" "${WORKSPACE}/klocwork/${KLOCWORK_BUILD}.kb"

        # Attach KB used in this build
        # NOTE: you might be tempted to use quotes around the expansion, please don't.
        for use_fbkb in ${USE_FBKB//--use-fbkb}; do
            mv -v "${use_fbkb}" "${WORKSPACE}/klocwork"

            echo ">kwadmin --verbose --url https://${KLOCWORK_SERVER} import-config ${KLOCWORK_PROJECT} klocwork/${use_fbkb}"
            kwadmin --verbose --url "https://${KLOCWORK_SERVER}" import-config "${KLOCWORK_PROJECT}" "klocwork/${use_fbkb}"
            RET_CODE=$((RET_CODE + $?))
            echo "RET_CODE=${RET_CODE}"
        done
    else
        echo "WARNING: generated.kb cannot be found"
    fi

    header1 "Load the klocwork tables"
    echo "kwadmin --url https://${KLOCWORK_SERVER} load --name ${KLOCWORK_BUILD} ${KLOCWORK_PROJECT} kwtables --force"
    kwadmin --verbose --url "https://${KLOCWORK_SERVER}" load --name "${KLOCWORK_BUILD}" "${KLOCWORK_PROJECT}" kwtables --force
    RET_CODE=$((RET_CODE + $?))
    echo "RET_CODE=${RET_CODE}"

    if [[ "${RET_CODE}" -gt 0 ]]; then
        header2 "Load of build analysis ended with errors"
        [ -f "${KLOCWORK_LOG}" ] && grep 'Exception' "${KLOCWORK_LOG}"

        header2 "Errors found in kwloaddb"
        if [[ -e kwtables/kwloaddb.log ]]; then
          cat kwtables/kwloaddb.log

          mkdir -pv "${WORKSPACE}/klocwork"
          cp -v "kwtables/kwloaddb.log" "${WORKSPACE}/klocwork/"
        fi
        exit ${RET_CODE}
    fi

    header1 "Delete extra builds [${KW_MAX_BUILDS} max]"
    kw_delete_max_builds ${KW_MAX_BUILDS}

popd    # popd ${WORKSPACE}

exit ${RET_CODE}
