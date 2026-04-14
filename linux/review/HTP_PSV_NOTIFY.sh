#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *    HTP_PSV_NOTIFY.sh
# *
# *  Description:
# *
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

echo "Import library .launchers/linux/common.lib"
source .launchers/linux/common.lib

# Jenkins Environment
BASELINE_NAME=${BASELINE_NAME}
BUILD_LOG_URL=${BUILD_LOG_URL}
DOMAIN=${DOMAIN}
RELEASE_ID=${RELEASE_ID}
SEND_TO=${SEND_TO}
TEST_RESULT=${TEST_RESULT}
TEST_TYPE=${TEST_TYPE}


if [ -z "${BASELINE_NAME}" ]; then
    echo "BASELINE_NAME variable is required for execution"
    exit 1
fi

header1 "JENKINS ENVIRONMENT"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "BUILD_LOG_URL=${BUILD_LOG_URL}"
echo "DOMAIN=${DOMAIN}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "SEND_TO=${SEND_TO}"
echo "TEST_RESULT=${TEST_RESULT}"
echo "TEST_TYPE=${TEST_TYPE}"

echo "python3 .launchers/test_report_generator.py ${RELEASE_ID} ${BASELINE_NAME} ${BUILD_LOG_URL} ${TEST_RESULT} ${DOMAIN} ${TEST_TYPE} ${SEND_TO}"
python3 .launchers/test_report_generator.py ${RELEASE_ID} ${BASELINE_NAME} ${BUILD_LOG_URL} ${TEST_RESULT} ${DOMAIN} ${TEST_TYPE} ${SEND_TO}
echo "END: $(basename $0) [${RET_CODE}]: $(date)"