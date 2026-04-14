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
# *    HTP_DPVX014X_CLEAN.sh
# *
# *  Description: Daily cleanup maintenance to release staging areas
# *
# *****************************************************************************
echo "START: $(basename "$0") $(date)"

echo "Import common.lib library"
source ./.launchers/linux/common.lib

# Jenkins environment
JOB_NAME=${JOB_NAME}
WORKSPACE=${WORKSPACE}
# days=21
one_week=7
fortnight=14
one_month=30
six_months=183
# nine_months=274
# one_year=365

header1 "JENKINS ENVIRONMENT"
echo "JOB_NAME=${JOB_NAME}"
echo "WORKSPACE=${WORKSPACE}"
echo "days=${fortnight}"
echo ""

header1 "Initial results"
df -h /u01/app/jenkins/documents /u01/app/jenkins/releases

header1 "Daily builds - Older than ${fortnight} days"
find /u01/app/jenkins/documents/otp* -mindepth 1 -maxdepth 1 -name '*_JENKINS_*' -type d -mtime +${fortnight} -exec du -hs {} \;
find /u01/app/jenkins/documents/otp* -mindepth 1 -maxdepth 1 -name '*_JENKINS_*' -type d -mtime +${fortnight} -exec rm -rf {} \;

header1 "Released builds - Older than ${six_months} days"
find /u01/app/jenkins/documents/otp* -mindepth 1 -maxdepth 1 -name 'otp*' -type d -mtime +${six_months} -exec du -hs {} \;
find /u01/app/jenkins/documents/otp* -mindepth 1 -maxdepth 1 -name 'otp*' -type d -mtime +${six_months} -exec rm -rf {} \;

header1 "Periodic builds - Older than ${fortnight} days"
find /u01/app/jenkins/documents/ford* -mindepth 1 -maxdepth 1 -name '*_PERIODIC_*' -type d -mtime +${fortnight} -exec du -hs {} \;
find /u01/app/jenkins/documents/ford* -mindepth 1 -maxdepth 1 -name '*_PERIODIC_*' -type d -mtime +${fortnight} -exec rm -rf {} \;

header1 "Delete empty build directories"
find /u01/app/jenkins/builds/DSU -maxdepth 1 -type d -empty
find /u01/app/jenkins/builds/DSU -maxdepth 1 -type d -empty -delete

