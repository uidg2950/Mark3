#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2022-2024 Continental Automotive Systems, Inc., all rights reserved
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
FLAVOR=${6}
NEW_VERSION=${7}
PREVIOUS_BASELINE=${8}
MODEM_TAG=${9}
BUILD_CLOBBER=${10}
BUILD_RPM=${11}
UPDATE_BANNER=${12}
PUSH_RESULTS=${13}
BUILD_NUMBER=${14}
POINT_RELEASE=${15}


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
echo "FLAVOR=${FLAVOR}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "BUILD_NUMBER=${BUILD_NUMBER}"
echo "NEW_VERSION=${NEW_VERSION}"
echo "MODEM_TAG=${MODEM_TAG}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "BUILD_RPM=${BUILD_RPM}"
echo "UPDATE_BANNER=${UPDATE_BANNER}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "POINT_RELEASE=${POINT_RELEASE}"


# Sanitize inputs
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)

# Environment checkups
check_release_drive || bail "shared drive /u01/app/jenkins/releases/ in not available"

# FIXME: Workaround for conmod-sa515m-3.y hosted in OTP Repositories
PROJECT_NEST="${PROJECT}"
[[ ${RELEASE_ID} =~ conmod-sa515m ]] && PROJECT_NEST="otp"

# Calculate BASELINE_NAME
if [[ "${NEW_VERSION}" == "-" ]] || [[ -z "${NEW_VERSION}" ]]; then
    [[ "${PUSH_RESULTS}" == "true" ]] && bail "NEW_VERSION parameter needs to be set if pushing results"
    [[ "${POINT_RELEASE}" == "true" ]] && bail "NEW_VERSION parameter needs to be set for a point release"

    if [[ "${CAS_TARGET_HW}" != "generic" ]] && [[ ! "${RELEASE_ID}" =~ otp-oss.* ]]; then
        PREFIX="-${CAS_TARGET_HW}"
    fi

    # This is a Daily Build
    BASELINE_NAME="${PROJECT}${PREFIX}-${BASE_VERSION}_JENKINS_${BUILD_NUMBER}"

else
    if [[ "${PUSH_RESULTS}" == "true" ]]; then
        [[ "${POINT_RELEASE}" == "true" ]] && bail "PUSH_RESULT must be false for a point release"
        # This is a New Baseline
        BASELINE_NAME="${NEW_VERSION}"
    else
        [[ "${POINT_RELEASE}" != "true" ]] && bail "POINT_RELEASE must be set for a point release"
        # This is a Point Release
        BASELINE_NAME="${NEW_VERSION}"
    fi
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
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${MODEM_TAG} ${BUILD_NUMBER} ${RELEASE_ID} ${POINT_RELEASE}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS} ${MODEM_TAG} ${BUILD_NUMBER} ${RELEASE_ID} ${POINT_RELEASE}"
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

    header1 "copying tz images"
    copy_trustzone "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"
    RET_CODE=$((RET_CODE + $?))

    header1 "copying elf"
    copy_elfs "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"

    header1 "copying vmlinux"
    copy_vmlinux "${WORKSPACE}" "${BUILD_SHARE}" "${DRY_RUN}"
    RET_CODE=$((RET_CODE + $?))

    header1 "copying debug symbols"
    copy_debug_symbols "${WORKSPACE}" "${BUILD_SHARE}"
    RET_CODE=$((RET_CODE + $?))

    ARTIFACTS=$(ls ./*.tar.gz 2>/dev/null)

    # In case of Point Releases baseline the images have to be saved.
    if [[ "${PUSH_RESULTS}" == "true" ]] || [[ "${POINT_RELEASE}" == "true" ]]; then
        header1 "upload artifacts"
        upload_artifacts "${WORKSPACE}" "${RELEASE_ID}" "${BASELINE_NAME}" "${ARTIFACTS}" "${DRY_RUN}"
        KERNEL_AMEND_MSM_SCRIPT="${WORKSPACE}/.launchers/conmod-cm/artifacts/delivery-artifact-collector.sh"
        echo "bash ${KERNEL_AMEND_MSM_SCRIPT} --workspace ${WORKSPACE} --release_id ${RELEASE_ID} --baseline_name ${BASELINE_NAME}"
        bash ${KERNEL_AMEND_MSM_SCRIPT} --workspace ${WORKSPACE} --release_id ${RELEASE_ID} --baseline_name ${BASELINE_NAME}
    fi
else
    echo "Skip ELF storage"
fi

header1 "COPYING EVERYTHING ELSE"
FILES=(build_manifest.xml change-log.txt change-summary.txt otp_versions.txt repo_audit xqcn_mcfg_versions.txt)
for FILE in "${FILES[@]}"; do
    FILE_COPY=${WORKSPACE}/${FILE}
    if [ -z "${DRY_RUN}" ]; then
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BUILD_SHARE}"
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BASELINE_DOC_DIR}"
    fi
done

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
exit ${RET_CODE}
