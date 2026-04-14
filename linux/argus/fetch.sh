#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: fetch.sh
# *
# *  Description: Fetch new releases from the sftp
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")

function on_exit {
    echo "END: ${SCRIPT_NAME} [${ret_code}]: $(date)"
}
trap on_exit EXIT

# Entry Point
# Command line arguments
export WORKSPACE=${1:-${PWD}}

# Load libraries
source "$WORKSPACE/.launchers/linux/argus/argus.lib"

# Variables
server_name="sftp.argus-sec.com"
servers=($(getent hosts "${server_name}" | awk '{ print $1 }' | sort -n ))
credentials="${HOME}/.ssh/conti_gm_user_privatekey.key"
user="conti_gm_user"
fetch_from="/argus-sftp/Conti/GM"
artifacts_dir="${WORKSPACE}/${artifacts_dir}"

# SFTP options
sftp_options='-o ConnectTimeout 5'

echo "START: ${SCRIPT_NAME} $(date)"

echo "Looking for credentials..."
[[ ! -f "${credentials}" ]] && bail "No credentials found under ${credentials}"
echo "Credentials found"

echo "Setting destiny directory"
rm -rf "${artifacts_dir?}"
mkdir -p "${artifacts_dir}"

for ip in "${servers[@]}"; do
    echo "Initializing connection to Argus server $ip..."

    sftp -r "${sftp_options}" -i "${credentials}" "${user}@${ip}":${fetch_from} "${artifacts_dir}"
    ret_code=$?

    [[ ${ret_code} -eq 0 ]] && break
    echo "Connection to the server ${ip} was unsuccessful"
done

[[ ${ret_code} -ne 0 ]] && bail "Unable to establish connection to ${server_name}"

# Show found tarballs
echo "Found TARBALLS"
find "${artifacts_dir}" -name '*.tar*'
