#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: base_pd_build.sh
# *
# *  Description: script for automate OTP + ${PROJECT} builds ( PDs )
# *
# *
# *****************************************************************************
LOGFILE="`dirname $0`/`basename $0 | cut -d. -f1`.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee ${LOGFILE});

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

if [ "$#" -lt 6 ] || [ "$#" -gt 13 ]; then
    echo "Illegal number of parameters: $#"
    exit 1
fi

# COMMAND LINE PARAMETERS
export WORKSPACE=${1}
export PROJECT=${2}
export BASE_VERSION=${3}
export BASELINE_NAME=${4}
export OTP_BASELINE=${5}
export CAS_TARGET_HW=${6}
export FLAVOR=${7}
export UPDATE_BANNER=${8}
export BUILD_RPM=${9}
export BUILD_CLOBBER=${10}
export PUSH_RESULTS=${11}
export PREVIOUS_VERSION=${12}
export RELEASE_HOST=${13}
export RELEASE_ID=${14}

echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib
source ${WORKSPACE}/.launchers/linux/modem.lib

PROD_STR=$(check_and_get_prod_str ${FLAVOR})

if [ "${BUILD_RPM}" == "false" ] && [ "${PUSH_RESULTS}" == "true" ]; then
    echo "Building RPM is required to PUSH RESULTS"
    exit 1
fi

# SCRIPT VARIABLES
FRAMEWORK_MANIFEST_DIR="${WORKSPACE}/platform-framework/manifest"
HAL_MANIFEST_DIR="${WORKSPACE}/platform-hal/manifest"
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
MANIFESTS_DIR="${WORKSPACE}/.repo/manifests"
MODEM_DIR="${WORKSPACE}/package/qualcomm/qcom-modem"
RELEASE_DIR="${WORKSPACE}/release"

# Composed
BANNER_FILE="${RELEASE_DIR}/fs/devel/usr/bin/make_banner"

# BUILD VARIABLES
if [ "${PUSH_RESULTS}" == "true" ]; then
    export bld_version_number=`echo ${BASELINE_NAME} | rev | cut -d- -f1 | rev`
fi

export BUILD_INFO=${BASELINE_NAME}

echo "##################################################################"
echo "                               DETAILS"
echo
echo "Build description: "
echo
echo "WORKSPACE:            ${WORKSPACE}"
echo "PROJECT:              ${PROJECT}"
echo "BASE_VERSION:         ${BASE_VERSION}"
echo "BASELINE_NAME:        ${BASELINE_NAME}"
echo "PREVIOUS_BASELINE     ${PREVIOUS_BASELINE}"
echo "OTP_BASELINE:    	    ${OTP_BASELINE}"
echo "CAS_TARGET_HW:        ${CAS_TARGET_HW}"
echo "FLAVOR:               ${FLAVOR}"
echo "RELEASE_HOST:         ${RELEASE_HOST}"
echo "UPDATE_BANNER:        ${UPDATE_BANNER}"
echo "BUILD_RPM:            ${BUILD_RPM}"
echo "BUILD_CLOBBER:        ${BUILD_CLOBBER}"
echo "PUSH_RESULTS:         ${PUSH_RESULTS}"
echo "RELEASE_ID:           ${RELEASE_ID}"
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

# Repo Branch
MANIFEST_BRANCH="${CAS_TARGET_HW}-${BASE_VERSION}"

# Cleaning Previous Files
echo "Deleting previous contents..."
if [ ! -z "${WORKSPACE}" ]; then
    # Force bootstrap
    ERASE=('logs' '*.txt' '.build' 'platform' '.repo/' 'release-host')
    if [ "${BUILD_CLOBBER}" == "true" ]; then
        ERASE+=('*')    # Delete all contents but hidden ones
    fi

    for FILE in "${ERASE[@]}"; do
        echo "rm -rf ${WORKSPACE}/${FILE}"
        rm -rf ${WORKSPACE}/${FILE}
    done
fi

# Repo init
# Repo init
header1 "New Repository for ${MANIFEST_BRANCH} will be created"
repo_init ${PROJECT} ${MANIFEST_BRANCH}


# OTP Baseline to be used and previous ${PROJECT} available.
header2 "BASELINES TO BE USED"
if [ -z "${OTP_BASELINE}" ] ||  [ "${OTP_BASELINE}" == "-" ]; then
    OTP_BASELINE=$(get_latest_remote_baseline  mdm9x28 otp 2.y buic-scm:p1/project/otp/release-mdm9x28 )
fi
echo "OTP_BASELINE=${OTP_BASELINE}"

if [ -z "${PREVIOUS_VERSION}" ] || [ "${PREVIOUS_VERSION}" == "-" ]; then
    MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
    RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
    RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
    PREVIOUS_VERSION=$(get_latest_remote_baseline generic ${CAS_TARGET_HW} ${BASE_VERSION} ${RELEASE_REMOTE})
fi
echo "PREVIOUS_VERSION=${PREVIOUS_VERSION}"

# Configuration of platform version.
# This instruction modifies the platform manifest revision on the default.xml file.

header1 "${OTP_BASELINE} will be the baseline for this ${BASELINE_NAME} build"
echo "sed -i s/otp-.*$/${OTP_BASELINE}\"\>/g ${WORKSPACE}/.repo/manifests/default.xml"
sed -i s/otp-.*$/${OTP_BASELINE}\"\>/g ${MANIFESTS_DIR}/default.xml

#header2 "REESTABLISH MANIFEST_DIR STATUS"
#reestablish_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_BRANCH} ${PREVIOUS_VERSION}

header2 "FIRST REPO SYNC"
export PATH=$PATH:/usr/bin:/sbin
repo_sync

