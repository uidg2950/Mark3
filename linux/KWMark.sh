#!/bin/bash
#******************************************************************************
#*
#*   (c) 2023 Continental Automotive Systems, Inc., all rights reserved
#*
#*   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
#*   Any reproduction of this material without written consent from
#*   Continental Automotive Systems, Inc. is strictly forbidden.
#*
#*   Filename: KWMark.sh
#*
#*   Description: Set of steps for KW's Analysis on OTP Generic Build.
#*                This Analysis covers all Conti Packages included in OTP Build
#*                This sequence is based on get a "clear" result analysis.
#*
# *****************************************************************************
echo "START: $(basename ${0}) $(date)"

function on_exit {
    echo "END: $(basename $0) [${RET_CODE}]: $(date)"
}
trap on_exit EXIT


if [[ "$#" -ne 8 ]]; then
    echo "Usage: "
    echo "$0  BUILD_FILES_URL KLOCWORK_PROJECT KLOCWORK_BUILD KLOCWORK_SERVER RELEASE_ID PUSH_RESULTS CAS_TARGET_HW BASE_VERSION"
    exit 1
fi

# Command line arguments
export WORKSPACE=${1}
export KLOCWORK_PROJECT=${2}
export KLOCWORK_BUILD=${3}
export KLOCWORK_SERVER=${4}
export RELEASE_ID=${5}
export PUSH_RESULTS=${6}
export CAS_TARGET_HW=${7}
export BASE_VERSION=${8}
export BUILD_CLOBBER=${BUILD_CLOBBER}

# add retry mechanism CAT-8987
LOG_LOCATION="${WORKSPACE}/logs"
KW_ANALYSIS_RETRY_NR="30"
KW_ANALYSIS_RETRY_SLEEP="180"
KW_UPLOAD_RETRY_NR="10"
KW_UPLOAD_RETRY_SLEEP="300"
KW_IGNORE_ANALYSIS_ISSUES="false"
# keep default value for analysis retry sleep, if not set
[ "${KW_ANALYSIS_RETRY_SLEEP}" ] || KW_ANALYSIS_RETRY_SLEEP="300";
[ "${KW_ANALYSIS_RETRY_NR}" ] || KW_ANALYSIS_RETRY_NR="5";
[ "${KW_UPLOAD_RETRY_SLEEP}" ] || KW_UPLOAD_RETRY_SLEEP="300";
[ "${KW_UPLOAD_RETRY_NR}" ] || KW_UPLOAD_RETRY_NR="5";
# DO-3307: check if KW server is available
# 0: server available, 23: server not available
KW_SERVER_AVAILABLE=0
KW_SERVER_DOWN=23

echo "Importing ${WORKSPACE}/.launchers/linux/[common|klocwork].lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/klocwork.lib"
source "${WORKSPACE}/.launchers/linux/artifactory.lib"

# DO-3307: check if KW server is available
KwServerAvailable()
{
  local IFS_ORIG=$IFS
  # list of strings to regocnize as KW server non availability. Please add new ones devided by NEWLINES at the start of each line!!!
  local conFailureStringsArr=("An error occurred during login"
"Cannot connect to server"
"Failed to connect"
)
  # example call
  # ./kwcheck list-projects --url https://ia00090vmx.ia.ro.conti.de:8084 --prefix-filter drt15-imx8-le21
  header2 "check for KW server"
  my_command="kwcheck list-projects --url https://${KLOCWORK_SERVER} --prefix-filter $KLOCWORK_PROJECT"
  echo "$my_command"
  (time ($my_command 2>&1) 2>&1) > "$LOG_LOCATION/mylog_kwcheckserver.log"
  local localKwServerStatus=$KW_SERVER_AVAILABLE

  IFS=$'\n'
  readarray -t loglines < "$LOG_LOCATION/mylog_kwcheckserver.log"
  for line in ${loglines[@]};
  do
    echo "$line"
    for conFailureString in "${conFailureStringsArr[@]}";
    do
      if [[ "$line" == *"$conFailureString"* ]]
      then
        # fail builds for SCC build type, otherwise mark it as unstable!
        localKwServerStatus=$KW_SERVER_DOWN
        echo "WARNING: KW SERVER IS NOT AVAILABLE!!!"
        break
      fi
    done
    [ $localKwServerStatus -ne $KW_SERVER_AVAILABLE ] && break
  done
  IFS=$IFS_ORIG
  return $KW_SERVER_STATUS
}

