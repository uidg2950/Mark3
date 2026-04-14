#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_BASE_BUILD.sh
# *
# *
# *  Description:
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
PROJECT=${3}
BASE_VERSION=${4}
CAS_TARGET_HW=${5}
NEW_VERSION=${6}
PREVIOUS_BASELINE=${7}
MODEM_TAG=${8}
BUILD_CLOBBER=${9}
BUILD_RPM=${10}
UPDATE_BANNER=${11}
PUSH_RESULTS=${12}
BUILD_NUMBER=${13}
REFACTORING=${14}

# NOTE: REFACTORING value is used in order to generate variants
# from an existing version/manifest ( baseline or daily build ).
# e.g. REFACTORING= otp-imx8-3.2.1.3
# e.g. REFACTORING= otp-imx8-colibri-3.y_JENKINS_594

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/pipeline.lib"
source "${WORKSPACE}/.launchers/linux/artifactory.lib"

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "PROJECT=${PROJECT}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "BUILD_NUMBER=${BUILD_NUMBER}"
echo "NEW_VERSION=${NEW_VERSION}"
echo "MODEM_TAG=${MODEM_TAG}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "BUILD_RPM=${BUILD_RPM}"
echo "UPDATE_BANNER=${UPDATE_BANNER}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "REFACTORING=${REFACTORING}"

# Sanitize inputs
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)

# Environment checkups
check_release_drive || bail "shared drive /u01/app/jenkins/releases/ in not available"

# Calculate BASELINE_NAME
if [[ "${NEW_VERSION}" == "-" ]] || [[ -z "${NEW_VERSION}" ]]; then
    [ "${PUSH_RESULTS}" == "true" ] && bail "NEW_VERSION parameter needs to be set if pushing results"

    if [[ "${CAS_TARGET_HW}" != "generic" ]] && [[ ! "${RELEASE_ID}" =~ otp-oss.* ]]; then
        PREFIX="-${CAS_TARGET_HW}"
    fi
    # For otp-framework-2.y release Baseline name should not include CAS_TARGET_HW
    [[ "${RELEASE_ID}" =~ .*framework.* ]] && PREFIX=""

    BASELINE_NAME="${PROJECT}${PREFIX}-${BASE_VERSION}_JENKINS_${BUILD_NUMBER}"
elif [[ "${NEW_VERSION}" =~ ^${PROJECT}-.* ]] && [[ "${REFACTORING}" == "${NEW_VERSION}" ]]; then
    # Refactoring actions.
    [ "${PUSH_RESULTS}" == "true" ] && bail "PUSH_RESULT parameter needs to be set 'false' for Refactoring"
    if [[ "${REFACTORING}" =~ .*JENKINS.*  ]];then
        # Refactoring a Daily Build
        # Changing the variant prefix
        BASELINE_NAME=$(echo "${REFACTORING}" | sed "s/${PROJECT}[^ ]*.y/${PROJECT}-${CAS_TARGET_HW}-${BASE_VERSION}/g")
    else
        REFACTORING_VERIFICATION=($(git ls-remote --heads buic-scm:p1/project/${PROJECT}/manifest "${REFACTORING}"))
        [[ -z "${REFACTORING_VERIFICATION}" ]] && bail "${REFACTORING} baseline doesn't exist"
        BASELINE_NAME="${REFACTORING}"
    fi
else
    [ "${PUSH_RESULTS}" != "true" ] && bail "PUSH_RESULTS needs to be set if NEW_VERSION is set"
    BASELINE_NAME="${NEW_VERSION}"
fi


# Cleanup
header3 "Cleaning stage locations"
BASELINE_DOC_DIR=$(clean_document_drive "${RELEASE_ID}" "${BASELINE_NAME}" "${DRY_RUN}")
BUILD_SHARE=$(clean_build_drive "${JOB_NAME}" "${DRY_RUN}")

header1 "Calculated values"
echo "JOB_NAME=${JOB_NAME}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo

[[ "${RELEASE_ID}" =~ .*host.* ]] && host="_host"
BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/base${host}_build.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${MODEM_TAG} ${BUILD_NUMBER} ${RELEASE_ID} ${REFACTORING}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${MODEM_TAG} ${BUILD_NUMBER} ${RELEASE_ID} ${REFACTORING}"
RET_CODE=$?

if [ "${RET_CODE}" -eq 0 ]; then
    ARTIFACTS=(metrics docs images)
    for ARTIFACT in "${ARTIFACTS[@]}"; do
        header1 "Copying ${ARTIFACT}"
        if [ -d "${WORKSPACE}/release/${ARTIFACT}" ]; then
            if [ -z "${DRY_RUN}" ]; then
                header3 "create_dir_tree"
                echo "create_dir_tree ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release"
                create_dir_tree "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release"
                echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release"
                rsync -av --no-o --no-g --delete "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release"
                RET_CODE=$((RET_CODE + $?))
            fi
        else
            echo "Directory ${WORKSPACE}/release/${ARTIFACT} is not available"
        fi
    done
else
    echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"
fi

CHECKSEC_SCRIPT="${WORKSPACE}/project/${CAS_TARGET_HW}/scripts/run_checksec.sh"
header1 "Generate Checksec files"
if [ -f "${CHECKSEC_SCRIPT}" ]; then
    echo "bash ${CHECKSEC_SCRIPT} ${WORKSPACE} ${CAS_TARGET_HW}"
    bash "${CHECKSEC_SCRIPT}" "${WORKSPACE}" "${CAS_TARGET_HW}"

    header1 "Copying Checksec generated files"
    CHECKSEC_OUTPUT_DIR="${WORKSPACE}/release/metrics"
    CHECKSEC_FILES=("checksec.json" "checksec.xml" "checksec.log" "checksec.html")

    #Create directory just in case it's not found
    if [ ! -d "${BUILD_SHARE}/release/metrics" ]; then
        echo "Directory ${BUILD_SHARE}/release/metrics does not exist. Creating it..."
        mkdir -p "${BUILD_SHARE}/release/metrics"
    fi

    for FILE in "${CHECKSEC_FILES[@]}"; do
        SRC_FILE="${CHECKSEC_OUTPUT_DIR}/${FILE}"
        if [ -f "${SRC_FILE}" ]; then
            echo "Copying ${SRC_FILE} to ${BUILD_SHARE}/release/metrics/"
            cp "${SRC_FILE}" "${BUILD_SHARE}/release/metrics/"
            RET_CODE=$((RET_CODE + $?))
        else
            echo "Warning: ${SRC_FILE} not found. Skipping."
        fi
    done
else
    echo "CHECKSEC SCRIPT IS NOT AVAILABLE FOR THIS LINE."
fi

header1 "copying logs"
if [ -d "${WORKSPACE}/logs" ]; then
    if [ -z "${DRY_RUN}" ]; then
        echo "rsync -av --no-o --no-g --delete --exclude=\".*\" ${WORKSPACE}/logs ${BUILD_SHARE}"
        rsync -av --no-o --no-g --delete --exclude=".*" "${WORKSPACE}/logs" "${BUILD_SHARE}"
        RET_CODE=$((RET_CODE + $?))
    fi
else
    echo "Directory ${WORKSPACE}/logs is not available"
fi

header1 "copying fs tarball"
copy_fs_tarball "${WORKSPACE}" "${BUILD_SHARE}" "${BASELINE_NAME}" "${DRY_RUN}"

header1 "COPYING include dir"
INCLUDE_DIR="${WORKSPACE}/release/fs/devel/opt/conti/include"
if [ -d "${INCLUDE_DIR}" ]; then
    if [ -z "${DRY_RUN}" ]; then
        echo "rsync -av --no-o --no-g --delete ${INCLUDE_DIR} ${BASELINE_DOC_DIR}"
        rsync -av --no-o --no-g --delete "${INCLUDE_DIR}" "${BASELINE_DOC_DIR}"
    fi
