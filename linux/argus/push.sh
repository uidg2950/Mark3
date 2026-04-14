#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: push.sh
# *
# *  Description: Push new releases of Argus to Artifactory.
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")

function on_exit {
    # Generate updated files
    rm -f "${properties}"
    for update in ${updated[*]}; do
        # Using tr to avoid parser errors
        echo "${update}" | tr -d '"' | grep http | tee -a "${properties}"
    done
    echo "END: ${SCRIPT_NAME} [${ret_code}]: $(date)"
}
trap on_exit EXIT

# Entry Point
# Command line arguments
export WORKSPACE=${1:-${PWD}}
server=${2}
repository=${3}
folder=${4}
properties=${5:-argus.update}

# Load libraries
source "$WORKSPACE/.launchers/linux/argus/argus.lib"

# Variables
artifacts_dir="${WORKSPACE}/${artifacts_dir}"

echo "START: ${SCRIPT_NAME} $(date)"

# Looking for Artifactory credentials in order to continue the execution.
artifactory_init "${server}" "${repository}" "${folder}"
ret_code=$?
[[ ${ret_code} -ne 0 ]] && bail "Unable to continue due to missed credentials"

# Looking for all the tar files fetching from the server and save into an array.
updated=()
tarballs=($(find "${artifacts_dir}" -name "*.tar*"))

for filename in "${tarballs[@]}"
do
    file_basename=$(basename "${filename}")
    checksum=$(sha1sum "${filename}" | awk '{print $1}')
    if ! search_artifact_by_sha1 "${checksum}" "${filename}"; then
        echo "Trying to upload [${file_basename}]"
        upload_result=$(upload_artifact "${filename}")
        ret_code=$?
        [[ ${ret_code} -ne 0 ]] && bail "Unable to complete ${filename} upload"

        # Notify
        updated+=(${upload_result})
    else
        echo "[${file_basename}] is already on the server"
    fi
done
