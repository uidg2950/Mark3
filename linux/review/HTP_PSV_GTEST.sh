#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2019-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_PSV_GTEST.sh
# *
# *  Description: Runs test target for the required packages
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
BASELINE_NAME=${3}
PROJECT=${4}
JOB_NAME=${5}
FLAVOR=${6}
BUILD_CLOBBER=${7}
GERRIT_CHANGE_NUMBER=${8}
GERRIT_PATCHSET_NUMBER=${9}
GERRIT_PROJECT=${10}

echo "Import library .launchers/linux/{common,pipeline}.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/pipeline.lib"

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

SCOPE=""  # (check|test)
TARGET_TEST_LIST="${WORKSPACE}/.build/packages-target-test"
LOG_FOLDER="${WORKSPACE}/logs/target"
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
GTEST_PROPERTIES_FILE="${WORKSPACE}/google_test.properties"
UNIT_TEST_REPORT_FOLDER="${WORKSPACE}/tools/unittest/reports"
UNIT_TEST_COMPRESS_REPORT="unit_test_reports.tar.gz"
GOOGLE_SUMMARY_REPORTS_FOLDER="${UNIT_TEST_REPORT_FOLDER}/google_summary_reports"
# Transition mode
GOOGLE_LAST_SUCCESSFUL_REPORTS=(
    "/u01/app/jenkins/releases/${RELEASE_ID}/last_successful/google_summary_reports"
    "/u01/app/jenkins/releases/${RELEASE_ID}/last_successful/reports/google_summary_reports"
)
# Default values
RET_MAKE=0
UNTRACKED_FILES="0"