else
    echo "Directory ${INCLUDE_DIR} does not exist"
fi

if [[ ! "${RELEASE_ID}" =~ .*host.* ]] && [[ "${CAS_TARGET_HW}" != "pc" ]] && [[ ! "${RELEASE_ID}" =~ .*framework.* ]]; then
    header1 "copying modem elf"
    copy_modem_elf "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"

    header1 "copying modem QShrink"
    copy_modem_qshrink "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"
    RET_CODE=$((RET_CODE + $?))

    header1 "copying elf"
    copy_elfs "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"

    header1 "copying vmlinux"
    copy_vmlinux "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"
    RET_CODE=$((RET_CODE + $?))

    ARTIFACTS=$(ls ./*.tar.gz 2>/dev/null)

    # In case of REFACTORING a baseline the images have to be saved.
    if [[ "${PUSH_RESULTS}" == "true" ]] || [[ "${BASELINE_NAME}" == "${REFACTORING}" ]]; then
        header1 "upload artifacts"
        upload_artifacts "${WORKSPACE}" "${RELEASE_ID}" "${BASELINE_NAME}" "${ARTIFACTS}" "${DRY_RUN}"
        RET_CODE=$((RET_CODE + $?))
    fi
else
    echo "Skip ELF storage"
fi

header1 "COPYING EVERYTHING ELSE"
FILES=(build_manifest.xml change-log.txt change-summary.txt otp_versions.txt repo_audit xqcn_mcfg_versions.txt)
[[ "${RELEASE_ID}" =~ sa.15m ]] && [[ ! "${RELEASE_ID}" =~ imx8 ]] && FILES+=(line_versions.txt line_versions_eb.txt)
for FILE in "${FILES[@]}"; do
    FILE_COPY=${WORKSPACE}/${FILE}
    if [ -z "${DRY_RUN}" ]; then
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BUILD_SHARE}"
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BASELINE_DOC_DIR}"
    fi
done

# NOTE: The following scripts execution is accessible across all projects and versions,
# but its execution is intended only for mainline variants.
# The data retrieved (e.g., commits, CVEs, tickets) is based on
# the current build or workarea which is limited to mainline daily/baseline builds.
# Mainline values:
#   otp-imx8-3.y
#   otp-imx8-sa515m-le-2-1-3.y
#   otp-sa415m-3.y
#   otp-sa515m-le-2-1-3.y
#
#   ToDo: Add >>> [[ "${PUSH_RESULTS}" == "true" ]] && <<< if it is required only in baselines
if [[ "${RELEASE_ID}" =~ (sa515m-le-2-1-3\.y|sa415m-3\.y|imx8-3\.y) ]]; then
    header1 "Get & Push CVE's info"

    OUTPUT_HTML="CVEs_parsed_by_project.html"
    CVE_STORAGE="confluence/CVE_records"

    pushd "${WORKSPACE}" > /dev/null
        bash "${WORKSPACE}/.launchers/linux/generate_cve_report.sh" "${OUTPUT_HTML}" "${BASELINE_NAME}"
    popd > /dev/null

    # Upload and remove HTML file
    if [[ -s "${WORKSPACE}/${OUTPUT_HTML}" ]]; then
        echo "HTML file generated correctly: ${WORKSPACE}/${OUTPUT_HTML}"
        upload_artifacts "${WORKSPACE}" "${CVE_STORAGE}" "${RELEASE_ID}" "${OUTPUT_HTML}"
        if [[ $? -eq 0 ]]; then
            echo "File ${OUTPUT_HTML} uploaded successfully. Removing..."
            rm -f "${WORKSPACE}/${OUTPUT_HTML}"
        else
            echo "Error uploading ${OUTPUT_HTML}. File will not be removed."
        fi
    else
        echo "Warning: The HTML output file is empty or was not generated."
    fi
fi

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
exit ${RET_CODE}