if [[ -d /u01/app/jenkins/builds/qualcomm ]]; then
    header1 "Qualcomm builds - Older than ${one_week} days"
    find /u01/app/jenkins/builds/qualcomm/*BUILD -mindepth 1 -maxdepth 1 -type d -mtime +${one_week} -exec du -hs {} \;
    find /u01/app/jenkins/builds/qualcomm/*BUILD -mindepth 1 -maxdepth 1 -type d -mtime +${one_week} -exec rm -rf {} \;
fi

header1 "CI builds - Older than ${fortnight} days"
find /u01/app/jenkins/documents/ford* -mindepth 1 -maxdepth 1 -name '*_CI_*' -type d -mtime +${fortnight} -exec du -hs {} \;
find /u01/app/jenkins/documents/ford* -mindepth 1 -maxdepth 1 -name '*_CI_*' -type d -mtime +${fortnight} -exec rm -rfv {} \;

header1 "Baselines - Older than ${six_months} days"
find /u01/app/jenkins/releases/otp* -mindepth 1 -maxdepth 1 -type d -mtime +${six_months} -exec du -hs {} \;
find /u01/app/jenkins/releases/otp* -mindepth 1 -maxdepth 1 -type d -mtime +${six_months} -exec rm -rf {} \;

header1 "TVIP Baselines - Older than ${six_months} days"
find /u01/app/jenkins/releases/TVIP/tvip_tresos/ -mindepth 1 -maxdepth 1 -type d -mtime +${six_months} -exec du -hs {} \;
find /u01/app/jenkins/releases/TVIP/tvip_tresos/ -mindepth 1 -maxdepth 1 -type d -mtime +${six_months} -exec rm -rf {} \;

header1 "DSU Builds - Older than ${fortnight} days"
find /u01/app/jenkins/builds/DSU -maxdepth 1 -type d -mtime +${one_month} -exec du -hs {} \;
find /u01/app/jenkins/builds/DSU -maxdepth 1 -type d -mtime +${one_month} -exec rm -rf {} \;

header1 "IMX8 FERMI Baselines - Older than ${fortnight} days"
find /u01/app/jenkins/releases/otp-imx8* -mindepth 1 -maxdepth 1 -type d -mtime +${fortnight} -not -name "last_successful" -not -name "daily_testing" -exec du -hs '{}' \;
arr_imx8=( $(find /u01/app/jenkins/releases/otp-imx8* -mindepth 1 -maxdepth 1 -type d -mtime +${fortnight} -not -name "last_successful" -not -name "daily_testing") )
for directory in "${arr_imx8[@]}"; do
    find "${directory}" -type f -not \( -name 'otp_versions.txt' -or -name 'change-*.txt' \) -exec rm -rf {} \;
    # Additionally delete empty directories to avoid confusions
    find "${directory}" -empty -type d -delete
done

header1 "A7 FERMI Baselines - Older than ${fortnight} days"
find /u01/app/jenkins/releases/otp-sa* -mindepth 1 -maxdepth 1 -type d -mtime +${fortnight} -not -name "last_successful" -not -name "daily_testing" -exec du -hs '{}' \;
arr_a7=( $(find /u01/app/jenkins/releases/otp-sa* -mindepth 1 -maxdepth 1 -type d -mtime +${fortnight} -not -name "last_successful" -not -name "daily_testing") )
for directory in "${arr_a7[@]}"; do
    find "${directory}" -type f -not \( -name 'otp_versions.txt' -or -name 'change-*.txt' -or -name 'xqcn_mcfg_versions.txt' \) -exec rm -rf {} \;
    # Additionally delete empty directories to avoid confusions
    find "${directory}" -empty -type d -delete
done

header1 "Staging Releases - Older than ${fortnight} days"
find /u01/app/jenkins/releases -mindepth 1 -maxdepth 2 -type d -name 'otp*-r*' -mtime +${fortnight} -exec du -hs {} \;
find /u01/app/jenkins/releases -mindepth 1 -maxdepth 2 -type d -name 'otp*-r*' -mtime +${fortnight} -exec rm -rf {} \;

header1 "TVIP images - Older than ${six_months} days"
find /u01/app/jenkins/releases/TVIP* -mindepth 1 -maxdepth 1 -type d -mtime +${six_months} -exec du -hs {} \;
find /u01/app/jenkins/releases/TVIP* -mindepth 1 -maxdepth 1 -type d -mtime +${six_months} -exec rm -rf {} \;

header1 "OTP images without contents"
find /u01/app/jenkins/releases -maxdepth 1 -type d -empty -name 'otp*'
find /u01/app/jenkins/releases -maxdepth 1 -type d -empty -name 'otp*' -delete

header1 "SDK - Older than ${six_months} days"
find /u01/app/jenkins/documents/sdk_packages -mindepth 1 -maxdepth 1 -type d -name 'otp*' -mtime +${six_months}  -exec du -hs {} \;
find /u01/app/jenkins/documents/sdk_packages -mindepth 1 -maxdepth 1 -type d -name 'otp*' -mtime +${six_months}  -exec rm -rf {} \;
if [ -d /home/shared/sdk ]; then
    header1 "SDK from daily builds - Older than ${fortnight} days"
    find /home/shared/sdk/otp* -mindepth 1 -maxdepth 1 -name '*_JENKINS_*' -type d -mtime +${fortnight} -exec du -hs {} \;
    find /home/shared/sdk/otp* -mindepth 1 -maxdepth 1 -name '*_JENKINS_*' -type d -mtime +${fortnight} -exec rm -rf {} \;

    header1 "SDK from releases - Older than ${six_months} days"
    find /home/shared/sdk/otp* -mindepth 1 -maxdepth 1 -name 'otp*' -type d -mtime +${six_months} -exec du -hs {} \;
    find /home/shared/sdk/otp* -mindepth 1 -maxdepth 1 -name 'otp*' -type d -mtime +${six_months} -exec rm -rf {} \;
fi

header1 "Daily builds , SDK Documents - Older than ${one_week} days"
find /u01/app/jenkins/documents/sdk_documents/ -maxdepth 2 -mindepth 1 -type d -mtime +${one_week} -name '*_JENKINS_*' -exec du -hs {} \;
find /u01/app/jenkins/documents/sdk_documents/ -maxdepth 2 -mindepth 1 -type d -mtime +${one_week} -name '*_JENKINS_*' -exec rm -rf {} \;

header1 "CONMOD Baselines - Older than ${fortnight} days"
find /u01/app/jenkins/releases/conmod-sa* -mindepth 1 -maxdepth 1 -type d -mtime +${fortnight} -not -name "last_successful" -not -name "daily_testing" -exec du -hs '{}' \;
arr_conmod=( $(find /u01/app/jenkins/releases/conmod-sa* -mindepth 1 -maxdepth 1 -type d -mtime +${fortnight} -not -name "last_successful" -not -name "daily_testing") )
for directory in "${arr_conmod[@]}"; do
    find "${directory}" -type f -not \( -name 'otp_versions.txt' -or -name 'change-*.txt' -or -name 'xqcn_mcfg_versions.txt' \) -exec rm -rf {} \;
    # Additionally delete empty directories to avoid confusions
    find "${directory}" -empty -type d -delete
done

header1 "Yocto Shared State"
sstate_cache="/u01/app/jenkins/builds/poky/sstate-cache"
if [[ -d "${sstate_cache?}" ]]; then
    # Delete files which are not accessed in a timeframe
    find "${sstate_cache?}" -type f -atime "+${one_week}" -exec rm -rfv {} \;
fi

header1 "Final results"
df -h /u01/app/jenkins/documents /u01/app/jenkins/releases


# Clean the dashboard things
#days=7
#header1 "CI builds - Older than ${fortnight} days"
#df -h /u01/app/jenkins
#find /u01/app/django/ -name '*cleanup*' -type d -mtime +${fortnight} -exec du -hs {} \;
#find /u01/app/django/ -name '*cleanup*' -type d -mtime +${fortnight} -exec rm -rfv {} \;
#df -h /u01/app/jenkins

echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
