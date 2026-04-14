#!/usr/bin/env bash
#
# Script: stage_modem.sh

echo "START: $(basename $0) $(date)"
# Command line arguments
if [ "$#" -ne 3 ]; then
    echo "Usage: "
    echo "\t$0 BUILD_TAG MODEM_BUILDID JOB_BASE_NAME"
    exit 13
fi
BUILD_TAG=$1
MODEM_BUILDID=$2
JOB_BASE_NAME=$3

# Calculate parameters
WORKSPACE=${PWD}
BASE_DIR="${WORKSPACE}"
MODEM_PROC_DIR="${BASE_DIR}/modem_proc"
SHARED_DRIVE="/u01/app/jenkins/builds/qualcomm/${JOB_BASE_NAME}/${MODEM_BUILDID}"

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_TAG=${BUILD_TAG}"
echo "MODEM_BUILDID=${MODEM_BUILDID}"
echo "SHELL=${SHELL}"
echo
echo "CLOBBER=${CLOBBER}"
echo "WORKSPACE=${WORKSPACE}"
echo "SHARED_DRIVE=${SHARED_DRIVE}"
echo
echo "***************************************"

RET_CODE=0

if [ -d $(dirname "${SHARED_DRIVE}") ]; then
    echo "Deleting previous executions of ${JOB_BASE_NAME}"
    rm -rfv "${SHARED_DRIVE}"
fi

echo "Create folder structure for MODEM images"
mkdir -pv "${SHARED_DRIVE}"
mkdir -vp ${SHARED_DRIVE}/modem_proc/build/ms/bin
echo "rsync -av --no-o --no-g --delete ${MODEM_PROC_DIR}/build/ms/bin/ ${SHARED_DRIVE}/build/ms/bin/"
rsync -av --no-o --no-g --delete ${MODEM_PROC_DIR}/build/ms/bin/ ${SHARED_DRIVE}/modem_proc/build/ms/bin/

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
# ----------------------------------------------------------- #