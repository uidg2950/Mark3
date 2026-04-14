#!/bin/bash
# ******************************************************************************
# *
# *  (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_BASE_METRICS.sh
# *
# *  Description:
# *         Starter launcher for metrics gathering
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
BASELINE_NAME=${3}
PREVIOUS_BASELINE=${4}
CAS_TARGET_HW=${5}
BUILD_LOG_URL=${6}
WARNINGS_ONLY=${7}
PACKAGES=${8}
FILTER=${9}

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/pipeline.lib

header1 "JENKINS ENVIRONMENT"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BUILD_LOG_URL=${BUILD_LOG_URL}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "FILTER=${FILTER}"
echo "PACKAGES=${PACKAGES}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "WARNINGS_ONLY=${WARNINGS_ONLY}"
echo "WORKSPACE=${WORKSPACE}"

# Sanitize inputs
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)

# Environment checkups

# Cleanup
header3 "Cleaning stage locations"
echo "clean_document_drive"
BASELINE_DOC_DIR=$(clean_document_drive ${RELEASE_ID} ${BASELINE_NAME} dry_run)
echo "clean_build_drive"
BUILD_SHARE=$(clean_build_drive ${JOB_NAME} dry_run)
PACKAGES="${PACKAGES} log_content"

# With the presence of HAL builds, multiple logs directories can be found
LOG_FILE_DIRS=$(ls -d ${BUILD_SHARE}/logs* | awk '{ ORS = ","; print $1}')

# Add KW search pats if available:
if [[ -d "${BUILD_SHARE}/klocwork" ]]; then
    KLOCWORK_LOG_FILE_DIR="${BUILD_SHARE}/klocwork"
    PACKAGES="${PACKAGES} build.log"
fi

header1 "Calculated values"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo "LOG_FILE_DIRS=${LOG_FILE_DIRS}"
echo "KLOCWORK_LOG_FILE_DIR=${KLOCWORK_LOG_FILE_DIR}"
echo "PACKAGES=${PACKAGES}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo

header1 "Checking for BASELINE_DOC_DIR"
if [ ! -d "${BASELINE_DOC_DIR}" ]; then
    echo "Creating ${BASELINE_DOC_DIR}"
    mkdir -p "${BASELINE_DOC_DIR}" --verbose
else
    echo "Directory already exists: ${BASELINE_DOC_DIR}"
fi

fw_hal_target_hw_pattern=$(get_fw_hal_target_hw_pattern)
if [[ "${RELEASE_ID}" =~ ${fw_hal_target_hw_pattern} ]]; then
    header1 "Check for OTP_PERF_KPIs"

    # FIXME: WE HAVE PROBLEMS WITH SMB2 and softlinks so we're creating the link natively
    BASELINE_DOC_DIR=$(echo ${BASELINE_DOC_DIR} | sed 's@/u01/app@/home/shared@g')

    OTP_PERF_KPIs="$(dirname ${BASELINE_DOC_DIR})/OTP_PERF_KPIs"
    LINK_NAME=$(basename ${OTP_PERF_KPIs})
    if [[ ! -e "${OTP_PERF_KPIs}" ]]; then
        # Copy the latest KPI
        RELEASE_DOC_DIR=$(dirname ${BASELINE_DOC_DIR})
        DOCUMENT_DIR=$(dirname ${RELEASE_DOC_DIR})

        pushd ${RELEASE_DOC_DIR} &>/dev/null
            # By filtering and sorting the first option has to be the natural release id (shortest)
            OTP_PERF_KPIS_DIRS=($(find ${DOCUMENT_DIR} -maxdepth 2 -name OTP_PERF_KPIs -type d | grep ${CAS_TARGET_HW} | sort ))
            if [[ -n "${OTP_PERF_KPIS_DIRS[*]}" ]]; then
                TARGET=${OTP_PERF_KPIS_DIRS[0]}
                RELATIVE_TARGET=$(realpath --relative-to=. ${TARGET})
                echo "cp -r ${RELATIVE_TARGET} ${LINK_NAME}"
                ln cp -r ${RELATIVE_TARGET} ${LINK_NAME}
            else
                echo "No OTP_PERF_KPIS_DIRS available for '${CAS_TARGET_HW}'"
            fi
        popd &>/dev/null
    fi
fi

header1 "START METRICS"
RET_CODE=0
pushd "${WORKSPACE}"
    CHECKSEC_SCRIPT="${WORKSPACE}/project/${CAS_TARGET_HW}/scripts/run_checksec.sh" 
    if [ -f "${CHECKSEC_SCRIPT}" ]; then
        header1 "Generate Checksec files"
        echo "bash ${CHECKSEC_SCRIPT} ${WORKSPACE} ${CAS_TARGET_HW}"
        bash "${CHECKSEC_SCRIPT}" "${WORKSPACE}" "${CAS_TARGET_HW}"
    else
        echo "CHECKSEC SCRIPT IS NOT AVAILABLE FOR THIS LINE."
    fi

    header1 "git_merge_tracker_generator"
    echo "python3 .launchers/git_merge_tracker_generator.py ${BUILD_SHARE}/change-log.txt ${BASELINE_NAME} ${RELEASE_ID} ${PREVIOUS_BASELINE} ${FILTER}"
    python3 .launchers/git_merge_tracker_generator.py "${BUILD_SHARE}/change-log.txt" "${BASELINE_NAME}" "${RELEASE_ID}" "${PREVIOUS_BASELINE}" "${FILTER}"

    header1 "Find Warnings"
    echo "python3 .launchers/warnings_finder.py \"${LOG_FILE_DIRS},${BASELINE_DOC_DIR},${KLOCWORK_LOG_FILE_DIR}\" \"${BASELINE_DOC_DIR}\" \"${WARNINGS_ONLY}\" \"${PACKAGES}\""
    python3 .launchers/warnings_finder.py "${LOG_FILE_DIRS},${BASELINE_DOC_DIR},${KLOCWORK_LOG_FILE_DIR}" "${BASELINE_DOC_DIR}" "${WARNINGS_ONLY}" "${PACKAGES}"

    header1 "build_metrics_generator"
    echo "python3 .launchers/build_metrics_generator.py ${RELEASE_ID} ${BASELINE_NAME} ${BUILD_LOG_URL}"
    python3 .launchers/build_metrics_generator.py "${RELEASE_ID}" "${BASELINE_NAME}" "${BUILD_LOG_URL}"
popd

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
