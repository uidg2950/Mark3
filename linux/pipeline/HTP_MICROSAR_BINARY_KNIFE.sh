#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *    HTP_MICROSAR_BINARY_KNIFE.sh
# *
# *  Description:
# *     This script is intended to patch a M4 image genereted through a CI job
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"

# JENKINS ARGUMENTS
WORKSPACE=${1}
JOB_BASE_NAME=${2}
GERRIT_CHANGE_NUMBER=${3}
GERRIT_PATCHSET_NUMBER=${4}
MICROSAR_BASELINE=${5}
CAS_TARGET_HW=${6}
BASE_VERSION=${7}


echo "Importing external libraries"
source "${WORKSPACE}/telematics-cm/linux/common.lib"

header1 "JENKINS ENVIRONMENT"
echo "WORKSPACE=${WORKSPACE}"
echo "JOB_BASE_NAME=${JOB_BASE_NAME}"
echo "GERRIT_CHANGE_NUMBER=${GERRIT_CHANGE_NUMBER}"
echo "GERRIT_PATCHSET_NUMBER=${GERRIT_PATCHSET_NUMBER}"
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"
echo "BASE_VERSION=${BASE_VERSION}"


# CLEANUP WORKAREA [TOOLS, OPERATION_ROOM, IMX8_BASE, M4_BINARY]
header4 "CLEANING WORKAREA"
TOOLS_DIR="${WORKSPACE}/TOOLS"
OPERATION_ROOM_DIR="${WORKSPACE}/OPERATION_ROOM"
IMX8_BASE_DIR="${WORKSPACE}/IMX8_BASE"
M4_BINARY_DIR="${WORKSPACE}/M4_BINARY"

[ ! -d "${TOOLS_DIR}" ] && mkdir -p "${TOOLS_DIR}"
rm -r -f "${IMX8_BASE_DIR}"      && mkdir -p "${IMX8_BASE_DIR}"
rm -r -f "${M4_BINARY_DIR}"      && mkdir -p "${M4_BINARY_DIR}"
rm -r -f "${OPERATION_ROOM_DIR}" && mkdir -p "${OPERATION_ROOM_DIR}"

# FETCH BINARY KNIFE TOOLS AND EXTRACT
header1 "FETCH TOOLS FROM ARTIFACTORY"
TAR_NAME="microsar_binary_knife.tar.gz"
REPOSITORY='vni_otp_generic_l'
TOOLS_URL="https://us.artifactory.automotive.cloud/artifactory/${REPOSITORY}/testing/${TAR_NAME}"
TAR_PATH=${TOOLS_DIR}/${TAR_NAME}

echo "Starting to download: [${TOOLS_URL}]"
wget -t 2 -T 30 -w 5 -N -P "${TOOLS_DIR}" "${TOOLS_URL}"; RET_CODE=$?
if [ $RET_CODE -eq 0 ]; then
	echo "Starting to untar [${TAR_PATH}] file into [${OPERATION_ROOM_DIR}]"
    tar -zxf "${TAR_PATH}" -C "${OPERATION_ROOM_DIR}"; RET_CODE=$?
    if [ $RET_CODE -ne 0 ]; then
            echo "DEBUG: The tar file [${TAR_PATH}] couldn't be extracted."
    fi
else
	echo "DEBUG: The microsar binary knife tools couldn't be downloaded from: [${TOOLS_URL}]"
fi

