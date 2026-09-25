#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_BASE_PDK_BUILD.sh
# *
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins environment
BASE_VERSION=${BASE_VERSION}
BUILD_CLOBBER=${BUILD_CLOBBER}
BUILD_NUMBER=${BUILD_NUMBER}
BUILD_RPM=${BUILD_RPM}
CAS_TARGET_HW=${CAS_TARGET_HW}
FLAVOR=${FLAVOR}
JOB_NAME=${JOB_NAME}
NEW_VERSION=${NEW_VERSION}
PREVIOUS_BASELINE=${PREVIOUS_BASELINE}
PROJECT=${PROJECT}
PUSH_RESULTS=${PUSH_RESULTS}
RELEASE_ID=${RELEASE_ID}
UPDATE_BANNER=${UPDATE_BANNER}
WORKSPACE=${WORKSPACE}

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/pipeline.lib

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "PROJECT=${PROJECT}"
echo "BASE_VERSION=${BASE_VERSION}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "FLAVOR=${FLAVOR}"
echo "BUILD_CLOBBER=${BUILD_CLOBBER}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "BUILD_RPM=${BUILD_RPM}"
echo "UPDATE_BANNER=${UPDATE_BANNER}"

if [ "${NEW_VERSION}" == "-" ] || [ -z "${NEW_VERSION}" ]; then
    if [ "${PUSH_RESULTS}" == "true" ]; then
        bail "NEW_VERSION parameter needs to be set if pushing results"
    fi

    [ "${CAS_TARGET_HW}" != "generic" ] && PREFIX="-${CAS_TARGET_HW}"
    BASELINE_NAME=${PROJECT}${PREFIX}-${BASE_VERSION}_JENKINS_${BUILD_NUMBER}
else
    if [ "${PUSH_RESULTS}" != "true" ]; then
        bail "PUSH_RESULTS needs to be set if NEW_VERSION is set"
    fi
    BASELINE_NAME=${NEW_VERSION}
fi

export BASELINE_DOC_DIR="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}"
if [ -d "${BASELINE_DOC_DIR}" ] && [ ! -z "${BASELINE_NAME}" ]; then
    header1 "CLEANING BASELINE_DOC_DIR"
    echo "Cleaning area for ${BASELINE_DOC_DIR}"
    ERASE=$(ls -1 ${BASELINE_DOC_DIR})
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${BASELINE_DOC_DIR}/${FILE}"
        rm -rf ${BASELINE_DOC_DIR}/${FILE}
    done
fi
mkdir -p ${BASELINE_DOC_DIR} --verbose

export BUILD_SHARE="/u01/app/jenkins/builds/DSU/${JOB_NAME}"
if [ -d "${BUILD_SHARE}" ] && [ ! -z ${JOB_NAME} ]; then
    header1 "CLEANING BUILD_SHARE"
    echo "Cleaning area for ${BUILD_SHARE}"
    ERASE=$(ls -1 ${BUILD_SHARE})
    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${BUILD_SHARE}/${FILE}"
        rm -rf ${BUILD_SHARE}/${FILE}
    done
else
    mkdir -p ${BUILD_SHARE} --verbose
fi

BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/base_pdk_build.sh"

# Check for SSH connection
check_remote_availability localhost || bail "SSH connection is not available"

header1 "START BUILD"
RET_CODE=0
echo "ssh -tt localhost \"bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS}\""
ssh -tt localhost "bash ${BUILD_SCRIPT} ${WORKSPACE} ${PROJECT} ${BASE_VERSION} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${CAS_TARGET_HW} ${FLAVOR} ${UPDATE_BANNER} ${BUILD_RPM} ${BUILD_CLOBBER} ${PUSH_RESULTS}"
RET_CODE=$?

if [ "${RET_CODE}" -eq 0 ]; then
    ARTIFACTS=(metrics docs images)
    for ARTIFACT in "${ARTIFACTS[@]}"; do
        header1 "Copying ${ARTIFACT}"
        if [ -d "${WORKSPACE}/release/${ARTIFACT}" ]; then
            echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/release/${ARTIFACT} ${BUILD_SHARE}/release"
            rsync -av --no-o --no-g --delete "${WORKSPACE}/release/${ARTIFACT}" "${BUILD_SHARE}/release"
        else
            echo "Directory ${WORKSPACE}/release/${ARTIFACT} is not available"
        fi
    done
else
    echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"
fi

header1 "copying logs"
if [ -d "${WORKSPACE}/logs" ]; then
    echo "rsync -av --no-o --no-g --delete --exclude=\".*\" ${WORKSPACE}/logs ${BUILD_SHARE}"
    rsync -av --no-o --no-g --delete --exclude=".*" "${WORKSPACE}/logs" "${BUILD_SHARE}"
else
    echo "Directory ${WORKSPACE}/logs is not available"
fi

header1 "COPYING include dir"
INCLUDE_DIR="${WORKSPACE}/release/fs/devel/opt/conti/include"
if [ -d "${INCLUDE_DIR}" ]; then
    echo "rsync -av --no-o --no-g --delete ${INCLUDE_DIR} ${BASELINE_DOC_DIR}"
    rsync -av --no-o --no-g --delete "${INCLUDE_DIR}" "${BASELINE_DOC_DIR}"
else
    echo "Directory ${INCLUDE_DIR} does not exist"
fi

if [[ ! "${RELEASE_ID}" =~ .*host.* ]] && [[ "${CAS_TARGET_HW}" != "pc" ]]; then
    header1 "COPYING MODEM ELF"
    MODEM_COMPRESSED_ELF="modem_elf.tar.gz"
    MODEM_ELF_DIR="${WORKSPACE}/package/qualcomm/qcom-modem/modem_proc/build/ms"

    pushd ${MODEM_ELF_DIR}
    MODEM_ELF_FILES=($(find . -iname '*.elf'))
    if [ -e "${MODEM_ELF_FILES[0]}" ]; then
        echo "tar -czf ${WORKSPACE}/${MODEM_COMPRESSED_ELF} ${MODEM_ELF_FILES[@]}"
        tar -czf "${WORKSPACE}/${MODEM_COMPRESSED_ELF}" "${MODEM_ELF_FILES[@]}"

        if [ -z "${DRY_RUN}" ]; then
            echo "cp -rv ${WORKSPACE}/${MODEM_COMPRESSED_ELF} ${BUILD_SHARE}"
            cp -rv "${WORKSPACE}/${MODEM_COMPRESSED_ELF}" "${BUILD_SHARE}"
        fi
    else
        echo "No files available for ELF storage"
    fi
    popd
fi

header1 "COPYING EVERYTHING ELSE"
FILES=(build_manifest.xml change-log.txt change-summary.txt otp_versions.txt)
for FILE in "${FILES[@]}"; do
    FILE_COPY=${WORKSPACE}/${FILE}
    if [ -z "${DRY_RUN}" ]; then
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BUILD_SHARE}"
        [ -f "${FILE_COPY}" ] && cp -vf "${FILE_COPY}" "${BASELINE_DOC_DIR}"
    fi
done

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
