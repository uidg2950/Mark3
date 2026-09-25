#!/bin/bash
# ******************************************************************************
# *   Copyright (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: sdk_zip_bundle.sh
# *
# *   Description: Creating a zip file from the bundle directory
# *
# ******************************************************************************

LOGFILE="$(dirname "$0")/$(basename "$0" | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

# Command line parameters
export WORKSPACE=${1}               # /u01/app/jenkins/workspace/Telematics/SDK-CONSTRUCTOR
export PROJECT=${2}                 # otp
export BASE_VERSION=${3}            # thick-3.y
export CAS_TARGET_HW=${4}           # sa515m
export RELEASE_ID=${5}              # otp-sa515m-thick-sdk-constructor-3.y
export BASELINE_VERSION=${6}        # otp-sa515m-thick-3.1.2.31
export JOB_NAME=${7}                # job_name for properties files

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/pipeline.lib"
source "${WORKSPACE}/.launchers/linux/artifactory.lib"

# Check - Parameters
if [ "$#" -lt 5 ] || [ "$#" -gt 7 ]; then
    bail "Illegal number of parameters: $#"
fi

# Sanitize inputs
RELEASE_ID_SDK="${RELEASE_ID}"
RELEASE_ID="${RELEASE_ID_SDK//sdk-constructor-/''}"

#Script variables
SDK_PACKAGES_PATH="/u01/app/jenkins/documents/sdk_packages/${BASELINE_VERSION}"
SDK_BUNDLE_ZIP="tp_sdk_${BASELINE_VERSION}_pkg.zip"
SDK_BUNDLE_PKG="tp_sdk_${PROJECT}-${CAS_TARGET_HW}-${BASE_VERSION}_pkg"
SDK_BUNDLE_HASH="tp_sdk_${BASELINE_VERSION}_pkg_MD5.txt"
SDK_DIR="/u01/app/jenkins/releases/${RELEASE_ID}/${BASELINE_VERSION}-devel/sdk"
PROPERTIES_FILE="${WORKSPACE}/${JOB_NAME}.properties"
RET_CODE=0

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "WORKSPACE:            ${WORKSPACE}"
echo "PROJECT:              ${PROJECT}"
echo "BASE_VERSION:         ${BASE_VERSION}"
echo "CAS_TARGET_HW:        ${CAS_TARGET_HW}"
echo "RELEASE_ID:           ${RELEASE_ID}"
echo "BASELINE_VERSION:     ${BASELINE_VERSION}"
echo ""
echo "SDK_BUNDLE_PKG:       ${SDK_BUNDLE_PKG}"
echo "SDK_BUNDLE_ZIP:       ${SDK_BUNDLE_ZIP}"
echo "SDK_BUNDLE_HASH:      ${SDK_BUNDLE_HASH}"
echo "SDK_PACKAGES_PATH:    ${SDK_PACKAGES_PATH}"

# Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"

    header2 "PROMOTE ENV VARIABLES"
    echo "Promoting to: ${PROPERTIES_FILE}"
    echo "RELEASE_ID=${RELEASE_ID}"                 | tee "${PROPERTIES_FILE}"
    echo "BASELINE_VERSION=${BASELINE_VERSION}"     | tee -a "${PROPERTIES_FILE}"
    echo "SDK_BUNDLE_PKG=${SDK_BUNDLE_PKG}"         | tee -a "${PROPERTIES_FILE}"
    echo "SDK_BUNDLE_ZIP=${SDK_BUNDLE_ZIP}"         | tee -a "${PROPERTIES_FILE}"
    echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
}

trap on_exit EXIT


if [[ ! -d "${SDK_PACKAGES_PATH}/${SDK_BUNDLE_PKG}" ]]; then
    bail "Bundle not found at ${SDK_PACKAGES_PATH}/${SDK_BUNDLE_PKG}"
fi

# Including Signed Images
if [[ "${BASELINE_VERSION}" =~ conmod-sa515m ]] || [[ "${BASELINE_VERSION}" =~ sa515m-thick ]]; then
    #  Replacing sdk.tar.gz & Adding conti-signed-images.tar.gz
    if [[ -f "${SDK_DIR}/sdk_signed.tar.gz" ]] && [[ -f "${SDK_DIR}/conti-signed-images.tar.gz" ]]; then
        echo "> replacing sdk.tar.gz by the signed version"
        rsync --stats --checksum "${SDK_DIR}/sdk_signed.tar.gz" "${SDK_PACKAGES_PATH}/${SDK_BUNDLE_PKG}/sdk/sdk.tar.gz"
        [ ${RET_CODE} -ne 0 ] && bail "Unable to copy signed version of sdk.tar.gz"

        echo "> Adding conti-signed-images.tar.gz as part of the bundle zip"
        rsync --stats --checksum "${SDK_DIR}/conti-signed-images.tar.gz" "${SDK_PACKAGES_PATH}/${SDK_BUNDLE_PKG}/sdk"
        [ ${RET_CODE} -ne 0 ] && bail "Unable to copy conti-signed-images.tar.gz"
    fi
fi

header1 "Creating ${SDK_BUNDLE_ZIP}"
pushd "${SDK_PACKAGES_PATH}"
    if [[ -f "${SDK_BUNDLE_ZIP}" ]]; then
        echo "Removing existing ${SDK_BUNDLE_ZIP}"
        rm -f "${SDK_BUNDLE_ZIP}"
    fi
    echo "zip -r ${SDK_BUNDLE_ZIP} ${SDK_BUNDLE_PKG}"
    zip -r "${SDK_BUNDLE_ZIP}" "${SDK_BUNDLE_PKG}"
    RET_CODE=$((RET_CODE + $?))
    [ ${RET_CODE} -ne 0 ] && bail "Unable to create the ${SDK_BUNDLE_ZIP} file"

    echo "Generating hash file"
    if [[ -f "${SDK_BUNDLE_HASH}" ]]; then
        echo "Removing ${SDK_BUNDLE_HASH}"
        rm -f "${SDK_BUNDLE_HASH}"
    fi
    md5value=$(md5sum "${SDK_BUNDLE_ZIP}" | cut -d ' ' -f1)
    echo "Hash      : ${md5value}" | tee "${SDK_BUNDLE_HASH}"
    echo "Algorithm : MD5" | tee -a "${SDK_BUNDLE_HASH}"
popd

header1 "Uploading zip and hash to artifactory"
ARTIFACTS="${SDK_BUNDLE_ZIP} ${SDK_BUNDLE_HASH}"
upload_artifacts "${SDK_PACKAGES_PATH}" "${RELEASE_ID_SDK}" "${BASELINE_VERSION}" "${ARTIFACTS}" ""

echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #

