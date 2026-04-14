#!/usr/bin/env bash
#
# Script: stage_apss.sh
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"
# Command line arguments
[[ "$#" -ne 3 ]] && usage

usage(){
  echo "Usage: "
  echo -e "\t${SCRIPT_NAME} BUILD_TAG APSS_BUILDID JOB_BASE_NAME"
  exit 13
}

BUILD_TAG=$1
APSS_BUILDID=$2
JOB_BASE_NAME=$3

# Calculate parameters
WORKSPACE=${PWD}
BASE_DIR="${WORKSPACE}/.."

# Watch out for multiple occurrences
APPS_PROC_PATH=($(find "${WORKSPACE}" -maxdepth 3 -type d -name apps_proc | sed "s@$WORKSPACE@@g"))
APPS_PROC_DIR=$(realpath "${BASE_DIR}/${APPS_PROC_PATH[0]}")
# Watch out for multiple occurrences
MODEM_PROC_PATH=($(find "${WORKSPACE}" -maxdepth 3 -type d -name modem_proc | sed "s@$WORKSPACE@@g"))
MODEM_PROC_DIR=$(realpath "${BASE_DIR}/${MODEM_PROC_PATH[0]}")

SHARED_DRIVE="/u01/app/jenkins/builds/qualcomm/${JOB_BASE_NAME}/${APSS_BUILDID}"
EXCLUDE_FILE=$(mktemp /tmp/exclude_me.XXXXXXXXX)

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_TAG=${BUILD_TAG}"
echo "APSS_BUILDID=${APSS_BUILDID}"
echo "SHELL=${SHELL}"
echo
echo "CLOBBER=${CLOBBER}"
echo "WORKSPACE=${WORKSPACE}"
echo "APPS_PROC_DIR=${APPS_PROC_DIR}"
echo "SHARED_DRIVE=${SHARED_DRIVE}"
echo "EXCLUDE_FILE=${EXCLUDE_FILE}"
echo
echo "***************************************"

RET_CODE=0

echo "Deleting previous executions of ${SHARED_DRIVE}"
if [[ -d "${SHARED_DRIVE}" ]]; then
    echo "rm -rf ${SHARED_DRIVE}"
    rm -rf "${SHARED_DRIVE}"
fi
mkdir -pv "${SHARED_DRIVE}"

# Register directories and files to exclude
base_exclude_files=( ".git/"
                     "apps_proc/camera/" # We don't use camera :D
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
                     "*.bb"       # bitbake
                     "*.bbclass"  # bitbake
                     "*.inc"      # bitbake
                    "*.a"      # pre-built binaries
                    "*.la"     # pre-built binaries
                    "*.so*"    # pre-built binaries
                    "llvm-arm-toolchain-ship"   # pre-built llvm toolchain
                   )

# Prioritized rftarget to copy from modem_proc (chipset dependent)
modem_qcn_artifacts=( rftarget_jolokia
                      rftarget_atlas
                      rf/rftarget_hercules
                      rf/rftarget_himalaya )

# Register directories to be created
# These directories are not longer accurate due to the extra level applied on SAXXXM builds
base_create_dirs=(
  boot_images/{build,core}
  btfm_proc/{bt,bt_30}
  common/{build,config,sectools,Core}
  modem_proc/build
  rpm_proc/{build,core}
  trustzone_images/{build,core}
  wlan_proc/cnss_proc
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
echo "Copy local binaries to the staging location"
echo "==========================================="
echo "rsync -av --no-o --no-g --exclude-from=${EXCLUDE_FILE} --delete ${WORKSPACE}/ ${SHARED_DRIVE}"
rsync -av --no-o --no-g --exclude-from="${EXCLUDE_FILE}" --delete "${WORKSPACE}/" "${SHARED_DRIVE}"

echo "==========================================="
echo "Copying modem qcn"
echo "==========================================="
for rftarget in "${modem_qcn_artifacts[@]}"; do
    if [ -d "${MODEM_PROC_DIR}/${rftarget}" ]; then
        rftarget_found=$rftarget
        mkdir -vp "${SHARED_DRIVE}/${MODEM_PROC_PATH}/${rftarget}"
        echo "rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude '*.git' ${MODEM_PROC_DIR}/${rftarget} ${SHARED_DRIVE}/${MODEM_PROC_PATH}"
        rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude '*.git' "${MODEM_PROC_DIR}/${rftarget}" "${SHARED_DRIVE}/${MODEM_PROC_PATH}"
        break
    fi
done
[ -z "${rftarget_found}" ] && echo "No rftarget [${modem_qcn_artifacts[*]}] available on modem"

# Calculate base
[ -d "${APPS_PROC_DIR}/poky" ] && BUILD_BASE="poky" || BUILD_BASE="oe-core"
echo "Using BUILD_BASE as ${BUILD_BASE}"

echo "==========================================="
echo "Prepare and deploy APSS container"
echo "==========================================="
IMAGE_DIR="${APPS_PROC_DIR}/${BUILD_BASE}/build/tmp-glibc/deploy/images"

DEPLOY_TARGET="${SHARED_DRIVE}/${APPS_PROC_PATH}/${BUILD_BASE}/build/tmp-glibc/deploy"
mkdir -vp "${DEPLOY_TARGET}"
echo "rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude-from=${EXCLUDE_FILE} ${IMAGE_DIR} ${DEPLOY_TARGET}"
rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude-from="${EXCLUDE_FILE}" "${IMAGE_DIR}" "${DEPLOY_TARGET}"

echo "==========================================="
echo "Copy all common sources"
echo "==========================================="
if [[ -d "${BASE_DIR}/common" ]]; then
    mkdir -pv "${SHARED_DRIVE}/common"
    echo "rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude-from=${EXCLUDE_FILE} ${BASE_DIR}/common/ ${SHARED_DRIVE}/common"
    rsync -av --no-o --no-g --no-l --chmod=ugo=rwX --exclude-from="${EXCLUDE_FILE}" "${BASE_DIR}/common/" "${SHARED_DRIVE}/common"
else
    echo "INFO: no ${BASE_DIR}/common directory found"
fi

echo "==========================================="
echo "Clean empty directories"
echo "==========================================="
for drive in ${SHARED_DRIVE}; do
    find "${drive}" -type d -empty -delete
done

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
# ----------------------------------------------------------- #
