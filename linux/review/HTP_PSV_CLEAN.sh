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

three_weeks=21
one_month=30

header1 "JENKINS ENVIRONMENT"
echo "JOB_NAME=${JOB_NAME}"
echo "WORKSPACE=${WORKSPACE}"
echo ""

header2 "Clean reviews older than 1 day"
find /u01/app/jenkins/builds/DSU/HTP*-CI*/* /u01/app/jenkins/builds/ZUD6265G/TVIP_*_CI/ /u01/app/jenkins/builds/ZUD6265G/XL_CI/ -maxdepth 1 -mindepth 1 -type d -mtime +1 -exec du -hs {} \;
find /u01/app/jenkins/builds/DSU/HTP*-CI*/* /u01/app/jenkins/builds/ZUD6265G/TVIP_*_CI/ /u01/app/jenkins/builds/ZUD6265G/XL_CI/ -maxdepth 1 -mindepth 1 -type d -mtime +1 -exec rm -rfv {} \;

find /u01/app/jenkins/releases/TVIP/tvip_tresos/TVIP_IMXEB_PSV_*  -maxdepth 1 -mindepth 1 \( -type d -o -type f \) -mtime +1 -exec du -hs {} \;
find /u01/app/jenkins/releases/TVIP/tvip_tresos/TVIP_IMXEB_PSV_*  -maxdepth 1 -mindepth 1 \( -type d -o -type f \) -mtime +1 -exec rm -rfv {} \;
# Cleanup older TVIP microsar CI builds | e.g. matches builds like: 
# TEST_SW/TVIP/tvip_microsar/TVIP_IMXM4_XL_V03.1.4.17-3-g9f648b106
find /u01/app/jenkins/releases/TVIP/tvip_microsar -maxdepth 1 -mindepth 1 -type d -mtime +1 -name '*-g*' -exec du -hs {} \;
find /u01/app/jenkins/releases/TVIP/tvip_microsar -maxdepth 1 -mindepth 1 -type d -mtime +1 -name '*-g*' -exec rm -rfv {} \;

find /u01/app/jenkins/releases/TVIP/tvip_tresos -maxdepth 1 -mindepth 1 -type d -mtime +1 -name '*PSV*' -exec du -hs {} \;
find /u01/app/jenkins/releases/TVIP/tvip_tresos -maxdepth 1 -mindepth 1 -type d -mtime +1 -name '*PSV*' -exec rm -rfv {} \;

header2 "Clean empty folders"
find /u01/app/jenkins/builds/DSU/HTP*-CI* /u01/app/jenkins/builds/ZUD6265G/TVIP_*_CI/ /u01/app/jenkins/builds/ZUD6265G/XL_CI/ /u01/app/jenkins/releases/TVIP/tvip_tresos/ -maxdepth 1 -mindepth 1 -type d -empty
find /u01/app/jenkins/builds/DSU/HTP*-CI* /u01/app/jenkins/builds/ZUD6265G/TVIP_*_CI/ /u01/app/jenkins/builds/ZUD6265G/XL_CI/ /u01/app/jenkins/releases/TVIP/tvip_tresos/ -maxdepth 1 -mindepth 1 -type d -empty -exec rm -rfv {} \;

header2 "Clean documents older than 21 days (conmod, otp and tvip)"
find /u01/app/jenkins/documents/* -maxdepth 1 -mindepth 1 -type d -name '*PSV*' -mtime +${three_weeks} -exec du -hs {} \;
find /u01/app/jenkins/documents/* -maxdepth 1 -mindepth 1 -type d -name '*PSV*' -mtime +${three_weeks} -exec rm -rfv {} \;

header2 "Clean documents older than 30 days"
find /u01/app/jenkins/documents/Tvip_Vuc -maxdepth 1 -mindepth 1 -type d -name '*-g*' -mtime +${one_month} -exec du -hs {} \;
find /u01/app/jenkins/documents/Tvip_Vuc -maxdepth 1 -mindepth 1 -type d -name '*-g*' -mtime +${one_month} -exec rm -rfv {} \;

echo "END: ${BASENAME} [${RET_CODE}]: $(date)"