# FETCH LAST IMX8 BASELINE FROM GERRIT AND COPY SPECIFIC BINARY FILES INTO OPERATION DIR
if [ $RET_CODE -eq 0 ]; then
  header1 "FETCH IMX8 BASELINE"
  PROJECT='otp'
  RELEASE_REMOTE="buic-scm:p1/project/${PROJECT}/release-${CAS_TARGET_HW}"
	cd "${WORKSPACE}"
	echo "GET PREVIOUS BASELINE"
	echo "get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${BASE_VERSION} ${RELEASE_REMOTE}"
	PREVIOUS_BASELINE=$(get_latest_remote_baseline "${CAS_TARGET_HW}" "${PROJECT}" "${BASE_VERSION}" "${RELEASE_REMOTE}")
	echo "Previous baseline:  ${PREVIOUS_BASELINE}"

	if [ "${PREVIOUS_BASELINE}" == 'master' -o -z "${PREVIOUS_BASELINE}" ]; then
	  RET_CODE=1
		echo "DEBUG: The previous baseline calculated is not correct."
	else
    rm -r -f "${IMX8_BASE_DIR}"
    git clone "${RELEASE_REMOTE}" -b "${PREVIOUS_BASELINE}" --depth=1 "IMX8_BASE"; RET_CODE=$?
		if [ $RET_CODE -ne 0 ]; then
			echo "DEBUG: The baseline [${PREVIOUS_BASELINE}] couldn't be cloned."
		else
			IMX8_BASE_PATH=${IMX8_BASE_DIR}/images/devel/4K
			IMX8_BASE_FILES=('flash_ddr_uboot.bin' 'mx8dxla1-ahab-container.img' 'mx8dxl-scfw-tcm.bin' 'u-boot-atf.bin')	
			for file in "${IMX8_BASE_FILES[@]}"; do
				cp -v "${IMX8_BASE_PATH}/${file}" "${OPERATION_ROOM_DIR}"; RET_CODE=$?
				if [ $RET_CODE -ne 0 ]; then
					break
				fi
			done
		fi
	fi
fi

# FETCH M4TcpGm.bin FROM DIDT6639
if [ $RET_CODE -eq 0 ]; then
  header1 "FETCH M4 BINARY FROM DIDT6639"
	cd "${WORKSPACE}"
	SHARE_DRIVE_PATH="/u01/app/jenkins/builds/ZUD6265G/${JOB_BASE_NAME}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}/${MICROSAR_BASELINE}"
	cp -v "${SHARE_DRIVE_PATH}/${MICROSAR_BASELINE}.7z" "${M4_BINARY_DIR}"; RET_CODE=$?
	if [ $RET_CODE -ne 0 ]; then
		echo "DEBUG: TVIP CI binaries couldn't be downloaded from [${SHARE_DRIVE_PATH}]."
	else
		cd "${M4_BINARY_DIR}"
		p7zip -d "${MICROSAR_BASELINE}.7z" ; RET_CODE=$?
		if [ $RET_CODE -ne 0 ]; then
			echo "DEBUG: Unable to unpack [${MICROSAR_BASELINE}] binaries."
		else
			M4_BINARY_NAME='M4TcpGm.bin'
			M4_BINARY_PATH="${MICROSAR_BASELINE}/TVIP/tvip_microsar/StartApplication/Appl/${M4_BINARY_NAME}"
			cp -v "${M4_BINARY_PATH}" "${OPERATION_ROOM_DIR}"; RET_CODE=$?
		fi
	fi
fi

# GENERATE M4 PATCH AND COPY INTO A SHARE DRIVE
header1 "GENERATE M4 PATCH"
if [ $RET_CODE -eq 0 ]; then
	cd "${OPERATION_ROOM_DIR}"
	echo $(ls "${OPERATION_ROOM_DIR}")
	BUILD_SCRIPT_PATH="./build.sh"
	bash ${BUILD_SCRIPT_PATH} ; RET_CODE=$?
	echo $(ls "${OPERATION_ROOM_DIR}")
  UUU_FLASH_FILE=$(ls *.zip)
  if [ -f "${UUU_FLASH_FILE}" ]; then
    UUU_FLASH_REFACTOR="${UUU_FLASH_FILE/.zip/_${PREVIOUS_BASELINE}.zip}"
    mv -v "${OPERATION_ROOM_DIR}/${UUU_FLASH_FILE}" "${OPERATION_ROOM_DIR}/${UUU_FLASH_REFACTOR}" ; RET_CODE=$?
    cp -v "${OPERATION_ROOM_DIR}/${UUU_FLASH_REFACTOR}" "${SHARE_DRIVE_PATH}" ; RET_CODE=$?
  else
    RET_CODE=1
    echo "DEBUG: The M4 patch file wasn't created correctly."
  fi
fi

echo "END: ${SCRIPT_NAME} [${RET_CODE}] - $(date)"
exit ${RET_CODE}



