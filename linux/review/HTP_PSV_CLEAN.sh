#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *    HTP_PSV_CLEAN.sh
# *
# *  Description:  Cleanup routine for CI builds
# *
# *****************************************************************************
BASENAME=$(basename "$0")

echo "START: ${BASENAME} $(date)"

echo "Import common.lib library"
source "${PWD}/linux/common.lib"

# Jenkins environment
JOB_NAME=${JOB_NAME}
WORKSPACE=${WORKSPACE}

header1 "JENKINS ENVIRONMENT"
echo "JOB_NAME=${JOB_NAME}"
echo "WORKSPACE=${WORKSPACE}"
echo ""

header2 "Clean reviews older than 1 day"
find /u01/app/jenkins/builds/DSU/HTP*-CI*/* /u01/app/jenkins/builds/ZUD6265G/TVIP_*_CI/ -maxdepth 1 -mindepth 1 -type d -mtime +1 -exec du -hs {} \;
find /u01/app/jenkins/builds/DSU/HTP*-CI*/* /u01/app/jenkins/builds/ZUD6265G/TVIP_*_CI/ -maxdepth 1 -mindepth 1 -type d -mtime +1 -exec rm -rfv {} \;

header2 "Clean empty folders"
find /u01/app/jenkins/builds/DSU/HTP*-CI* /u01/app/jenkins/builds/ZUD6265G/TVIP*_CI_* -maxdepth 1 -mindepth 1 -type d -empty
find /u01/app/jenkins/builds/DSU/HTP*-CI* /u01/app/jenkins/builds/ZUD6265G/TVIP*_CI_* -maxdepth 1 -mindepth 1 -type d -empty -exec rm -rfv {} \;

header2 "Clean documents older than 30 days"
days="30"
find /u01/app/jenkins/documents/otp* -maxdepth 1 -mindepth 1 -type d -name '*PSV*' -mtime +${days} -exec du -hs {} \;
find /u01/app/jenkins/documents/otp* -maxdepth 1 -mindepth 1 -type d -name '*PSV*' -mtime +${days} -exec rm -rfv {} \;

find /u01/app/jenkins/documents/Tvip_Vuc -maxdepth 1 -mindepth 1 -type d -name '*-g*' -mtime +${days} -exec du -hs {} \;
find /u01/app/jenkins/documents/Tvip_Vuc -maxdepth 1 -mindepth 1 -type d -name '*-g*' -mtime +${days} -exec rm -rfv {} \;

echo "END: ${BASENAME} [${RET_CODE}]: $(date)"
