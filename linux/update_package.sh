#!/usr/bin/env bash
# *****************************************************************************
# *
# *   (c) 2013-2018 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: update_package.sh
# *
# *   Description: Creates UPC packages from base_baseline to target_baseline
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"
if [ "$#" -ne 5 ]; then
    echo "USAGE: `basename $0` WORKSPACE RELEASE_BASE RELEASE_TARGET RELEASE_ID CAS_TARGET_HW"
    echo "Error: Illegal number of parameters"
    exit 1
fi

# COMMAND-LINE ARGUMENTS
WORKSPACE=$1
RELEASE_BASE=$2
RELEASE_TARGET=$3
RELEASE_ID=$4
CAS_TARGET_HW=$5

echo "Importing ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
# LOCAL VARIABLES
TEST_SW="/u01/app/jenkins/releases"
IMG_PATH="release/images/devel/2K"
RELEASE_BASE_PATH="${TEST_SW}/${RELEASE_ID}/${RELEASE_BASE}-devel/${IMG_PATH}"
RELEASE_TARGET_PATH="${TEST_SW}/${RELEASE_ID}/${RELEASE_TARGET}-devel/${IMG_PATH}"
# UP_DIFF_RECOVERY_DIR="${WORKSPACE}/UP_DIFF_RECOVERY"    # In case we add latter DIFF_RECOVERY
# UP_DIFF_SSU_DIR="${WORKSPACE}/UP_DIFF_${RELEASE_BASE}-TO-${RELEASE_TARGET}_SSU"
# UP_FULL_RECOVERY_DIR="${WORKSPACE}/UP_FULL_RECOVERY"    # In case we add latter DIFF_RECOVERY
UP_FULL_SSU_DIR="${WORKSPACE}/UP_FULL_${RELEASE_BASE}-TO-${RELEASE_TARGET}_SSU"
UPC_DIRS=("${UP_FULL_SSU_DIR}") # Add other update dirs if want to generate more packages
UPC_SUB_DIRS=(base_files new_files diff_update_files non_diff_update_files signature_files additional_files xml_files)
IMAGES=("boot.img" "dsp*.ubifs" "system.ubifs" "appsboot.mbn" "rpm.mbn" "sbl1-beechnut-cat4-nad-v2.4.mbn" "tz.mbn" "tp_modem_config_list.tar.gz")

# Main execution
header1 "PREPARING ENVIRONMENT"
echo "RELEASE_BASE                  = ${RELEASE_BASE}"
echo "RELEASE_TARGET                = ${RELEASE_TARGET}"
echo "RELEASE_ID                    = ${RELEASE_ID}"
echo "CAS_TARGET_HW                 = ${CAS_TARGET_HW}"
echo "RELEASE_BASE_PATH             = ${RELEASE_BASE_PATH}"
echo "RELEASE_TARGET_PATH           = ${RELEASE_TARGET_PATH}"
# echo "UP_DIFF_SSU_DIR               = ${UP_DIFF_SSU_DIR}"
echo "UP_FULL_SSU_DIR               = ${UP_FULL_SSU_DIR}"

# CREATING UPC_DIRS
for DIR in "${UPC_DIRS[@]}"; do
    for SUB_DIR in "${UPC_SUB_DIRS[@]}"; do
        mkdir -p ${DIR}/${SUB_DIR} --verbose
    done
    if [ "${DIR}" == "UP_DIFF"* ]; then
        echo "Processing for ${IMAGES}"
        for image in "${IMAGES[@]}"; do
            if [[ ${image} =~ sbl1 ]]; then
                image_name="sbl1.mbn"
            else
                image_name=${image}
            fi
            cp -v ${RELEASE_BASE_PATH}/${image} ${DIR}/base_files/${image_name}
            cp -v ${RELEASE_TARGET_PATH}/${image} ${DIR}/new_files/${image_name}
        done
    else
        # base_files are required just for DIFF packages
        echo "base_files not required for Full package: ${DIR}"
        for image in "${IMAGES[@]}"; do
            if [[ ${image} =~ sbl1 ]]; then
                image_name="sbl1.mbn"
            else
                image_name=${image}
            fi
            cp -v ${RELEASE_TARGET_PATH}/${image} ${DIR}/non_diff_update_files/${image_name}
        done
    fi
done

for UPC_DIR in "${UPC_DIRS[@]}"; do
    header2 "UPDATE PACKAGE FOR: ${UPC_DIR}"
    echo "bash ${WORKSPACE}/.launchers/linux/build_redbend_update_package.sh ${WORKSPACE} ${RELEASE_ID} ${UPC_DIR} ${CAS_TARGET_HW}"
    bash ${WORKSPACE}/.launchers/linux/build_redbend_update_package.sh ${WORKSPACE} ${RELEASE_ID} ${UPC_DIR} ${CAS_TARGET_HW}
    RET_CODE=$?
done

echo "END: $(basename $0) [${RET_CODE}]: $(date)"