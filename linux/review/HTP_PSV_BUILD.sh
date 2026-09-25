#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_PSV_BUILD.sh
# *
# *  Description:   Wrapper abstraction to start build executions and gather
# *                 build artifacts.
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
FLAVOR=${6}
BUILD_CLOBBER=${7}
BUILD_NUMBER=${8}
GERRIT_PROJECT=${9}
GERRIT_BRANCH=${10}
GERRIT_CHANGE_NUMBER=${11}
GERRIT_PATCHSET_NUMBER=${12}
GERRIT_REFSPEC=${13}
REPO_DOWNLOAD_TYPE=${14}
FRAMEWORK_ONLY=${15}
DEPENDS_ON=${16}
BUILD_OPTS=${17//null}

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/pipeline.lib"

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "PROJECT=${PROJECT}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "FLAVOR=${FLAVOR}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "BUILD_NUMBER=${BUILD_NUMBER}"
echo "GERRIT_PROJECT=${GERRIT_PROJECT}"
echo "GERRIT_BRANCH=${GERRIT_BRANCH}"
echo "GERRIT_CHANGE_NUMBER=${GERRIT_CHANGE_NUMBER}"
echo "GERRIT_PATCHSET_NUMBER=${GERRIT_PATCHSET_NUMBER}"
echo "GERRIT_REFSPEC=${GERRIT_REFSPEC}"
echo "REPO_DOWNLOAD_TYPE=${REPO_DOWNLOAD_TYPE}"
echo "FRAMEWORK_ONLY=${FRAMEWORK_ONLY}"
echo "DEPENDS_ON=${DEPENDS_ON}"
echo "BUILD_OPTS=${BUILD_OPTS}"

# Sanitize inputs
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)

# Environment checkups
df -l /u01/app/jenkins/builds &>/dev/null
if [ $? -eq 0 ]; then
    bail "shared drive /u01/app/jenkins/builds in not available"
fi

if [ "${FRAMEWORK_ONLY}" == "true" ]; then
    echo "INFO: Overwriting CAS_TARGET_HW=mdm9x28 to enable framework-only compilation"
    CAS_TARGET_HW="mdm9x28"
fi

# Calculate BASELINE_NAME
[ "${CAS_TARGET_HW}" != "generic" ] && PREFIX="-${CAS_TARGET_HW}"
BASELINE_NAME=${PROJECT}${PREFIX}-${BASE_VERSION}_PSV_${BUILD_NUMBER}

# Cleanup
header3 "Cleaning stage locations"
BASELINE_DOC_DIR=$(clean_document_drive "${RELEASE_ID}" ${BASELINE_NAME}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER} ${DRY_RUN})

# Change drop location if FRAMEWORK_ONLY build is in progress to avoid overrides
[ "${FRAMEWORK_ONLY}" == "true" ] && POSTFIX="-MIDDLEWARE"
BUILD_SHARE=$(clean_build_drive ${JOB_NAME}${POSTFIX}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER} ${DRY_RUN})

header1 "Calculated values"
echo "JOB_NAME=${JOB_NAME}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo ""

[[ "${RELEASE_ID}" =~ .*host.* ]] && host="_host"
BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/review/review${host}_build.sh"
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
MAX_RSYNC_TRIES=5

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${JOB_NAME} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${CAS_TARGET_HW} ${FLAVOR} ${BUILD_CLOBBER} ${GERRIT_PROJECT} ${GERRIT_BRANCH} ${GERRIT_CHANGE_NUMBER} ${GERRIT_PATCHSET_NUMBER} ${GERRIT_REFSPEC} ${REPO_DOWNLOAD_TYPE} ${FRAMEWORK_ONLY} ${DEPENDS_ON} ${BUILD_OPTS}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${JOB_NAME} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${CAS_TARGET_HW} ${FLAVOR} ${BUILD_CLOBBER} ${GERRIT_PROJECT} ${GERRIT_BRANCH} ${GERRIT_CHANGE_NUMBER} ${GERRIT_PATCHSET_NUMBER} ${GERRIT_REFSPEC} ${REPO_DOWNLOAD_TYPE} ${FRAMEWORK_ONLY} ${DEPENDS_ON} ${BUILD_OPTS}"
RET_CODE=$?

