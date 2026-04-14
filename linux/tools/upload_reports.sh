#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2023 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: upload_reports.sh
# *
# *
# *  Description: script to upload foss reports to repository
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"

# VALIDATE THAT CORRECT NUMBER OF ARGUMENTS IS PASSED
if [ "$#" -ne 4 ]
then
  echo "Incorrect number of arguments"
  echo "USAGE: $(basename "${0}") <WORKSPACE> <BASELINE_NAME> <RELEASE_ID> <BUILD_SHARE>"
  exit 1
fi

# Jenkins environment
WORKSPACE=${1}
BASELINE_NAME=${2}
RELEASE_ID=${3}
BUILD_SHARE=${4}

echo "Import library ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/pipeline.lib"

# Artifactory paramaters
ARTIFACTORY_SERVER='https://eu.artifactory.automotive.cloud/artifactory'
ARTIFACTORY_USER='uidg4627'
CREDENTIALS_FILE="$HOME/.credentials/artifactory_eu"

read_artifactory_credentials_foss(){
    local token     # API Key

    if [[ -r "${CREDENTIALS_FILE}" ]]; then
        token=$(grep "${ARTIFACTORY_USER}" "${CREDENTIALS_FILE}")
    else
        return 1
    fi

    # This token follows the format:  ${USER}:${API_TOKEN}
    echo "${token}"
}

upload_artifacts_foss(){
    local workspace=${1?workspace is required}
    local release_id=${2?release_id is required}
    local baseline=${3?baseline is required}
    local files=${4?files is required}
    local dry_run=${5}

    local repository='g_sw_pl2_an_fermi_foss_art_generic_rel_l'
    local artifactory_url="${ARTIFACTORY_SERVER}/${repository}/${release_id}/${baseline}"

    local file_name

    # Control flow
    local ret_code          # Overall return code for the function
    local curl_ret_code     # Internal return code for the retry strategy
    local max_retries       # Number of curl retries
    local retry_number      # Counter for the retries

    # Settings
    ret_code=0
    max_retries=3

    # Action
    token=$(read_artifactory_credentials_foss)

    if [[ -z "${token}" ]]; then
        echo "Unable to retrieve authentication token"
        return 13
    fi

    pushd "${workspace}"
        files=(${files})
        for file in "${files[@]}"; do
            if [[ -e "${file}" && -s "${file}" ]]; then
                file_name=$(echo "${file}" | rev | cut -d'/' -f-1 | rev)
                echo "${dry_run:+[DRY RUN] } curl -s -X PUT ${artifactory_url}/${file_name} -T ${file}"

                if [[ -z "${dry_run}" ]]; then
                    retry_number=0
                    curl_ret_code=1
                    while [[ "${curl_ret_code}" -gt 0 && "${retry_number}" -le "${max_retries}" ]]; do
                        curl -s -u "${token}" -X PUT "${artifactory_url}/${file_name}" -T "${file}"
                        curl_ret_code=$?
                        retry_number=$((retry_number + 1))
                    done

                    # Report the last execution
                    ret_code=$((ret_code + curl_ret_code))
                fi
            fi
        done
    popd

    return "${ret_code}"
}

# Environment checkups
check_release_drive || bail "shared drive /u01/app/jenkins/releases/ in not available"

header1 "upload artifacts"

echo "WORKSPACE=${WORKSPACE}"
echo "RELEASE_ID=${RELEASE_ID}"
echo "BASELINE_NAME=${BASELINE_NAME}"
echo "ARTIFACTS=${ARTIFACTS}"

cp -r "${BUILD_SHARE}/${BASELINE_NAME}" "${WORKSPACE}"

ARTIFACTS=$(ls "${WORKSPACE}"/"${BASELINE_NAME}"/*.tar.lz 2>/dev/null)

upload_artifacts_foss "${WORKSPACE}" "${RELEASE_ID}" "${BASELINE_NAME}" "${ARTIFACTS}"

echo "END: ${SCRIPT_NAME}: $(date)"
exit