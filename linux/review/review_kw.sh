#!/bin/bash
#******************************************************************************
#*
#*   (c) 2017-2021 Continental Automotive Systems, Inc., all rights reserved
#*
#*   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
#*   Any reproduction of this material without written consent from
#*   Continental Automotive Systems, Inc. is strictly forbidden.
#*
#*   Filename: review_kw.sh
#*
#*   Description: KW's Analysis for CI.
#*
# *****************************************************************************
echo "START: $(basename ${0}) $(date)"

if [[ "$#" -ne 6 ]]; then
    echo "Usage: "
    echo "$0 WORKSPACE JOB_NAME KLOCWORK_PROJECT KLOCWORK_SERVER RELEASE_ID GERRIT_PROJECT"
    exit 1
fi

# Command line arguments
export WORKSPACE=${1}
export JOB_NAME=${2}
export KLOCWORK_PROJECT=${3}
export KLOCWORK_SERVER=${4}
export RELEASE_ID=${5}
export GERRIT_PROJECT=${6}

# Script variables
MISRA_CODES="MISRA.ASSIGN.OVERLAP,MISRA.BASE.VIRTUAL.NOTVIRTUAL,MISRA.CTOR.DYNAMIC,MISRA.DTOR.DYNAMIC,MISRA.SPEC.ILL,MISRA.TRY.JUMP,MISRA.THROW.NULL,MISRA.THROW.EMPTY,MISRA.CTOR.TRY.NON_STATIC,MISRA.DECL.EXCPT.SPEC,MISRA.DTOR.THROW,MISRA.TERMINATE,MISRA.STRINGS.CONCAT,MISRA.SIZEOF.SIDE_EFFECT,MISRA.BITFIELD.SIGNED,MISRA.BITFIELD.SIGNED.UNNAMED,MISRA.FUNC.UNMATCHED.PARAMS"
KW_REPORT_C_CPP="kw_report_c_cpp"
KW_REPORT_MISRA_C="kw_report_misra_c"
KW_REPORT="kw_report"
KW_STATUS="Analyze,Fix" # Defer status was removed in order to let the developer continue with well know issues


echo "Importing ${WORKSPACE}/.launchers/linux/[common|klocwork].lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/klocwork.lib"

KLOCWORK_RESOURCES=$(realpath "${WORKSPACE}/.launchers/linux/klocwork" --relative-to="${PWD}")
KLOCWORK_EXCLUDE_FILE="${KLOCWORK_RESOURCES}/KlocworkPatternExclusion_${RELEASE_ID}"
EXCLUDE_PATTERNS=$(get_kw_exclude_patterns "${KLOCWORK_EXCLUDE_FILE}")
PACKAGE=$(basename ${GERRIT_PROJECT})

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

# Check for tools availability
kw_sanity_check || bail "Klocwork tools are not available"
# End Sanity checks

# Start execution
IFS=' ' read -ra PACKAGES <<< $(kw_modules)
echo
echo "################################################"
echo "  KLOCWORK_PROJECT=${KLOCWORK_PROJECT}"
echo "  KLOCWORK_SERVER=${KLOCWORK_SERVER}"
echo "  KLOCWORK_SERVER_VERSION=${klocwork_server_version}"
echo "  PACKAGE=${PACKAGE}"
echo "  PACKAGES=${PACKAGES[@]}"
echo "  EXCLUDE_PATTERNS=${EXCLUDE_PATTERNS}"
echo "################################################"
echo

[[ -z "${PACKAGES}" ]] && bail "list package [PACKAGES] cannot be empty!"

RET_CODE=0

pattern="(^|\s)${PACKAGE}(--.*)?($|\s)"    # Add boundary checks
if [[ ! ${PACKAGES[@]} =~ ${pattern} ]]; then
    echo "NOTE: ${PACKAGE} is not part of ${KLOCWORK_PROJECT}. Analysis omitted"
    echo "END: $(basename $0) [${RET_CODE}]: $(date)"
    exit 0
fi


