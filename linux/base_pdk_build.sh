#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: base_pdk_build.sh
# *
# *  Description:
# *
# *
# *****************************************************************************
LOGFILE="`dirname $0`/`basename $0 | cut -d. -f1`.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee ${LOGFILE});

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

if [ "$#" -lt 6 ] || [ "$#" -gt 10 ]; then
    echo "Illegal number of parameters: $#"
    exit 1
fi

# COMMAND LINE PARAMETERS
export WORKSPACE=${1}
export PROJECT=${2}
export BASE_VERSION=${3}
export BASELINE_NAME=${4}
export PREVIOUS_BASELINE=${5}
export CAS_TARGET_HW=${6}
export FLAVOR=${7}
export UPDATE_BANNER=${8}
export BUILD_RPM=${9}
export BUILD_CLOBBER=${10}
export PUSH_RESULTS=${11}

echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/modem.lib

if [ "${BUILD_RPM}" == "false" ] && [ "${PUSH_RESULTS}" == "true" ]; then
    echo "Building RPM is required to PUSH RESULTS"
    exit 1
fi

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

# SCRIPT VARIABLES
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"
HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
MODEM_DIR="${WORKSPACE}/package/qualcomm/qcom-modem"
RELEASE_DIR="${WORKSPACE}/release"

# Composed
BANNER_FILE=$(find ${WORKSPACE}/release -name make_banner -print -quit)

# BUILD VARIABLES
if [ "${PUSH_RESULTS}" == "true" ]; then
    export bld_version_number=`echo ${BASELINE_NAME} | rev | cut -d- -f1 | rev`
fi

export BUILD_INFO=${BASELINE_NAME}
QCOM_VERSION_FILE=$(get_qcom_version_file ${CAS_TARGET_HW} ${MODEM_DIR})

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "WORKSPACE:            ${WORKSPACE}"
echo "PROJECT:              ${PROJECT}"
echo "BASE_VERSION:         ${BASE_VERSION}"
echo "BASELINE_NAME:        ${BASELINE_NAME}"
echo "PREVIOUS_BASELINE:    ${PREVIOUS_BASELINE}"
echo "CAS_TARGET_HW:        ${CAS_TARGET_HW}"
echo "FLAVOR:               ${FLAVOR}"
echo "UPDATE_BANNER:        ${UPDATE_BANNER}"
echo "BUILD_RPM:            ${BUILD_RPM}"
echo "BUILD_CLOBBER:        ${BUILD_CLOBBER}"
echo "PUSH_RESULTS:         ${PUSH_RESULTS}"
echo ""
echo "RELEASE_DIR:          ${RELEASE_DIR}"
echo "MANIFEST_DIR:         ${MANIFESTS_DIR}"
echo "MODEM_DIR:            ${MODEM_DIR}"
echo "BANNER_FILE:          ${BANNER_FILE}"
echo
echo "bld_version_number=${bld_version_number}"
echo


header1 "BUILD AREA"
echo "Moving to: ${WORKSPACE}"
cd ${WORKSPACE}

echo "Deleting previous contents"
if [ ! -z "${WORKSPACE}" ]; then
    # Force bootstrap
    ERASE+=('*')    # Delete all contents but hidden ones
    if [ "${BUILD_CLOBBER}" == "true" ]; then
        ERASE+=('.build')
    fi

    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf ${WORKSPACE}/${FILE}
    done
fi

header1 "COPY AND EXTRACT PLATFORM PDK"
PDK_SHARE="/u01/app/jenkins/builds/DSU/HTP-APP-MDM9X28-2Y-BUILD/pdk"
if [ ! -d ${PDK_SHARE} ]; then
    echo "PDK directory is not available"
    exit 1
fi
cp -v ${PDK_SHARE}/*.tar "${WORKSPACE}"
pdk_target=$(find "${WORKSPACE}" -type f -name '*.tar' -print -quit)
tar -xvf "${pdk_target}"
bash extract.sh

if [ "${BUILD_RPM}" == "true" ]; then
    header2 "ENABLING RPM"
    enable_rpm ${WORKSPACE}
else
    header2 "DISABLING RPM"
    disable_rpm ${WORKSPACE}
fi

header2 "PROMOTE ENV VARIABLES"
echo "Promoting to: ${WORKSPACE}/${JOB_NAME}.properties"
echo "BASELINE_NAME=${BASELINE_NAME}"         >  ${WORKSPACE}/${JOB_NAME}.properties
echo "BUILD_FILES_URL=${WORKSPACE}"           >> ${WORKSPACE}/${JOB_NAME}.properties
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" >> ${WORKSPACE}/${JOB_NAME}.properties
cat "${WORKSPACE}/${JOB_NAME}.properties"

header2 "CLOBBER WORK AREA"
if [ "${BUILD_CLOBBER}" == "false" ]; then
    echo "make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
else
    export PATH=$PATH:/usr/bin:/sbin
    echo "make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
    RET_CODE=$?
    if [ ${RET_CODE} -ne 0 ]; then
        echo "ERROR: unable to commit results due to make clobber"
        exit ${RET_CODE}
    fi
fi

header2 "MAKE pull and compile latest"
export PATH=$PATH:/usr/bin:/sbin
echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
RET_CODE=$?

header2 "Populate package list"
PACKAGES=$(get_package_list ${WORKSPACE})
echo "PACKAGES=${PACKAGES}" | tee -a ${WORKSPACE}/${JOB_NAME}.properties

if [ ${RET_CODE} -eq 0 ]; then
    if [ "${UPDATE_BANNER}" == "true" ]; then
        if [ "${BUILD_CLOBBER}" == "false" ]; then
            # If conti-fs was nos built we won't have the correct timestamp
            echo "make conti-fs ${PROD_STR}"
            make conti-fs ${PROD_STR}
        fi
        echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}"
        bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} DEVEL false ${PROD_STR}
    fi

    header2 "MAKE image"
    export PATH=$PATH:/usr/bin:/sbin
    echo "make image ${PROD_STR} V=1"
    make image ${PROD_STR} V=1
    RET_CODE=$?

    if [ ${RET_CODE} -eq 0 ]; then
        # In some cases, when changes in the kernel are applied, multiple kernel
        # version will be detected and cause warning during compilation and run
        # time.
        header2 "check for multiple kernel presence"
        check_multiple_kernel ${WORKSPACE} ${CAS_TARGET_HW} ${FLAVOR}
        RET_CODE=$?
    else
        echo "ERROR: unable to commit results due to 'make image' ret_code=${RET_CODE}"
        exit ${RET_CODE}
    fi
    echo "Moving to ${WORKSPACE}"
    cd ${WORKSPACE}
else
    echo "ERROR: unable to commit results due to 'make' ret_code=${RET_CODE}"
    exit ${RET_CODE}
fi


header2 "SAVE versions"
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}" | tee -a ${WORKSPACE}/otp_versions.txt

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