# Defaults
[ -z "${PUSH_RESULTS}" ] && PUSH_RESULTS="false"

KLOCWORK_BUILD=$(echo "${KLOCWORK_BUILD}" | tr '[:lower:]' '[:upper:]')
KLOCWORK_BUILDS_FILE="kwbuilds"
KLOCWORK_RESOURCES=$(realpath "${WORKSPACE}/.launchers/linux/klocwork" --relative-to="${PWD}")
KLOCWORK_EXCLUDE_FILE="${KLOCWORK_RESOURCES}/KlocworkPatternExclusion_${RELEASE_ID}"
# This location is a backup intended to later use by OTP consumers
KLOCWORK_KB_DIRECTORY="/u01/app/jenkins/documents/${RELEASE_ID}/${KLOCWORK_PROJECT}/${KLOCWORK_BUILD}"
KLOCWORK_LOG="${WORKSPACE}/kwtables/build.log"

# Build maintenance
KW_MAX_BUILDS=10
JOBS_NUM=""     # Specify the maximum number of parallel compilation and issue detection processes.

echo "Fetch pattern exclusions: get_kw_exclude_patterns ${KLOCWORK_EXCLUDE_FILE}"
EXCLUDE_PATTERNS=$(get_kw_exclude_patterns "${KLOCWORK_EXCLUDE_FILE}")
echo "EXCLUDE_PATTERNS=${EXCLUDE_PATTERNS}"

# Sanity checks
KW_LTOKEN=${KW_LTOKEN}  # KW_LTOKEN is created by kw_init
[ ! -f "$HOME/.klocwork/ltoken" ] && bail "There isn't klocwork ltoken file"
kw_init "${KLOCWORK_SERVER}" "${KLOCWORK_PROJECT}"
[ -z "${KW_LTOKEN}" ] && bail "KW_LTOKEN cannot be empty! did you auth?"

klocwork_server_version=$(get_kw_server_version)
[[ $(verify_klocwork_version "${klocwork_server_version}") =~ .+ ]] && bail "${BASH_REMATCH[0]}"
echo "Server reported version is ${klocwork_server_version}"

klocwork_version=$(get_kw_version "${klocwork_server_version}")
echo "Using Klocwork version ${klocwork_version}"
export PATH="${PATH}:/PROJ/oip/LinuxTools/SCC/Klocwork/${klocwork_version}/user64/bin"
export PATH="${PATH}:/PROJ/oip/LinuxTools/SCC/Klocwork/${klocwork_version}/build64/bin"
export PATH="${PATH}:/PROJ/oip/LinuxTools/SCC/Klocwork/${klocwork_version}/python3"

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

# Dcheck if KW server is available
KwServerAvailable
KW_SERVER_STATUS=$?
[[ "$KW_SERVER_STATUS" != "$KW_SERVER_AVAILABLE" ]] && bail "klocwork server is down!"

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

    header1 "Remove modules without target"
    PCKGS_TMP=()  # Holds the final result
    PACKAGE_LIST_TARGET=($(get_package_list "${WORKSPACE}"))
    for package in "${PACKAGES[@]}"; do
        pattern="(^|\s)${package}($|\s)"
        if [[ "${PACKAGE_LIST_TARGET[*]}" =~ ${pattern} ]]; then
            echo "ADD: ${package}"
            PCKGS_TMP+=(${package})
        else
            echo "WARNING: No target for ${package}, check the module list"
        fi
    done
    PACKAGES=("${PCKGS_TMP[@]}")

    header2 "Uninstalling bundle packages"
    oss_regex="otp(-extap|-modemap|-modemap-sa515m(-le-2-1)?|-modemap-sa515m-thick)?-${BASE_VERSION}"
    if [[ "${RELEASE_ID}" =~ ${oss_regex} ]]; then
        echo "No bundle uninstall is needed, leave it to the package list"
    elif [[ "${RELEASE_ID}" =~ otp-oss-(mdm9x(28|50)|sa415m|sa515m(-thick|-le-2-1)).* ]]; then
        uninstall_group_packages "${WORKSPACE}" codeaurora
    elif [[ "${RELEASE_ID}" =~ otp-oss-(imx8).* ]]; then
        uninstall_group_packages "${WORKSPACE}" nxp
    else
        uninstall_group_packages "${WORKSPACE}" conti
    fi

    header1 "Cleaning previous compilation"
    if [[ "${RELEASE_ID}" =~ .*host.* ]]; then
        echo "make clean"
        make clean
    else
        for package in "${PACKAGES[@]}"; do
            echo "make ${package}-clobber && make ${package}-uninstall"
            make "${package}-clobber" && make "${package}-uninstall"
        done
    fi

    header1 "Checking for kwtables directory"
    if [[ -d kwtables ]] && [[ "${BUILD_CLOBBER}" != "false" ]]; then
        echo "rm -rfv kwtables kw.trace kwinject.out ${KLOCWORK_BUILDS_FILE}"
        rm -rfv kwtables kw.trace kwinject.out ${KLOCWORK_BUILDS_FILE}
    else
        echo "No kwtables found"
    fi

    header1 "Generate Build Specification"
    echo "> kwinject ${EXCLUDE_PATTERNS} -o buildspec.out make"
    eval kwinject "${EXCLUDE_PATTERNS}" -o buildspec.out make

    # Test patterns are being excluded, lte-test marked as an exception
    if [[ ! "${RELEASE_ID}" =~ otp-oss.* ]]; then
        for package in conti-nadif; do
            pattern="(^|\s)${package}($|\s)"
            if [[ "${PACKAGES[@]}" =~ ${pattern} ]]; then
                echo "> kwinject -o buildspec.out make ${package}"
                eval kwinject -o buildspec.out make "${package}"
            fi
        done
    fi

    RET_CODE=$?
    if [ "${RET_CODE}" -gt 0 ]; then
        [ -f "${KLOCWORK_LOG}" ] && grep 'Exception' "${KLOCWORK_LOG}"
        echo "Build ended with errors, skipping INTEGRATION BUILD ANALYSIS"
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
        # KW projects for sa515m & sa515m-thick where created adding 'sa515m' to 'modemap' in each case.
        # BASH_REMATCH built-in array variable to save the matches
        if [[ "${RELEASE_ID}" =~ sa515m ]];then
            CAS_OTP_HARDWARE_TYPE="${CAS_OTP_HARDWARE_TYPE}-${BASH_REMATCH[0]}"
        fi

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


        # Only non-generic targets need the HAL layer analysis
        if [[ "${CAS_TARGET_HW}" != "generic" ]]; then
            header2 "Looking for OSS-HAL KB"

            tokens=(${CAS_TARGET_HW//-/ })  # Convert str to list to iterate
            while [[ -n "${tokens[@]}" ]]; do
                probe=$(echo "${tokens[@]}" | tr ' ' -)

                OSS_SEARCH_DIR="/u01/app/jenkins/documents/otp-oss-${probe}-${BASE_VERSION}"
                if [[ -d "${OSS_SEARCH_DIR}" ]]; then
                    LATEST_KB="$(find "${OSS_SEARCH_DIR}" -type f -name '*.kb' -printf '%T@ %p\n' | sort -n | tail -1 | cut -f2- -d' ')"
                    if [[ -n "${LATEST_KB}" ]]; then
                        cp -v "${LATEST_KB}" "${WORKSPACE}"
                        USE_FBKB="${USE_FBKB} --use-fbkb $(basename ${LATEST_KB})"
                        break
                    fi
                else
                    echo "Skip non-existing OSS_SEARCH_DIR=${OSS_SEARCH_DIR}"
                fi

                # Remove last token
                unset 'tokens[${#tokens[@]}-1]'
            done

            if [[ -z "${LATEST_KB}" ]]; then
                echo "LATEST_KB not found at ${OSS_SEARCH_DIR}"
            fi
        fi
    else
        # This is an OSS build
        JOBS_NUM="--jobs-num 4"
    fi

    header2 "Verifying connectivity"
    ping $(echo "${KLOCWORK_SERVER}" | cut -d: -f1) -c3 -W5
    [[ $? -ne 0 ]] && bail "Unable to reach KLOCWORK_SERVER=${KLOCWORK_SERVER}"

    # TODO: check for corresponding KW feature, e.g.: 'kwbuildproject2018' in case of KW18.3
    # TODO: that information can be retrieved from the kwadmin info command family

    header2 "Start analysis"
    my_command="kwbuildproject ${URL} --no-color --verbose ${JOBS_NUM} ${STRICT} ${REPLACE_PATH} ${USE_FBKB} ${TABLES} buildspec.out"
    my_command_increment="kwbuildproject --incremental ${URL} --no-color --verbose ${JOBS_NUM} ${STRICT} ${REPLACE_PATH} ${USE_FBKB} ${TABLES} buildspec.out"
    echo "> $my_command"
    ($my_command)
    # for now stay with the PMT ticket solution... otherwise the incremental upload, uploads so less code...
    TMP_RET_CODE=$? #PMTJSD-69703
    echo "TMP_RET_CODE=${TMP_RET_CODE}"
    RET_CODE=0
    # emeda script expects some strings, which may not be present, if a retry is necessary, so set a retry variable here and use it later...
    BUILD_RETRY=false
    if [[ $RET_CODE -ne 0 ]] && [[ "$KW_IGNORE_ANALYSIS_ISSUES" == "false" ]]; then
        BUILD_RETRY=true
        STATUS_RETRY=$RET_CODE
        for i in $(seq "$KW_ANALYSIS_RETRY_NR");
        do
            echo "Failure detected on $KLOCWORK_PROJECT !!!"
            sleep $KW_ANALYSIS_RETRY_SLEEP
            echo "run $my_command_increment for the "$((i+1))" time"
            ($my_command_increment)
            STATUS_RETRY=$?
            if [ $STATUS_RETRY -eq 0 ] ; then
                echo "kwbuildproject repeated build succeeded. Keep going !"
                break
            fi
        done
        # for now:
        if [ $STATUS_RETRY -ne 0 ] ; then
            echo "Failure detected on $KLOCWORK_PROJECT, kwbuildproject status = $STATUS_RETRY, upload won't be done !"
        fi
        RET_CODE=$STATUS_RETRY
    fi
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
        echo "Integration build analysis ended with errors, warning disabled skipping Loading phase"
        exit ${RET_CODE}
    fi

    # Run Emenda_Parse_Error_Check only if there where no retries above. Otherwise needed strings to parse may be missing...
    if [ "$BUILD_RETRY" = false ]; then
        emenda_parse_error_check "${klocwork_version}"
    fi

    header1 "Promote Knowledge base"
    if [[ -e "kwtables/clef/generated.kb" ]]; then
        mkdir -pv "${KLOCWORK_KB_DIRECTORY}"
        cp -v "kwtables/clef/generated.kb" "${KLOCWORK_KB_DIRECTORY}/${KLOCWORK_BUILD}.kb"

        # Promote the file to the build folders
        mkdir -pv "${WORKSPACE}/klocwork"
        cp -v "kwtables/clef/generated.kb" "${WORKSPACE}/klocwork/${KLOCWORK_BUILD}.kb"


        # Before submitting new KW delete the previous ones
        header2 "Delete previous KB present on the server"
        echo "> kwadmin --verbose --url https://${KLOCWORK_SERVER} list-config-files ${KLOCWORK_PROJECT}"
        config_files=($(kwadmin --verbose --url "https://${KLOCWORK_SERVER}" list-config-files "${KLOCWORK_PROJECT}" | awk '{print $1}' | grep ^OTP))
        # Do not propagate this RET_CODE, deleting previous KW is not crucial.

        # Ideally we should filtering out the KB present in USE_FBKB so we don't upload the
        # configuration for every build, for now we'll stress the system.
        for config_file in "${config_files[@]}"; do
            echo ">kwadmin --verbose --url https://${KLOCWORK_SERVER} delete-config ${KLOCWORK_PROJECT} ${config_file}"
            kwadmin --verbose --url "https://${KLOCWORK_SERVER}" delete-config "${KLOCWORK_PROJECT}" "${config_file}"
            RET_CODE=$((RET_CODE + $?))
            echo "RET_CODE=${RET_CODE}"
        done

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

    header1 "Delete extra builds [${KW_MAX_BUILDS} max]"
    kw_delete_max_builds ${KW_MAX_BUILDS}

    header1 "Load the klocwork tables"
    my_command_load="""kwadmin --verbose --url "https://${KLOCWORK_SERVER}" load --name "${KLOCWORK_BUILD}" "${KLOCWORK_PROJECT}" kwtables --force"""
    my_command_del="""kwadmin --url "https://${KLOCWORK_SERVER}" delete-build "${KLOCWORK_PROJECT}" "${KLOCWORK_BUILD}"  """
    echo "> $my_command_load"
    ($my_command_load)
    RET_CODE=$((RET_CODE + $?))
    echo "RET_CODE=${RET_CODE}"

    if [[ "${RET_CODE}" -gt 0 ]]; then
        for i in $(seq $KW_UPLOAD_RETRY_NR);
        do
            echo "Failure detected, Klocwork upload status = $RET_CODE Delete build and retry in a few seconds... "$(($i+1))
            sleep 30
            echo "run $my_command_del"
            ($my_command_del)
            STATUS=$?
            if [ $STATUS -eq 0 ] ; then
                echo "Build $KLOCWORK_BUILD successfully deleted. We will try new upload."
            else
                echo "Build $KLOCWORK_BUILD was not successfully deleted, status = $STATUS. We will try new upload anyway."
            fi
            #wait one hour until server is OK
            sleep $KW_UPLOAD_RETRY_SLEEP
            echo "Upload again BUILD-version=$KLOCWORK_BUILD on project=$KLOCWORK_PROJECT"
            echo "run $my_command_load"
            ($my_command_load)
            STATUS=$?
            echo "End of repeated upload"

            if [ $STATUS -eq 0 ] ; then
                echo "kwadmin repeated load succeeded. Keep going !"
                break
            fi
        done
        RET_CODE=$STATUS
        if [ $RET_CODE -gt 0 ]; then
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
    fi
    header1 "Mark the build for not deletion"
    kw_update_build "${KLOCWORK_BUILD}" "${PUSH_RESULTS}"

    kw_generate_build_taxonomy "${KLOCWORK_BUILD}"
    baseline_name_lower=$(echo "${KLOCWORK_BUILD}" | tr '[:upper:]' '[:lower:]')
    upload_artifacts "${WORKSPACE}" "${RELEASE_ID}" "${baseline_name_lower}/Test_Results" "kw_metrics.json"

popd    # popd ${WORKSPACE}

exit ${RET_CODE}