pushd "${WORKSPACE}"

    header1 "Verifying package to be analyzed"
    if [ ! -d ".build" ]; then
        header1 "Bootstrap the system"
        ssh -tt localhost "cd ${WORKSPACE} && make M=1 bootstrap CAS_TARGET_HW=${CAS_TARGET_HW}"
    fi

    package_list_file=$(find "${WORKSPACE}/.build" -name 'package-list*')
    project=($(grep -E "^${PACKAGE}(--.*)?$" ${package_list_file}))

    echo "Deleting previous klocwork contents..."
    ERASE=('kw_report*' '.kwps' '.kwlp' 'kw_build.log')
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf ${WORKSPACE}/${FILE}
    done

    header1 "Generate Build Specification"
    echo "> kwcheck create --url https://${KLOCWORK_SERVER}/${KLOCWORK_PROJECT}" --verbose
    kwcheck create --url "https://${KLOCWORK_SERVER}/${KLOCWORK_PROJECT}" --verbose
    RET_CODE=$((RET_CODE + $?))
    [[ "${RET_CODE}" -gt 0 ]] && bail "Error while initialization of KW project, RET_CODE=${RET_CODE}"

    echo "> kwcheck info"
    kwcheck info

    echo "> kwcheck list-conf"
    kwcheck list-conf

    header1 "Cleaning Packages for: ${PACKAGE}"
    for meta_project in "${project[@]}"; do
        echo "make ${meta_project}-clobber && make ${meta_project}-uninstall"
        make ${meta_project}-clobber && make ${meta_project}-uninstall
    done

    for meta_project in "${project[@]}"; do
        echo "kwinject ${EXCLUDE_PATTERNS} -o .kwlp/buildspec.txt \$(echo \"make ${meta_project} V=1;\")"
        eval kwinject ${EXCLUDE_PATTERNS} -o .kwlp/buildspec.txt $(echo "make ${meta_project} V=1;")
        RET_CODE=$((RET_CODE + $?))
    done
    [ "${RET_CODE}" -gt 0 ] && bail "Build ended with errors RET_CODE=${RET_CODE}"

    header2 "Generate Reports: C and C++"
    echo "> kwcheck run --verbose -F detailed -pd .kwlp -sd .kwps --report ${KW_REPORT_C_CPP}.txt --output-encoding=UTF-8 --lang en --severity 1,2,3 --status ${KW_STATUS} --taxonomy 'C and C++'"
    kwcheck run --verbose -F detailed -pd .kwlp -sd .kwps --report ${KW_REPORT_C_CPP}.txt --output-encoding=UTF-8 --lang en --severity 1,2,3 --status ${KW_STATUS} --taxonomy 'C and C++'
    RET_CODE=$((RET_CODE + $?))

    echo "> kwcheck list --verbose -F scriptable -pd .kwlp -sd .kwps --report ${KW_REPORT_C_CPP} --output-encoding=UTF-8 --lang en --severity 1,2,3 --status ${KW_STATUS} --taxonomy 'C and C++'"
    kwcheck list --verbose -F scriptable -pd .kwlp -sd .kwps  --report ${KW_REPORT_C_CPP} --output-encoding=UTF-8 --lang en --severity 1,2,3 --status ${KW_STATUS} --taxonomy 'C and C++'

    header2 "Generate Reports: MISRA"
    echo "> kwcheck list --verbose -F detailed -pd .kwlp -sd .kwps --report ${KW_REPORT_MISRA_C}.txt --output-encoding=UTF-8 --lang en --status ${KW_STATUS} --taxonomy 'MISRA C' --issue ${MISRA_CODES}"
    kwcheck list --verbose -F detailed -pd .kwlp -sd .kwps --report ${KW_REPORT_MISRA_C}.txt --output-encoding=UTF-8 --lang en --status ${KW_STATUS} --taxonomy 'MISRA C' --issue ${MISRA_CODES}

    echo "> kwcheck list --verbose -F scriptable -pd .kwlp -sd .kwps --report ${KW_REPORT_MISRA_C} --output-encoding=UTF-8 --lang en --status ${KW_STATUS} --taxonomy 'MISRA C' --issue ${MISRA_CODES}"
    kwcheck list --verbose -F scriptable -pd .kwlp -sd .kwps --report ${KW_REPORT_MISRA_C} --output-encoding=UTF-8 --lang en --status ${KW_STATUS} --taxonomy 'MISRA C' --issue ${MISRA_CODES}

    header2 "Concatenate reports"
    echo "cat ${KW_REPORT_C_CPP}.txt ${KW_REPORT_MISRA_C}.txt | tee ${KW_REPORT}.txt"
    cat ${KW_REPORT_C_CPP}.txt ${KW_REPORT_MISRA_C}.txt | tee ${KW_REPORT}.txt

    echo "cat ${KW_REPORT_C_CPP} ${KW_REPORT_MISRA_C} | tee ${KW_REPORT}"
    cat ${KW_REPORT_C_CPP} ${KW_REPORT_MISRA_C} | tee ${KW_REPORT}

    KW_ISSUES=$(wc -l ${KW_REPORT} | cut -d' ' -f1)
    if [[ "${KW_ISSUES}" -gt 0 ]]; then
        echo "Klocwork issues found: ${KW_ISSUES}"
    #    RET_CODE=1
    fi

    header2 "Promote build log"
    BUILD_LOG="${WORKSPACE}/.kwlp/workingcache/tables/build.log"
    if [[ -f "${BUILD_LOG}" ]]; then
        cp -v "${BUILD_LOG}" "${WORKSPACE}/kw_build.log"

        # Check for errors in the log not propagated
        header2 "Checking for internal errors"
        if grep 'ERROR:' "${BUILD_LOG}"; then
            RET_CODE=$((RET_CODE + 1))
        fi

        header2 "Show kb files used by klocwork"
        echo "grep -E '.*.(kb|KBs)' ${BUILD_LOG} | grep -v executing"
        grep -E ".*.(kb|KBs)" "${BUILD_LOG}" | grep -v "executing"

    else
        echo "${BUILD_LOG} could not be found"
    fi
    RET_CODE=$((RET_CODE + $?))

    echo "Promoting to: ${WORKSPACE}/${JOB_NAME}.properties"
    echo "KW_ISSUES=${KW_ISSUES}" >  ${WORKSPACE}/${JOB_NAME}.properties
    RET_CODE=$((RET_CODE + $?))

popd

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
