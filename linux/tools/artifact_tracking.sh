#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2023 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: artifact_tracking.sh
# *
# *  Description: This script executes OSPY script for FOSS tracking
# *
# *  Prerequisites:
# *  1. telematics-cm workspace
# *  2. Ubuntu 16 or higher
# *  3. awk 4.1.3 or higher installed
# *  4. inotify-tools installed
# *  5. python 3.5 or higher
# *  6. pandas 0.24.2 or higher
# *  7. lzip installed
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
# ----------------------------------------------------------- #
echo "START: ${SCRIPT_NAME} $(date)"

# VALIDATE THAT CORRECT NUMBER OF ARGUMENTS IS PASSED
if [ "$#" -ne 5 ]
then
  echo "Incorrect number of arguments"
  echo "USAGE: $(basename "${0}") <WORKSPACE> <BASELINE> <PACKAGE> <CAS_TARGET_HW> <SHAREDRIVE>"
  exit 1
fi

# COMMAND LINE PARAMETERS
WORKSPACE=${1} # e.g. /u01/app/jenkins/workspace/Telematics/TVIP/TVIP_VUC_RELEASE
BASELINE=${2} # e.g. otp-sa515m-le-2-1-3.1.18.42
PACKAGE=${3} # e.g. ^qcom
TARGET=${4} # e.g. sa515m
SHARE=${5} # e.g. /u01/app/jenkins/releases/FOSS_logs

# LOCAL VARIABLES
ospy_repo="ssh://buic-scm-dpk.automotive-wan.com:29418/p1/project/common/ospy"
ospy_logs="logs.tar.lz"

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/tvip/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

header2 "Creating temporary directory inside workspace"
echo "> pushd ${WORKSPACE}"
pushd "${WORKSPACE}" || { echo "Error: Path not found"; exit 1; }
    if [ -d "Temp_workspace" ]
    then
        echo "Temp_workspace already exist, cleaning area"
        rm -rf "Temp_workspace" || { echo "Error: Unable to remove Temp_workspace"; exit 1; }
    fi
    echo "> mkdir Temp_workspace"
    mkdir "Temp_workspace" || { echo "Error: Cannot create Temp_workspace directory"; exit 1; }

    header2 "Initiating Repo"
    pushd "Temp_workspace" || { echo "Error: Path not found"; exit 1; }
        echo "> repo init -u buic-scm:p1/project/otp/manifest -b ${BASELINE} -g all --quiet --repo-branch=stable-conti --repo-url=buic-scm:IIC_SW_Tools/git-repo --no-repo-verify"
        repo init -u buic-scm:p1/project/otp/manifest -b "${BASELINE}" -g all --quiet --repo-branch=stable-conti \
        --repo-url=buic-scm:IIC_SW_Tools/git-repo --no-repo-verify 2>&1 || { echo "Error: repo init failed"; exit 1; }
        echo "> repo sync  --force-sync --force-broken --quiet"
        repo sync  --force-sync --force-broken --quiet 2>&1 || { echo "Error: repo sync failed"; exit 1; }

        header2 "Compile baseline"
        echo "> make M=1 clobber CAS_TARGET_HW=${TARGET}"
        make M=1 clobber CAS_TARGET_HW="${TARGET}" 2>&1 || { echo "Error: make M=1 clobber failed"; exit 1; }
        echo "> make M=1 bootstrap"
        make M=1 bootstrap 2>&1 || { echo "Error: make M=1 bootstrap failed"; exit 1; }
        echo "> make CAS_TARGET_HW=${TARGET}"
        make CAS_TARGET_HW="${TARGET}" 2>&1 || { echo "Error: make failed"; exit 1; }
        echo "> make image"
        make image 2>&1 || { echo "Error: make image failed"; exit 1; }


        header2 "Get ospy project"
        echo "> git clone ${ospy_repo}"
        git clone "${ospy_repo}" --quiet 2>&1 || { echo "Error: git clone ${ospy_repo} failed"; exit 1; }
        echo "> cp ${WORKSPACE}/Temp_workspace/release/metrics/pkg-size.txt ${WORKSPACE}/Temp_workspace/ospy"
        cp "${WORKSPACE}/Temp_workspace/release/metrics/pkg-size.txt" "${WORKSPACE}/Temp_workspace/ospy"
        pushd "ospy"
            echo "> python vivacePkgConverter.py -o pkg-size.txt -d artifactList -t ${TARGET}"
            python vivacePkgConverter.py -o pkg-size.txt -d artifactList -t "${TARGET}" || { echo "Error: python vivacePkgConverter.py failed"; exit 1; }
            cp "artifactList" "${WORKSPACE}/Temp_workspace/logs"
            PATH=$PATH:$(pwd)
            export PATH
            # To increase the number of inotify watches we can use sudo sysctl fs.inotify.max_user_watches=<NUMBER>,
            # where <NUMBER> should be bigger than the number of files and directories that we are going to monitor
            # and create, it is possible to assign a very large number i.e. 1000000000, to monitor extremely large fs
            # if needed, however every watch will take up to 1kb of RAM
            # (only watches used, per file or directory, not max watches)
            sudo sysctl fs.inotify.max_user_watches=1000000000
            header2 "Execute ospy script"
            ospy -d "${WORKSPACE}/Temp_workspace" -p "${PACKAGE}" -t "${TARGET}" -c -b -v -r -m -s || { echo "Error: ospy execution failed"; exit 1; }
        popd

        header2 "Copying logs to sharedrive"
        find "${SHARE}" -mindepth 1 -delete
        mv "${ospy_logs}" "foss_reports.tar.lz"
        RET_CODE=$((RET_CODE + $?))
        echo "> mkdir ${BASELINE}"
        mkdir "${BASELINE}"
        RET_CODE=$((RET_CODE + $?))
        echo ">  mv foss_reports.tar.lz ${BASELINE}/"
        mv "foss_reports.tar.lz" "${BASELINE}/"
        RET_CODE=$((RET_CODE + $?))
        echo "> cp -r ${BASELINE}/ ${SHARE}"
        cp -r "${BASELINE}" "${SHARE}"
        RET_CODE=$((RET_CODE + $?))
        if [ $RET_CODE -ne 0 ]; then
            echo "Error: Copy to sharedrive failed"
            exit 1
        fi
    popd
    header2 "Cleaning workspace"
    echo "> rm -rf Temp_workspace"
    rm -rf "Temp_workspace" || { echo "Error: cannot delete Temp_workspace"; exit 1; }
popd
echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