# Copying .repo/manifests/ to MATCH with .repo/project-manifest ( local-manifests )
header2 "MATCH WITH LOCAL-MANIFESTS"
echo ".repo/manifests/  MATCH -> .repo/project-manifest"
cp -v ${MANIFESTS_DIR}/* ${WORKSPACE}/.repo/project-manifest/

header2 "SECOND REPO SYNC"
repo_sync

# vcc-tcam exception
if [ "${PROJECT}" == "vcc-tcam" ]; then
header2 "ENABLING Overrides"
.repo/manifests/changePlatformOverrides.sh
fi

header2 "THIRD REPO SYNC"
repo_sync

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
echo "OTP_BASELINE=${OTP_BASELINE}" >> ${WORKSPACE}/${JOB_NAME}.properties
cat "${WORKSPACE}/${JOB_NAME}.properties"

header2 "CLOBBER WORK AREA"
if [ "${BUILD_CLOBBER}" == "false" ]; then

    echo "make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make clean ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
else
    export PATH=$PATH:/usr/bin:/sbin

    if [ -z "${RELEASE_HOST}" ] ||  [ "${RELEASE_HOST}" == "-" ]; then
    echo "make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
    make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
    fi

    echo "Specific OTP_HOST_VERSION will be used"
    echo "make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW} OTP_HOST_VERSION=${RELEASE_HOST}"
    make M=1 clobber ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW} OTP_HOST_VERSION=${RELEASE_HOST}

    RET_CODE=$?
    if [ ${RET_CODE} -ne 0 ]; then
        echo "ERROR: unable to commit results due to make clobber"
        exit ${RET_CODE}
    fi
fi

header2 "GENERATE CHANGE-LOG FILES"
generate_change_log ${WORKSPACE} ${PREVIOUS_VERSION}

header2 "Get manifesto"
echo "repo manifest -r  > build_manifest.xml"
repo manifest -r  > build_manifest.xml

header2 "MAKE pull and compile latest"
export PATH=$PATH:/usr/bin:/sbin

if [ -z "${RELEASE_HOST}" ] ||  [ "${RELEASE_HOST}" == "-" ]; then
echo "Latest release host will be used"
echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}
fi

echo "Specific OTP_HOST_VERSION will be used"
echo "make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW} OTP_HOST_VERSION=${RELEASE_HOST}"
make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW} OTP_HOST_VERSION=${RELEASE_HOST}
RET_CODE=$?

if [ ${RET_CODE} -eq 0 ]; then

   if [ "${UPDATE_BANNER}" == "true" ]; then
      header1 "UPDATING BANNER"
        if [ "${BUILD_CLOBBER}" == "false" ]; then
             # If conti-fs was nos built we won't have the correct timestap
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

        if [ ${RET_CODE} -eq 0 ]; then

            header2 "committing manifest"
            echo "> commit_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${RELEASE_DIR} ${BASELINE_NAME} ${PREVIOUS_VERSION} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
            commit_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${RELEASE_DIR}" "${BASELINE_NAME}" "${PREVIOUS_VERSION}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
            echo "> verify_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${PREVIOUS_VERSION} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
            verify_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${PREVIOUS_VERSION}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
            RET_CODE=$?

            header2 "COMMITTING RELEASE"
            echo ">commit_release ${WORKSPACE} ${RELEASE_DIR} ${BASELINE_NAME} ${PREVIOUS_VERSION} ${CAS_TARGET_HW}"
            commit_release "${WORKSPACE}" "${RELEASE_DIR}" "${BASELINE_NAME}" "${PREVIOUS_VERSION}" "${CAS_TARGET_HW}"

            if [ "${PUSH_RESULTS}" == "true" ]; then

                header2 "PUSHING MANIFEST"
                push_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_REMOTE} ${BASELINE_NAME} ${PREVIOUS_VERSION} ${RELEASE_ID} ${PUSH_RESULTS}
                verify_reference ${MANIFESTS_DIR} ${MANIFEST_REMOTE} ${BASELINE_NAME}
                [ $? -ne 0 ] && echo "ERROR: unable to find manifest reference" && exit ${RET_CODE}

                header2 "PUSHING RELEASE"
                push_release ${WORKSPACE} ${RELEASE_DIR} ${RELEASE_REMOTE} ${BASELINE_NAME}
                verify_reference ${RELEASE_DIR} ${RELEASE_REMOTE} ${BASELINE_NAME}
                [ $? -ne 0 ] && echo "ERROR: unable to find release reference" && exit ${RET_CODE}
            fi
        else
            echo "ERROR: unable to commit results due to multiple kernel failure"
            exit ${RET_CODE}
        fi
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

echo "Moving to ${WORKSPACE}"
cd ${WORKSPACE}

r2 "SAVE versions"
PD_BUILD_VERSION=`git --git-dir=${RELEASE_DIR}/.git log | grep -i vcc-tcam- | head -n1 | sed -e 's/^[ \t]*//' | cut -d " " -f1`
LAST_REL_DATE=`git --git-dir=${MANIFESTS_DIR}/.git log origin/${PREVIOUS_VERSION} -1 --format=%ad`
NAD_CAS_MODEM_STRING=`git --git-dir=${MODEM_DIR}/.git describe`
echo "VCC_TCAM_VERSION=${PD_BUILD_VERSION}" | tee ${WORKSPACE}/vcc-tcam_versions.txt
echo "NAD_CAS_MODEM_STRING=${NAD_CAS_MODEM_STRING}" | tee ${WORKSPACE}/vcc-tcam_versions.txt
echo "PREVIOUS_VERSION=${PREVIOUS_VERSION}" | tee -a ${WORKSPACE}/vcc-tcam_versions.txt
echo "PREV_REL_DATE=${LAST_REL_DATE}" | tee -a ${WORKSPACE}/vcc-tcam_versions.txt

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
