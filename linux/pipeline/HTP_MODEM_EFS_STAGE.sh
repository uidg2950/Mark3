#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_MODEM_EFS_STAGE.sh
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

echo "Import library .launchers/linux/common.lib"
source .launchers/linux/common.lib

# Jenkins environment
RELEASE_ID=${RELEASE_ID}
WORKSPACE=${WORKSPACE}

TELEMATICS_DIR="/u01/app/jenkins/releases/${RELEASE_ID}"
LAST_SUCCESSFUL_MODEM="${TELEMATICS_DIR}/last_successful_modem/modem_proc.tar.gz"
OTP_VERSIONS="${TELEMATICS_DIR}/last_successful_modem/otp_versions.txt"

header1 "JENKINS ENVIRONMENT"
echo "RELEASE_ID=${RELEASE_ID}"
echo "WORKSPACE=${WORKSPACE}"
echo "LAST_SUCCESSFUL_MODEM=${LAST_SUCCESSFUL_MODEM}"
echo ""

if [ ! -f "${LAST_SUCCESSFUL_MODEM}" ]; then
    echo "Image does not exist"
    exit 1
fi

if [ -d "${WORKSPACE}/modem_proc" ]; then
    rm -rf "${WORKSPACE}/modem_proc"
fi

rsync -zvh "${LAST_SUCCESSFUL_MODEM}" "${OTP_VERSIONS}" "${WORKSPACE}"

echo "tar -zxvf  modem_proc.tar.gz"
tar -zxvf  modem_proc.tar.gz

echo "rm -v modem_proc.tar.gz"
rm -v modem_proc.tar.gz

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
