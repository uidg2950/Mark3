#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2020-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_BASE_DOCUMENTATION
# *
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins environment
WORKSPACE=${1}
RELEASE_ID=${2}
BASELINE_NAME=${3}
PREVIOUS_BASELINE=${4}
PUSH_RESULTS=${5}
BUILD_LOG_URL=${6}
POINT_RELEASE=${7}
FLAVOR=${8}

echo "Import library .launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

# Sanitize inputs
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)

# Parse environment variables
BUILD_SHARE="/u01/app/jenkins/builds/DSU/${JOB_NAME}"
BASELINE_DOC_DIR="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}"
BASELINE_API_DIR="${BASELINE_DOC_DIR}/include"
PREVIOUS_API_DIR="/u01/app/jenkins/documents/${RELEASE_ID}/${PREVIOUS_BASELINE}/include"

BASELINE_BLD_SDK_DIR="${BUILD_SHARE}/sdk/"
BASELINE_BLD_PDK_DIR="${BUILD_SHARE}/pdk/"


if [ ! -d ${BASELINE_DOC_DIR} ]; then
    bail "${BASELINE_DOC_DIR} does not exist"
fi

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "PUSH_RESULTS=${PUSH_RESULTS}"
echo "BASELINE_API_DIR=${BASELINE_API_DIR}"
echo "PREVIOUS_API_DIR=${PREVIOUS_API_DIR}"
echo "POINT_RELEASE=${POINT_RELEASE}"
echo "FLAVOR=${FLAVOR}"

header1 "Calculated values"
echo "JOB_NAME=${JOB_NAME}"
echo "BUILD_SHARE=${BUILD_SHARE}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo ""

if [ "${RELEASE_ID}" != "otp-1.y" ] && \
   [ "${RELEASE_ID}" != "otp-ipth-1.y" ] && \
   [ "${RELEASE_ID}" != "otp-1.30.2.y" ]; then
    # This creates a file which is used by build_documentation below
    TABLE_SCRIPT="${WORKSPACE}/.launchers/jenkins_form_table.py"
    header1 "Creating html doc"
    echo "python3 ${TABLE_SCRIPT} ${WORKSPACE} ${RELEASE_ID}"
    python3  ${TABLE_SCRIPT} ${WORKSPACE} ${RELEASE_ID}
    RET_CODE=$?

    if [ "${RET_CODE}" -eq 0 ]; then
        header1 "Copying docs directory"
        if [ -f "${WORKSPACE}/all_packages.html" ]; then
            mv "${WORKSPACE}/all_packages.html" "${WORKSPACE}/package/conti/conti-tp-common/sdk-doc"
        fi
    else
        echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"
    fi
fi

BUILD_SCRIPT="${WORKSPACE}/.launchers/linux/build_documentation.sh"
header1 "Creating api docs"
echo "bash ${BUILD_SCRIPT} ${WORKSPACE} ${BASELINE_API_DIR} ${PREVIOUS_API_DIR} ${WORKSPACE} ${RELEASE_ID} ${BASELINE_NAME} ${PUSH_RESULTS} ${POINT_RELEASE} ${FLAVOR}"
bash ${BUILD_SCRIPT} ${WORKSPACE} ${BASELINE_API_DIR} ${PREVIOUS_API_DIR} ${WORKSPACE} ${RELEASE_ID} ${BASELINE_NAME} ${PUSH_RESULTS} ${POINT_RELEASE} ${FLAVOR}
RET_CODE=$?

# Make it available to the document directory as build_documentation only makes it available to the http server
if [ "${RET_CODE}" -eq 0 ]; then
    header1 "Copying docs directory"
    if [ -d "${WORKSPACE}/docs" ]; then
        cp -rv "${WORKSPACE}/docs"  "${BASELINE_DOC_DIR}"
    fi
else
    echo "Skip copying build artifacts due to RET_CODE=${RET_CODE}"

    # Remove Integration artifacts
    if [ -e "${WORKSPACE}/package/conti/conti-tp-common/sdk-doc/all_packages.html" ]; then
        rm "${WORKSPACE}/package/conti/conti-tp-common/sdk-doc/all_packages.html"
    fi
fi

header1 "Creating SDK"
if [ "${RELEASE_ID}" != "otp-1.y" ] && [ "${RET_CODE}" -eq 0 ]; then
    pushd ${WORKSPACE}
    mkdir -p "${BASELINE_BLD_SDK_DIR}" --verbose

    # TODO: add CAS_TARGET_HW so it can be build from scratch
    echo "make sdk ${PROD_STR}"
    make sdk ${PROD_STR}
    RET_CODE=$((RET_CODE + $?))

    SDK_TARBALLS=(sdk.tar.gz sdk-internal.tar.gz toolchain.tar.gz otp-host.tar.gz sdk_signed.tar.gz conti-signed-images.tar.gz)
    for tarball in "${SDK_TARBALLS[@]}"; do
        tarball_path="${WORKSPACE}/${tarball}"
        if [ -f ${tarball_path} ]; then
            echo "${DRY_RUN:+[DRY RUN] }rsync -av --no-o --no-g --progress ${tarball_path} ${BASELINE_BLD_SDK_DIR}"
            if [ -z "${DRY_RUN}" ]; then
                rsync -av --no-o --no-g --progress "${tarball_path}" "${BASELINE_BLD_SDK_DIR}"

                # Clean local artifacts
                [ -f "${tarball_path}" ] && rm -fv "${tarball_path}"
            fi
        else
            echo "Warning: ${tarball_path} cannot be found"
        fi
    done
    popd
else
    echo "Skip SDK and TOOLCHAIN creation: RET_CODE=${RET_CODE}"
fi

header1 "Create PDK"
if false; then
    pushd ${WORKSPACE}
    mkdir -p "${BASELINE_BLD_PDK_DIR}" --verbose

    # TODO: check for other CAS_TARGET_HW
    echo "make pdk ${PROD_STR} CAS_TARGET_HW=mdm9x28"
    make pdk ${PROD_STR} CAS_TARGET_HW=mdm9x28

    RET_CODE=$?

    echo "${DRY_RUN:+[DRY RUN] }rsync -av --no-o --no-g --progress ${WORKSPACE}/PDK-*.tar ${BASELINE_BLD_PDK_DIR}"
    if [ -z "${DRY_RUN}" ]; then
        rsync -av --no-o --no-g --progress ${WORKSPACE}/PDK-*.tar ${BASELINE_BLD_PDK_DIR}

        # Clean local artifacts
        rm -fv ${WORKSPACE}/PDK-*.tar
    fi

    # If otp-host file exists copy it as well
    if [ -e "${WORKSPACE}/otp-host.tar.gz" ]; then
        echo "${DRY_RUN:+[DRY RUN] }cp -v otp-host.tar.gz ${BASELINE_BLD_PDK_DIR}"
        if [ -z "${DRY_RUN}" ]; then
            cp -v otp-host.tar.gz ${BASELINE_BLD_PDK_DIR}
        fi
        rm -fv otp-host.tar.gz
    else
        echo "Toolchain file does not exist, problem?"
    fi
    popd
else
    echo "Skip PDK creation"
fi

header1 "Count lines of code"
CLOC_SCRIPT="${WORKSPACE}/.launchers/count_lines_of_code.py"
echo "python3 ${CLOC_SCRIPT}"
python3 "${CLOC_SCRIPT}"
RET_CODE=$?

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
