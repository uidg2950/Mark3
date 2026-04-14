#!/usr/bin/env bash
#
# Script: sync_imx.sh

if [ "$#" -ne 1 ]; then
    echo "Illegal number of parameters"
    echo "USAGE: $(basename $0) MANIFEST"
    exit 1
fi

# Command line arguments
MANIFEST="$1"

# Calculate parameters
WORKSPACE=${PWD}
JOB_NAME=$(basename "${WORKSPACE}" | cut -d@ -f1)

echo "START: $(basename $0) $(date)"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/sync/sync.lib"

NXP_BUILDID="${MANIFEST/.xml/}"
CHIPSET=imx8

echo "***************************************"
echo "                DETAILS"
echo
echo "MANIFEST=${MANIFEST}"
echo "NXP_BUILDID=${NXP_BUILDID}"
echo "CHIPSET=${CHIPSET}"
echo
echo "SHELL=${SHELL}"
echo "JOB_NAME=${JOB_NAME}"
echo "CLOBBER=${CLOBBER}"
echo "WORKSPACE=${WORKSPACE}"
echo
echo "***************************************"

RET_CODE=0

header1 "Save Build artifacts"
IMAGE_DIR="build/tmp/deploy/images"
BASELINE_DOC_DIR="/u01/app/jenkins/documents/nxp/${JOB_NAME}/${NXP_BUILDID}"
[[ ! -d "${BASELINE_DOC_DIR}" ]] && mkdir -p "${BASELINE_DOC_DIR}"

# Manifest
echo "> rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --include='*.manifest' --include='*/' --exclude='*' ${IMAGE_DIR} ${BASELINE_DOC_DIR}"
rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --include='*.manifest' --include='*/' --exclude='*' "${IMAGE_DIR}" "${BASELINE_DOC_DIR}"

header3 "Build History"
BUILD_HISTORY_DIR="build/buildhistory"
if [[ -d "${BUILD_HISTORY_DIR}" ]]; then
    echo "> rsync -av --exclude='.git' ${BUILD_HISTORY_DIR} ${BASELINE_DOC_DIR}"
    rsync -av --exclude='.git' "${BUILD_HISTORY_DIR}" "${BASELINE_DOC_DIR}"
else
    echo "BUILD_HISTORY_DIR not found under: '${BUILD_HISTORY_DIR}'"
fi

header3 "Kernel Build Artifacts"

# Kernel configuration: search at first match
STAGING_KERNEL_BUILDDIR=($(find build/tmp/ -name 'kernel-build-artifacts' -type d -print -quit))
if [[ -n "${STAGING_KERNEL_BUILDDIR[0]}" ]]; then
    echo "> rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude='*.cmd' ${STAGING_KERNEL_BUILDDIR[0]} ${BASELINE_DOC_DIR}"
    rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude='*.cmd' ${STAGING_KERNEL_BUILDDIR[0]} "${BASELINE_DOC_DIR}"
else
    echo "No kernel-build-artifacts ara available"
fi

header1 "Push TAGS"

if [[ -d "sources/poky" ]]; then

    header1 "Push POKY Branches"
    setup_release_script=$(find ./ -maxdepth 1 -type l -name '*-setup-release.sh' -print -quit)
    # Here we use '. .' as init script is located at current workspace
    sync_repo_map_packages . . "${setup_release_script}" "${NXP_BUILDID}" "${CHIPSET}" poky
## TODO: count the number of succeed packages and print a summary
fi

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
# ----------------------------------------------------------- #