function on_exit() {
    echo "${FUNCNAME[0]}: Trapping on exit code: $?"

    # Copy logs and reports directories to the shared drive
    ARTIFACTS=(logs "${GOOGLE_SUMMARY_REPORTS_FOLDER}")

    # These reports are only generated for 'test' but not for 'check'
    if [[ "${SCOPE}" == "test" ]]; then
        ARTIFACTS+=("${UNIT_TEST_REPORT_FOLDER}/${UNIT_TEST_COMPRESS_REPORT}")
    fi

    for ARTIFACT in "${ARTIFACTS[@]}"; do
        header1 "copying ${ARTIFACT}"
        pushd "${WORKSPACE}" &>/dev/null
            if [[ -e "${ARTIFACT}" ]]; then
                echo "${DRY_RUN:+[DRY RUN] }rsync -a --no-o --no-g --exclude=\".*\" ${ARTIFACT} ${BUILD_SHARE}"
                if [[ -z "${DRY_RUN}" ]]; then
                    rsync -a --no-o --no-g --exclude=".*" "${ARTIFACT}" "${BUILD_SHARE}"
                    RET_CODE=$((RET_CODE + $?))
                fi
            else
                echo "Artifact ${ARTIFACT} is not available"
            fi
        popd &>/dev/null
    done


    # Generate the file in case is was not generated
    if [[ -e "${GTEST_PROPERTIES_FILE}" ]]; then
        [[ -d "${BUILD_SHARE}" ]] && cp -v "${GTEST_PROPERTIES_FILE}" "${BUILD_SHARE}"
        [[ -d "${BASELINE_DOC_DIR}" ]] && cp -v "${GTEST_PROPERTIES_FILE}" "${BASELINE_DOC_DIR}"
    fi

    # Propagate job results to pipeline
    echo "UNTRACKED_FILES=${UNTRACKED_FILES:-0}" | tee "${PROPERTIES_FILE}"
    echo "RET_MAKE=${RET_MAKE}"                  | tee -a "${PROPERTIES_FILE}"

    echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

log_entry() {
    local output=${1?output is required}
    local key=${2?key is required}
    local value=${3}

    if [[ -n "${value}" ]]; then
        echo -e "${key} = ${value}%" | tee -a "${output}"
    fi
}

save_package_results() {
    local package=${1?package is required}
    local test_passed_list=${2}
    local memory_pass_list=${3}
    local coverage_lines_list=${4}
    local coverage_functions_list=${5}
    local coverage_branches_list=${6}

    local output="${GOOGLE_SUMMARY_REPORTS_FOLDER}/${package}.properties"

    cat >"${output}"
    log_entry "${output}" "Success Rate" "${test_passed_list}"
    log_entry "${output}" "Memory Analysis" "${memory_pass_list}"
    log_entry "${output}" "Line Coverage" "${coverage_lines_list}"
    log_entry "${output}" "Function Coverage" "${coverage_functions_list}"
    log_entry "${output}" "Branch Coverage" "${coverage_branches_list}"

    echo ""
}

add_previous_results() {
    local previous_test_results=($@)

    last_success_rate="${previous_test_results[0]}"
    last_line_coverage="${previous_test_results[1]}"
    last_function_coverage="${previous_test_results[2]}"
    last_branch_coverage="${previous_test_results[3]}"

    echo "Previous Google Test Results"
    echo -e "Previous Success Rate = ${last_success_rate}%" | tee -a "${GTEST_PROPERTIES_FILE}"
    echo -e "Previous Line Coverage = ${last_line_coverage}%" | tee -a "${GTEST_PROPERTIES_FILE}"
    echo -e "Previous Function Coverage = ${last_function_coverage}%" | tee -a "${GTEST_PROPERTIES_FILE}"
    echo -e "Previous Branch Coverage = ${last_branch_coverage}%" | tee -a "${GTEST_PROPERTIES_FILE}"
}

report_summary() {
    local test_check=(${1})
    local memory_check=(${2})
    local coverage_line=(${3})
    local coverage_function=(${4})
    local coverage_branch=(${5})

    echo -e "Success Rate = ${test_check[0]}% (Failed ${test_check[1]} of Total ${test_check[2]})" | tee "${GTEST_PROPERTIES_FILE}"
    echo -e "Memory Analysis = ${memory_check[0]}% (Failed ${memory_check[1]} of Total ${memory_check[2]})" | tee -a "${GTEST_PROPERTIES_FILE}"
    echo -e "Line Coverage = ${coverage_line[0]}% (${coverage_line[1]} of ${coverage_line[2]})" | tee -a "${GTEST_PROPERTIES_FILE}"
    echo -e "Function Coverage = ${coverage_function[0]}% (${coverage_function[1]} of ${coverage_function[2]})" | tee -a "${GTEST_PROPERTIES_FILE}"
    echo -e "Branch Coverage = ${coverage_branch[0]}% (${coverage_branch[1]} of ${coverage_branch[2]})" | tee -a "${GTEST_PROPERTIES_FILE}"
}

make_test() {
    local package=${1}
    local prod_str=${2}
    local jobs=${3:-1}
    local verbose=${4:-V=0}

    local target
    if [[ "${package}" =~ ^(check|test)$ ]]; then
        target="${package}"
    else
        target="${package}-test"
    fi

    echo "> make ${target} ${prod_str} J=${jobs} ${verbose}"
    make "${target}" ${prod_str} "J=${jobs}" "${verbose}"
}

is_full_build_required() {
    local package=${1}
    local gerrit_project=${2}
    local build_clobber=${3}

    local required

    # each of these actions will cause a whole test execution to happen
    [[ -z "${package}" ]] && required="package"                      # No package provided, means a daily build scheduled
    [[ "${package}" == "main" ]] && required="main"                  # Changes to the project configuration
    [[ "${package}" == "telematics-ut" ]] && required="package"      # Changes to the unit test engine
    [[ "${gerrit_project}" =~ .*/manifest$ ]] && required="manifest" # Changes to the manifest: default,hal,framework
    [[ "${gerrit_project}" =~ .*/vivace/.* ]] && required="vivace"   # Changes to the build system or specs
    [[ "${build_clobber}" == "true" ]] && required="clobber"         # A forced clobber has been requested

    echo "${required}"
}

calculate_scope() {
    local full_build_required=${1}

    # By default we want to execute all targets with all steps unless target is not null
    # which will trigger 'check' mode for only tests to run without memory and coverage analysis
    local goal="test"
    [[ -z "${full_build_required}" ]] && goal="check"

    echo "${goal}"
}

retrieve_previous_results() {
    # Get previous patch report results
    local previous_test_results

    local previous_success_rate_sum=0
    local previous_coverage_lines_sum=0
    local previous_coverage_functions_sum=0
    local previous_coverage_branches_sum=0

    for package in "${PACKAGE_LIST[@]}"; do
        echo "> Retrieve ${package}"
        # Temporal transition
        for google_last_successful_reports_folder in ${GOOGLE_LAST_SUCCESSFUL_REPORTS[*]}; do
            if [[ -f "${google_last_successful_reports_folder}/${package}.properties" ]]; then
                echo "${FUNCNAME[0]}: searching into '${google_last_successful_reports_folder}'"
                percentages=($(grep -Eo "[0-9]+" "${google_last_successful_reports_folder}/${package}.properties"))
                # Set index according to the desire coverage from the properties file
                success_index=$(($(grep -in "Success Rate" "${google_last_successful_reports_folder}/${package}.properties" | cut -d: -f1) - 1))
                line_index=$(($(grep -in "line coverage" "${google_last_successful_reports_folder}/${package}.properties" | cut -d: -f1) - 1))
                function_index=$(($(grep -in "function coverage" "${google_last_successful_reports_folder}/${package}.properties" | cut -d: -f1) - 1))
                branch_index=$(($(grep -in "branch coverage" "${google_last_successful_reports_folder}/${package}.properties" | cut -d: -f1) - 1))
                previous_success_rate_sum="$((previous_success_rate_sum + percentages[success_index]))"
                previous_coverage_lines_sum="$((previous_coverage_lines_sum + percentages[line_index]))"
                previous_coverage_functions_sum="$((previous_coverage_functions_sum + percentages[function_index]))"
                previous_coverage_branches_sum="$((previous_coverage_branches_sum + percentages[branch_index]))"
                echo "percentages=${percentages[*]}"
            elif [[ -d "${google_last_successful_reports_folder}" ]]; then
                echo "WARNING: This ${package} report was not found, checking if it could be a new package!"
                # Validate if a new package was added
                is_new_google_test_package "${google_last_successful_reports_folder}"
                RET_CODE=$((RET_CODE + $?))

                if [[ ${RET_CODE} -ne 0 ]]; then
                    # If we don't have a previous value from the package we failed the built, for error codes check in function above
                    echo "ERROR: We encounter an error while looking for a previous result, return code = ${RET_CODE}"
                    exit ${RET_CODE}
                fi
            else
                echo "${FUNCNAME[0]}: reports folder not found at '${google_last_successful_reports_folder}'"
            fi
        done
    done

    previous_test_results="$((previous_success_rate_sum / total_packages)) $((previous_coverage_lines_sum / total_packages)) $((previous_coverage_functions_sum / total_packages)) $((previous_coverage_branches_sum / total_packages))"
    # Adding previous coverage results to properties file
    add_previous_results "${previous_test_results}"
}

compress_test_reports() {
    local unit_test_report_folder=${1?unit_test_report_folder is required}

    local ret_code=0
    local target_compress=""

    if [[ -d "${unit_test_report_folder}/host" ]]; then
        target_compress="${unit_test_report_folder}/host"
    elif [[ -d "${unit_test_report_folder}/target" ]]; then
        target_compress="${unit_test_report_folder}/target"
    else
        echo "> ${FUNCNAME}: No test execution found"
        return 0
    fi

    pushd "${target_compress}" || return $?
        echo "tar czf ${unit_test_report_folder}/${UNIT_TEST_COMPRESS_REPORT} ./*"
        tar czf "${unit_test_report_folder}/${UNIT_TEST_COMPRESS_REPORT}" ./*
        ret_code=$((ret_code + $?))
    popd

    return "${ret_code}"
}

if [[ "${GERRIT_PROJECT}" == null ]] || [[ -z "${GERRIT_PROJECT}" ]]; then
    BUILD_SHARE=$(clean_build_drive "${JOB_NAME}" dry_run)
    BASELINE_DOC_DIR=$(clean_document_drive "${RELEASE_ID}" "${BASELINE_NAME}" dry_run)
else
    PACKAGE=$(basename "${GERRIT_PROJECT}")
    BUILD_SHARE="/u01/app/jenkins/builds/DSU/${JOB_NAME}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}"
fi

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "PROJECT=${PROJECT}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "GERRIT_PROJECT=${GERRIT_PROJECT}"
echo "GERRIT_CHANGE_NUMBER=${GERRIT_CHANGE_NUMBER}"
echo "GERRIT_PATCHSET_NUMBER=${GERRIT_PATCHSET_NUMBER}"
echo "PACKAGE=${PACKAGE}"
echo "TARGET_TEST_LIST=${TARGET_TEST_LIST}"
echo "UNIT_TEST_REPORT_FOLDER=${UNIT_TEST_REPORT_FOLDER}"
echo "JOB_NAME=${JOB_NAME}"
echo "BUILD_SHARE=${BUILD_SHARE}"

header1 "Cleaning reports area"
echo "> rm -rf ${UNIT_TEST_REPORT_FOLDER} ${GTEST_PROPERTIES_FILE}"
rm -rf "${UNIT_TEST_REPORT_FOLDER}" "${GTEST_PROPERTIES_FILE}"

# Create google summary reports folder
echo "mkdir -p ${GOOGLE_SUMMARY_REPORTS_FOLDER}"
mkdir -p "${GOOGLE_SUMMARY_REPORTS_FOLDER}"

header1 "START BUILD"
SERIAL=1
PARALLEL=$(nproc)
VERBOSE="V=1"
QUIET="V=0"
RET_CODE=0

# START Sanity check
[[ ! -f "${TARGET_TEST_LIST}" ]] && bail "${TARGET_TEST_LIST} not found"
# END Sanity Check

# START: EXECUTION
# Populate package list
full_build_required=$(is_full_build_required "${PACKAGE}" "${GERRIT_PROJECT}" "${BUILD_CLOBBER}")
IFS=' ' read -ra PACKAGE_LIST <<<"$(cat "${TARGET_TEST_LIST}")"
if [[ -n "${PACKAGE}" ]]; then
    pattern="(^|\s)${PACKAGE}(--.*)?($|\s)" # Add boundary checks
    if [[ -z "${full_build_required}" ]]; then
        declare -a temp_pkg_array
        for pkg in "${PACKAGE_LIST[@]}"; do
            if [[ ${pkg} =~ ${pattern} ]]; then
                header2 "${pkg}"
                make_test "${pkg}" "${PROD_STR}" "${SERIAL}" "${VERBOSE}"
                RET_MAKE=$((RET_MAKE + $?))
                temp_pkg_array+=("${pkg}")
            fi
        done

        # Override package list with the packages under inspection
        PACKAGE_LIST=("${temp_pkg_array[@]}")
        unset temp_pkg_array
    fi
fi

header1 "Packages under Inspection"
echo "PACKAGE_LIST=${PACKAGE_LIST[*]}"

header1 "Build all test"
SCOPE=$(calculate_scope "${full_build_required}")
make_test "${SCOPE}"  "${PROD_STR}" "${PARALLEL}" "${QUIET}"
RET_MAKE=$((RET_MAKE + $?))

header1 "READING TEST RESULTS"
if [[ -d "${LOG_FOLDER}" ]]; then

    # Calculate the average values
    declare -A test_pass_sum=(["percentage"]=0 ["failed"]=0 ["total"]=0)
    declare -A memory_pass_sum=(["percentage"]=0 ["failed"]=0 ["total"]=0)
    declare -A coverage_lines_sum=(["percentage"]=0 ["covered"]=0 ["total"]=0)
    declare -A coverage_functions_sum=(["percentage"]=0 ["covered"]=0 ["total"]=0)
    declare -A coverage_branches_sum=(["percentage"]=0 ["covered"]=0 ["total"]=0)

    result_format='([0-9]+)% tests passed, ([0-9]+) tests failed out of ([0-9]+)'
    coverage_format='\s+\w+\.+: ([0-9]+).*% \(([0-9]+) of ([0-9]+) \w+\)'

    total_packages="${#PACKAGE_LIST[@]}"
    for package in "${PACKAGE_LIST[@]}"; do
        echo "> ${package}"

        log_check=($(find "${LOG_FOLDER}" -name "${package}-ut-check*" | sort -r))
        if [[ -f "${log_check[0]}" ]]; then
            tests_passed=$(grep -a "tests passed" "${log_check[0]}")

            # Test check
            test_passed_list=($(echo "${tests_passed}" | head -1 | sed -E "s@${result_format}@\1 \2 \3@g"))
            test_pass_sum["percentage"]=$((test_pass_sum["percentage"] + test_passed_list[0]))
            test_pass_sum["failed"]=$((test_pass_sum["failed"] + test_passed_list[1]))
            test_pass_sum["total"]=$((test_pass_sum["total"] + test_passed_list[2]))
        fi

        log_memcheck=($(find "${LOG_FOLDER}" -name "${package}-ut-memcheck*" | sort -r))
        if [[ -f "${log_memcheck[0]}" ]]; then
            tests_passed=$(grep -a "tests passed" "${log_memcheck[0]}")
            # Memory check
            memory_pass_list=($(echo "${tests_passed}" | tail -1 | sed -E "s@${result_format}@\1 \2 \3@g"))
            memory_pass_sum["percentage"]=$((memory_pass_sum["percentage"] + memory_pass_list[0]))
            memory_pass_sum["failed"]=$((memory_pass_sum["failed"] + memory_pass_list[1]))
            memory_pass_sum["total"]=$((memory_pass_sum["total"] + memory_pass_list[2]))
        fi

        log_cov=($(find "${LOG_FOLDER}" -name "${package}-ut-cov*" | sort -r))
        if [[ -f "${log_cov[0]}" ]]; then

            # Summary coverage rate:
            #  lines......: 100.0% (3 of 3 lines)
            #  functions..: 100.0% (6 of 6 functions)
            #  branches...: 34.6% (9 of 26 branches)

            # Coverage lines
            coverage_lines_list=($(grep -aE '^  lines[.]+: [[:digit:]]' "${log_cov[0]}" | sed -E "s@${coverage_format}@\1 \2 \3@g"))
            coverage_lines_sum["percentage"]=$((coverage_lines_sum["percentage"] + coverage_lines_list[0]))
            coverage_lines_sum["covered"]=$((coverage_lines_sum["covered"] + coverage_lines_list[1]))
            coverage_lines_sum["total"]=$((coverage_lines_sum["total"] + coverage_lines_list[2]))

            # Coverage functions
            coverage_functions_list=($(grep -aE '^  functions[.]+: [[:digit:]]' "${log_cov[0]}" | sed -E "s@${coverage_format}@\1 \2 \3@g"))
            coverage_functions_sum["percentage"]=$((coverage_functions_sum["percentage"] + coverage_functions_list[0]))
            coverage_functions_sum["covered"]=$((coverage_functions_sum["covered"] + coverage_functions_list[1]))
            coverage_functions_sum["total"]=$((coverage_functions_sum["total"] + coverage_functions_list[2]))

            # Coverage branches
            coverage_branches_list=($(grep -aE '^  branches[.]+: [[:digit:]]' "${log_cov[0]}" | sed -E "s@${coverage_format}@\1 \2 \3@g"))
            coverage_branches_sum["percentage"]=$((coverage_branches_sum["percentage"] + coverage_branches_list[0]))
            coverage_branches_sum["covered"]=$((coverage_branches_sum["covered"] + coverage_branches_list[1]))
            coverage_branches_sum["total"]=$((coverage_branches_sum["total"] + coverage_branches_list[2]))
        fi

        # Store percentages of lines, functions and branches
        save_package_results "${package}" "${test_passed_list[0]}" "${memory_pass_list[0]}" "${coverage_lines_list[0]}" "${coverage_functions_list[0]}" "${coverage_branches_list[0]}"
    done

    # Now calculate the results before sending them to report_summary
    if ((total_packages)); then
        header1 "Calculate average values"
        test_check="$((test_pass_sum["percentage"] / total_packages)) $((test_pass_sum["failed"])) $((test_pass_sum["total"]))"
        memory_check="$((memory_pass_sum["percentage"] / total_packages)) $((memory_pass_sum["failed"])) $((memory_pass_sum["total"]))"
        coverage_lines="$((coverage_lines_sum["percentage"] / total_packages)) $((coverage_lines_sum["covered"])) $((coverage_lines_sum["total"]))"
        coverage_functions="$((coverage_functions_sum["percentage"] / total_packages)) $((coverage_functions_sum["covered"])) $((coverage_functions_sum["total"]))"
        coverage_branches="$((coverage_branches_sum["percentage"] / total_packages)) $((coverage_branches_sum["covered"])) $((coverage_branches_sum["total"]))"

        # Finally send the report
        report_summary "${test_check}" "${memory_check}" "${coverage_lines}" "${coverage_functions}" "${coverage_branches}"

        header2 "Retrieve previous results"
        if [[ -n "${GERRIT_CHANGE_NUMBER}" ]]; then
            retrieve_previous_results
        else
            echo "No applicable for daily build"
        fi
    fi
else
    echo "Test EXECUTION not detected"
fi

header1 "Compress Test Reports"
compress_test_reports "${UNIT_TEST_REPORT_FOLDER}"
RET_CODE=$((RET_CODE + $?))

# Temproraly skip check of untracked files after gtest build

#header2 "Check untracked files"
#UNTRACKED_OUT="repo_audit"
#UNTRACKED_SCOPE=$(calculate_untracked_scope "${BUILD_CLOBBER}" "${GERRIT_PROJECT}")
#UNTRACKED_FILES=$(repo_status "${UNTRACKED_SCOPE}" ${UNTRACKED_OUT})
#RET_CODE_UNTRACKED=$?
#if [[ "${RET_CODE_UNTRACKED}" -ne 0 ]]; then
#    echo "ERROR: untracked files found"
#    # Display report
#    [[ -r "${UNTRACKED_OUT}" ]] && cat "${UNTRACKED_OUT}"
#
#    # Display individual differences
#    display_untracked_projects "${UNTRACKED_OUT}"
#fi

# Merge outputs so further steps cannot continue while keeping the compilation in another
# status code from the whole execution.
RET_CODE=$((RET_CODE + RET_MAKE))
#RET_CODE=$((RET_CODE + RET_CODE_UNTRACKED))

exit ${RET_CODE}
