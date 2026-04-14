#!/usr/bin/env bash
# *****************************************************************************
# *
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: build_update_package.sh
# *
# *   Description:
# *     Intended to follow the steps involving the update package creation.
# *     After build_app.sh completes and test.cov images are generated
# *     this script is responsible to create a delta between the images
# *     with a single change in the banner file to update the string with a
# *     custom value
# *
# *****************************************************************************
LOGFILE="`dirname $0`/`basename $0 | cut -d. -f1`.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee $LOGFILE);

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"
if [ "$#" -ne 5 ]; then
    echo "Illegal number of parameters"
    echo "USAGE: `basename $0` WORKSPACE BUILD_DIR PREVIOUS_BUILD CAS_TARGET_HW"
    exit 1
fi

# COMMAND-LINE ARGUMENTS
WORKSPACE=$1
BUILD_DIR=$2
PREVIOUS_BUILD=$3
CAS_TARGET_HW=$4
PREVIOUS_BANNER=$5

echo "Importing ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

# ENVIRONMENT VARIABLES (JENKINS)
if [ "${PREVIOUS_BUILD}" == "bullseye" ]; then
    BASELINE_NAME="${BASELINE_NAME}-BE"
else
    BASELINE_NAME=${BASELINE_NAME}
fi

# LOCAL VARIABLES
PLATFORM_SCRIPTS="${WORKSPACE}/tools/platform"
MAIN_DIR="${WORKSPACE}/project/${CAS_TARGET_HW}/scripts"
INNOPATH_BASE="/u01/app/innopath"
PKGGEN_TOOL="${INNOPATH_BASE}/PkgGen_Lin_6.4.0_B182-1"
DIFFGEN_TOOL="${INNOPATH_BASE}/DiffGen_LinFC6_6.4.1_B54"
BANNER_FILE=$(find ${WORKSPACE}/release -name make_banner -print -quit)
RELEASE_DIR="/u01/app/jenkins/releases"

# As a requisite, the banner has to be updated prior this execution in order
# to have the banner information updated
NEW_BANNER=$(get_banner_text "${BANNER_FILE}")

# Variables for upc
export UPC_PROJECT="${CAS_TARGET_HW}"
export UPC_BASE_VERSION_PATH="${BUILD_DIR}/${PREVIOUS_BUILD}/images/devel"
export UPC_NEW_VERSION_PATH="${WORKSPACE}/release/images/devel"
export UPC_BASE_VERSION_BANNER="${PREVIOUS_BANNER}"
export UPC_NEW_VERSION_BANNER="${NEW_BANNER}"
export UPC_BASE_VERSION="${BASE_VERSION}"
export UPC_NEW_VERSION="${BASE_VERSION}"U
export UPC_PROJECT_ROOT="${WORKSPACE}"
export UPC_GENERATOR_PATH="${PKGGEN_TOOL}"
export UPC_DIFF_GENERATOR_PATH="${DIFFGEN_TOOL}"
export UPC_PAGE_SIZE="2K"               # e.g. 2K | 4K | all
export UPC_DEST_DIR="${WORKSPACE}/UPC"
export UPC_MODEL_NAME="TVN"
export UPC_PACKAGE_TYPE="all"           # e.g. delta | diff | full | all
export UPC_JAVA_MEM="4096"

# TP_Dpk#5982:
# The creation of an UPC with security signature is needed
export UPC_HASH_TYPE="SHA256"           # e.g. MD5, SHA256
export UPC_SIGN_MODE="SIGN"             # e.g. CERT, SIGN, NONE

# Using scripts defaults:
# export UPC_IMAGES
# export UPC_METADATA_TEMPLATE
# export UPC_SIZE_FILE


# Main execution
echo "Moving to: ${WORKSPACE}"
cd ${WORKSPACE}

if [ "${CAS_TARGET_HW}" == "generic" ]; then
    header2 "Fetch efs images for ${UPC_MODEL_NAME}"

    UPC_MCFG_PATH="${WORKSPACE}/efs/${UPC_MODEL_NAME}"
    EFS_DIR="${RELEASE_DIR}/EFS/EFS_${UPC_MODEL_NAME}"
    LATEST_EFS=$(ls -1 "${EFS_DIR}" | sort | tail -1)

    mkdir -p "${UPC_MCFG_PATH}" --verbose
    rsync -av --delete "${EFS_DIR}/${LATEST_EFS}/" "${UPC_MCFG_PATH}/"

    export UPC_MCFG_PATH=$(find ${UPC_MCFG_PATH} -name "*.mbn" -print -quit)

    PLATFORM_SCRIPTS="${MAIN_DIR}"
fi

header1 "PREPARING ENVIRONMENT"
echo "MAIN_DIR                = ${MAIN_DIR}"
echo "UPC_PROJECT             = ${UPC_PROJECT}"
echo "UPC_BASE_VERSION_PATH   = ${UPC_BASE_VERSION_PATH}"
echo "UPC_NEW_VERSION_PATH    = ${UPC_NEW_VERSION_PATH}"
echo "UPC_BASE_VERSION_BANNER = ${UPC_BASE_VERSION_BANNER}"
echo "UPC_NEW_VERSION_BANNER  = ${UPC_NEW_VERSION_BANNER}"
echo "UPC_BASE_VERSION        = ${UPC_BASE_VERSION}"
echo "UPC_NEW_VERSION         = ${UPC_NEW_VERSION}"
echo "UPC_PROJECT_ROOT        = ${UPC_PROJECT_ROOT}"
echo "UPC_GENERATOR_PATH      = ${UPC_GENERATOR_PATH}"
echo "UPC_DIFF_GENERATOR_PATH = ${UPC_DIFF_GENERATOR_PATH}"
echo "UPC_PAGE_SIZE           = ${UPC_PAGE_SIZE}"
echo "UPC_DEST_DIR            = ${UPC_DEST_DIR}"
echo "UPC_MCFG_PATH           = ${UPC_MCFG_PATH}"
echo "UPC_JAVA_MEM            = ${UPC_JAVA_MEM}"

header2 "Checking for tools presence"
if [ ! -d "${PKGGEN_TOOL}" ] || [ ! -d "${DIFFGEN_TOOL}" ]; then
    echo "ERROR: tools are not available"
    exit 1
else
    echo "Tools exist!"
fi

header2 "Install local template"
echo "cp -v ${PLATFORM_SCRIPTS}/metadata_template.xml ${INNOPATH_BASE}"
cp -v "${PLATFORM_SCRIPTS}/metadata_template.xml" "${INNOPATH_BASE}"

header1 "Executing make_upc.sh"
if [ -e "${PLATFORM_SCRIPTS}/make_upc.sh" ]; then
    cd "${PLATFORM_SCRIPTS}"
    bash -x make_upc.sh

    if [ $? -ne 0 ]; then
        echo "ERROR: make_upc.sh script failed"
        exit 1
    fi

    header2 "Executing UPC_sign.sh"
    pushd .
    for directory in `find ${WORKSPACE}/UPC -maxdepth 1 -mindepth 1 -type d -iname "${UPC_PROJECT}_*[Uy]"`; do
        mkdir -vp ${directory}-signed
        bash ${WORKSPACE}/.launchers/linux/UPC_sign.sh ${directory} ${directory}-signed
    done
    popd
else
    echo "WARNING: ${PLATFORM_SCRIPTS}/make_upc.sh not found!"
fi
cd "${WORKSPACE}"

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# -----------------------------------------------------------#
