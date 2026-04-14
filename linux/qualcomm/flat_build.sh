#!/usr/bin/env bash
#
#
# Script: flat_build.sh
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"
# Command line arguments
[[ "$#" -ne 2 ]] && usage

usage(){
  echo "Usage: "
  echo -e "\t${SCRIPT_NAME} APSS_BUILDID JOB_BASE_NAME"
  exit 13
}

build_common() {
    local common_build_dir=${1?common_build_dir is required}

    local ret_code=0

    if [[ ! -d "${common_build_dir}" ]]; then
        echo "ERROR: ${common_build_dir} is not available"
        return 1
    fi

    pushd "${common_build_dir}"
        # From RN we need to hide the problems related to: NOT listed in contents.xml
        [[ $(git remote -v | awk '{print $2}') =~ test ]] && build_opts="--imf"
        echo "./build.py ${build_opts}"
        ./build.py "${build_opts}"
        ret_code=$((ret_code + $?))
    popd

    return "${ret_code}"
}

copy_partition_files() {
  local meta_cli=${1?meta_cli is required}
  local output_dir=${2?output_dir is required}

  local ret_code=0
  local partition_files
  local storage="nand"

  # META_CLI displays the files as a python list. Remove everything but the elemetns wrapped in quotes
  partition_files=($("${meta_cli}" get_partition_files storage="${storage}" | sed -n 's/.*"\(.*\)".*/\1/p'))
  copy_files "${partition_files[*]}" "${output_dir}"

  return ${ret_code}
}

copy_devive_programmer_files() {
  local meta_cli=${1?meta_cli is required}
  local output_dir=${2?output_dir is required}

  local ret_code=0
  local device_programmer_files

  # META_CLI displays the files as a python list. Remove everything but the elemetns wrapped in quotes
  device_programmer_files=($("${meta_cli}" get_files file_types="[ 'device_programmer' ]" | sed -n 's/.*"\(.*\)".*/\1/p'))
  copy_files "${device_programmer_files[*]}" "${output_dir}"


  return ${ret_code}
}

copy_files() {
  local file_list=${1?file_list is required}
  local output_dir=${2?output_dir is required}

  local ret_code=0

    mkdir -p "${output_dir}"
    ret_code=$((ret_code + $?))

    for file_element in ${file_list}; do
        if [[ -f "${file_element}" ]]; then
            cp -v "${file_element}" "${output_dir}"
            ret_code=$((ret_code + $?))
        else
            echo "ERROR: ${file_element} not found or not a file"
        fi
    done

  return ${ret_code}
}

compress_images(){
    local workspace=${1?workspace is required}
    local images_dir=${2?images_dir is required}
    local filename=${3?images.tar.gz}
    local dry_run=${4}

    local ret_code=0

    echo "${dry_run:+[DRY RUN] }Compressing ${images_dir} Images..."

    if [[ -d "${images_dir}" ]]; then
      pushd "${images_dir}"
        echo "${dry_run:+[DRY RUN] }tar --remove-files -czvf ${workspace}/${filename} ./*"
        if [[ -z "${dry_run}" ]]; then
          tar --remove-files -czvf "${workspace}/${filename}" ./*
          ret_code=$((ret_code + 1))
        fi
      popd

      # Delete source images directory as well
      rm -rfv "${images_dir}"

    else
        echo "Images directory: ${images_dir} does not exist"
        ret_code=$((ret_code + 1))
    fi

    return ${ret_code}
}

APSS_BUILDID="${1?APSS_BUILDID is required}"
JOB_BASE_NAME="${2?JOB_BASE_NAME is required}"

# Calculate parameters
WORKSPACE=${PWD}

SHARED_DRIVE="/u01/app/jenkins/builds/qualcomm/${JOB_BASE_NAME}/${APSS_BUILDID}"
BASELINE_DOC_DIR="/u01/app/jenkins/documents/qualcomm/${JOB_BASE_NAME}/${APSS_BUILDID}"

# Flat build output directory
COMMON_DIR="${WORKSPACE}/common"
COMMON_BUILD_DIR="${COMMON_DIR}/build"
FLAT_BUILD_DIR="${WORKSPACE}/flat_build"
META_CLI=$(find "${COMMON_DIR}/" -type f -name meta_cli)
COMPRESS_IMAGE_NAME="images.tar.gz"


echo "***************************************"
echo "                DETAILS"
echo
echo "APSS_BUILDID=${APSS_BUILDID}"
echo "SHELL=${SHELL}"
echo
echo "WORKSPACE=${WORKSPACE}"
echo "SHARED_DRIVE=${SHARED_DRIVE}"
echo "BASELINE_DOC_DIR=${BASELINE_DOC_DIR}"
echo
echo "***************************************"

RET_CODE=0

for drive in "${SHARED_DRIVE}" "${BASELINE_DOC_DIR}" "${FLAT_BUILD_DIR}"; do
    echo "Deleting previous executions of ${drive}"
    if [[ -d "${drive}" ]]; then
        echo "rm -rf ${drive}"
        rm -rf "${drive}"
    fi
    mkdir -pv "${drive}"
done

echo "==========================================="
echo "BUILD COMMON"
echo "==========================================="
build_common "${COMMON_BUILD_DIR}"
RET_CODE=$((RET_CODE + $?))

echo "==========================================="
echo "COPY PARTITION FILES"
echo "==========================================="
copy_partition_files "${META_CLI}" "${FLAT_BUILD_DIR}"
RET_CODE=$((RET_CODE + $?))

echo "==========================================="
echo "COPY DEVICE PROGRAMMER FILES"
echo "==========================================="
copy_devive_programmer_files "${META_CLI}" "${FLAT_BUILD_DIR}"
RET_CODE=$((RET_CODE + $?))

echo "==========================================="
echo "Upload flat build"
echo "==========================================="
compress_images "${WORKSPACE}" "${FLAT_BUILD_DIR}" "${COMPRESS_IMAGE_NAME}"
RET_CODE=$((RET_CODE + $?))

echo "> rsync -av --no-o --no-g --progress --delete ${COMPRESS_IMAGE_NAME} ${SHARED_DRIVE}"
rsync -av --no-o --no-g --progress --delete "${COMPRESS_IMAGE_NAME}" "${SHARED_DRIVE}"
RET_CODE=$((RET_CODE + $?))

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"