# Terminate if framework compilation was not enabled by BUILD_SCRIPT
if [ "${FRAMEWORK_ONLY}" == "true" ]; then
    [[ -f "${PROPERTIES_FILE}" ]] && properties=$(cat "${PROPERTIES_FILE}")
    echo "properties=$properties"
    pattern="(^|\s)FRAMEWORK_COMPILATION_ENABLED=true($|\s)"
    [[ ! "${properties}" =~ $pattern ]] && exit ${RET_CODE}
fi

if [[ "${RET_CODE}" -eq 0 ]]; then
    ARTIFACTS=(docs metrics)

    [[ "${PROJECT}" != "otp-host" ]] && [[ ! "${RELEASE_ID}" =~ .*framework.* ]] && [[ "${PROJECT}" != "otp-toolchain" ]] && ARTIFACTS+=(images)

    for ARTIFACT in "${ARTIFACTS[@]}"; do
        header1 "Trying to copy ${ARTIFACT}"
        if [[ -d "${WORKSPACE}/release/${ARTIFACT}" ]]; then
            if [ -z "${DRY_RUN}" ]; then
                header3 "create_dir_tree"
                echo "create_dir_tree ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release"
                create_dir_tree "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release"
                [ "${ARTIFACT}" == "images" ] && compress_images "${WORKSPACE}" ${DRY_RUN}

                RSYNC_TRY=1
                RSYNC_RET_CODE=1
                while [[ "${RSYNC_RET_CODE}" -gt 0 && "${RSYNC_TRY}" -le "${MAX_RSYNC_TRIES}" ]]; do
                    echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release 2>rsync_release_try_${RSYNC_TRY}.log"
                    rsync -av --no-o --no-g --delete "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release" 2>rsync_release_try_${RSYNC_TRY}.log
                    RSYNC_RET_CODE=$?
                    RSYNC_TRY=$((RSYNC_TRY + 1))
                done

                [[ ${RSYNC_RET_CODE} -gt 0 ]] && {
                    echo "Errors while trying to rsync to ${BUILD_SHARE}/release"
                    cat rsync_release_try_*.log
                }

                RET_CODE=$((RET_CODE + RSYNC_RET_CODE))
            fi
        fi
    done
else
    echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"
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

if [[ ! "${RELEASE_ID}" =~ .*host.* ]] && [[ "${CAS_TARGET_HW}" != "pc" ]] && [[ ! "${RELEASE_ID}" =~ .*framework.* ]]; then
    header1 "copying modem elf"
    copy_modem_elf "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"

    header1 "copying modem QShrink"
    copy_modem_qshrink "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"
    RET_CODE=$((RET_CODE + $?))

    header1 "copying bsp elf"
    copy_elfs "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"

    header1 "copying vmlinux"
    copy_vmlinux "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"
    RET_CODE=$((RET_CODE + $?))

    header1 "copying debug symbols"
    copy_debug_symbols "${WORKSPACE}" "${BUILD_SHARE}"
    RET_CODE=$((RET_CODE + $?))
else
    echo "Skip ELF storage"
fi

header1 "COPYING EVERYTHING ELSE"
FILES=(build_manifest.xml change-log.txt change-summary.txt otp_versions.txt repo_status xqcn_mcfg_versions.txt)
for FILE in "${FILES[@]}"; do
    FILE_COPY="${WORKSPACE}/${FILE}"
    if [ -z "${DRY_RUN}" ]; then
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BUILD_SHARE}"
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BASELINE_DOC_DIR}"
    fi
done

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
exit ${RET_CODE}
