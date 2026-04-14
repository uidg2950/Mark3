#!/usr/bin/env bash
#
# Script: stage_eap.sh

echo "START: $(basename $0) $(date)"
# Command line arguments
if [ "$#" -ne 3 ]; then
    echo "Usage: "
    echo "\t$0 BUILD_TAG BUILDID JOB_BASE_NAME"
    exit 13
fi
BUILD_TAG=$1
BUILDID=$2
JOB_BASE_NAME=$3

# Calculate parameters
WORKSPACE="$(realpath ${PWD}/..)"       # We go one level above bc of 'staging' dir

SHARED_DRIVE="/u01/app/jenkins/builds/qualcomm/${JOB_BASE_NAME}/${BUILDID}"
BASELINE_DOC_DIR="/u01/app/jenkins/documents/qualcomm/${JOB_BASE_NAME}/${BUILDID}"
EXCLUDE_FILE=$(mktemp /tmp/exclude_me.XXXXXXXXX)

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_TAG=${BUILD_TAG}"
echo "BUILDID=${BUILDID}"
echo "SHELL=${SHELL}"
echo
echo "CLOBBER=${CLOBBER}"
echo "WORKSPACE=${WORKSPACE}"
echo "SHARED_DRIVE=${SHARED_DRIVE}"
echo "EXCLUDE_FILE=${EXCLUDE_FILE}"
echo
echo "***************************************"

RET_CODE=0

echo "Deleting previous executions of ${JOB_BASE_NAME}"
if [ -d "${SHARED_DRIVE}" ]; then
    echo "rm -rf ${SHARED_DRIVE}"
    rm -rf "${SHARED_DRIVE}"
fi
mkdir -pv "${SHARED_DRIVE}" "${BASELINE_DOC_DIR}"

# Register directories and files to exclude
base_exclude_files=( ".git/"
                     "*.ac"    # Auto configure
                     "*.am"    # Auto make
                     "*.c"     # Source files
                     "*.cer"   # certificates
                     "*.cpp"   # Source files
                     "*.exe"   # Win executables
                     "*.h"     # headers
                     "*.in"    # Autotools templates
                     "*.java"  # Java
                     "*.key"   # keys
                     "*.mk"    # Makefile
                     "*.pc"    # package config
                     "*.png"   # images
                     "*.pyc"   # python compiled
                   )


# Clean up previous EXCLUDE_FILE and pupulate a new one
( IFS=$'\n'; echo "${base_exclude_files[*]}" ) > $EXCLUDE_FILE

echo "==========================================="
echo "Create folder structure for APSS build"
echo "==========================================="
for dir in "${base_create_dirs[@]}"; do
    mkdir -vp "${SHARED_DRIVE}/${dir}"
done

echo "==========================================="
echo "Prepare and deploy EAP container"
echo "==========================================="
IMX8_SOURCES="${WORKSPACE}/imx8_sources"
IMX_DEST="${SHARED_DRIVE}/build/tmp/deploy"
mkdir -vp "${IMX_DEST}"
echo "rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude-from=${EXCLUDE_FILE} ${IMX8_SOURCES}/build/tmp/deploy/images ${IMX_DEST}"
rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude-from="${EXCLUDE_FILE}" "${IMX8_SOURCES}/build/tmp/deploy/images" "${IMX_DEST}"

echo "==========================================="
echo "Save Build artifacts"
echo "==========================================="
echo "> rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --include='*.manifest' --include='*/' --exclude='*' ${IMX8_SOURCES}/build/tmp/deploy/images ${BASELINE_DOC_DIR}"
rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --include='*.manifest' --include='*/' --exclude='*' "${IMX8_SOURCES}/build/tmp/deploy/images" "${BASELINE_DOC_DIR}"

echo "==========================================="
echo "Clean empty directories"
echo "==========================================="
find "${SHARED_DRIVE}" -type d -empty -delete

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
# ----------------------------------------------------------- #
