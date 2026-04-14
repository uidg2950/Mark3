#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: stitching.sh
# *
# *  Description: Set the workarea with the necessary files for the stitching tool
# *               and executes stitching tool.
# *  Prerequisites:
# *  1. telematics-cm workspace
# *  2. release-imx8-xl-gm workspace
# *
# *****************************************************************************
# shellcheck source=/dev/null
SCRIPT_NAME=$(basename "${0}")
# ----------------------------------------------------------- #
echo "START: ${SCRIPT_NAME} $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1} #Ex: /u01/app/jenkins/workspace/Telematics/TVIP/TVIP_VUC_RELEASE
export BASELINE_NAME=${2}  #Ex: TVIP_IMXEB_XL_V03.0.0.1
export RELEASE_ID=${3} #Ex: tvip_tresos
export A35_VERSION=${4} #Ex: otp-imx8-3.2.8.19.1

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/tvip/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

#Variables
IMX8_path="release-imx8-xl-gm/images/devel/4K"
sharedrive_documents="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}"
if [ -d "${sharedrive_documents}" ]
then
    echo "Directory ${sharedrive_documents} exists"
else
    echo "Error: Directory ${sharedrive_documents} does not exist."
    exit 1
fi
sharedrive_releases="/u01/app/jenkins/releases/TVIP/${RELEASE_ID}/${BASELINE_NAME}"
if [ -d "${sharedrive_releases}" ]
then
    echo "Directory ${sharedrive_releases} exists"
else
    echo "Error: Directory ${sharedrive_releases} does not exists."
    exit 1
fi
binary_knife_script="${WORKSPACE}/.launchers/linux/tools/eb_binary_knife"
image_name="uuu-flash-spinor-emmc.zip"

header2 "Creating folder to copy all the files needed to create IMX8"
echo "> cd ${WORKSPACE}"
cd "${WORKSPACE}" || { echo "Error: Path not found"; exit 1; }
echo "> mkdir Operation_room"
mkdir "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> mkdir Operation_room/scripts"
mkdir "Operation_room/scripts"
RET_CODE=$((RET_CODE + $?))

header2 "Copying M4 binary to Operation room"
echo "> cp -v ${sharedrive_releases}/${BASELINE_NAME}.7z ${WORKSPACE}"
cp -v "${sharedrive_releases}/${BASELINE_NAME}.7z" "${WORKSPACE}"
RET_CODE=$((RET_CODE + $?))
echo "> p7zip -d ${BASELINE_NAME}.7z"
p7zip -d "${BASELINE_NAME}.7z"
RET_CODE=$((RET_CODE + $?))
echo ">cp -v ${BASELINE_NAME}/output/bin/M4TcpEB.bin Operation_room"
cp -v "${BASELINE_NAME}/output/bin/M4TcpEB.bin" "Operation_room"
RET_CODE=$((RET_CODE + $?))

header2 "Copying scripts to Operation room"
echo "> cp -v ${binary_knife_script}/build.sh Operation_room"
cp -v "${binary_knife_script}/build.sh" "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> chmod +x Operation_room/build.sh"
chmod +x "Operation_room/build.sh"
echo "> cp -v ${binary_knife_script}/scripts/fspi_packer.sh Operation_room/scripts"
cp -v "${binary_knife_script}/scripts/fspi_packer.sh" "Operation_room/scripts"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${binary_knife_script}/scripts/pad_image.sh Operation_room/scripts"
cp -v "${binary_knife_script}/scripts/pad_image.sh" "Operation_room/scripts"
RET_CODE=$((RET_CODE + $?))
echo "> chmod +x Operation_room/scripts/fspi_packer.sh"
chmod +x "Operation_room/scripts/fspi_packer.sh"
RET_CODE=$((RET_CODE + $?))
echo "> chmod +x Operation_room/scripts/pad_image.sh"
chmod +x "Operation_room/scripts/pad_image.sh"
RET_CODE=$((RET_CODE + $?))

header2 "Copying A35 files to Operation room"
echo "> cp -v ${IMX8_path}/fspi_header_200MHz Operation_room/scripts"
cp -v "${IMX8_path}/fspi_header_200MHz" "Operation_room/scripts"
RET_CODE=$((RET_CODE + $?))
echo "> mv Operation_room/scripts/fspi_header_200MHz Operation_room/scripts/fspi_header"
mv "Operation_room/scripts/fspi_header_200MHz" "Operation_room/scripts/fspi_header"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${IMX8_path}/mx8dxl-scfw-tcm.bin Operation_room"
cp -v "${IMX8_path}/mx8dxl-scfw-tcm.bin" "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${IMX8_path}/flash_ddr_uboot.bin Operation_room"
cp -v "${IMX8_path}/flash_ddr_uboot.bin" "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${IMX8_path}/mx8dxla1-ahab-container.img Operation_room"
cp -v "${IMX8_path}/mx8dxla1-ahab-container.img" "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${IMX8_path}/u-boot-atf.bin Operation_room"
cp -v "${IMX8_path}/u-boot-atf.bin" "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${IMX8_path}/mkimage_imx8 Operation_room"
cp -v "${IMX8_path}/mkimage_imx8" "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${IMX8_path}/uuu-flash-spinor-emmc.zip Operation_room"
cp -v "${IMX8_path}/uuu-flash-spinor-emmc.zip" "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> cd Operation_room"
cd "Operation_room" || { echo "Error: Path not found"; exit 1; }
echo "> unzip -o Operation_room/uuu-flash-spinor-emmc.zip"
unzip -o "uuu-flash-spinor-emmc.zip"
RET_CODE=$((RET_CODE + $?))

header2 "Running stitching tool"
echo "> ./build.sh"
./build.sh
RET_CODE=$((RET_CODE + $?))
if [ ${RET_CODE} = 0 ]
then
    echo "build.sh success"
else
    echo "Error: No image created"
    exit 1
fi

header2 "Copying image to Sharedrive"
echo "> mkdir ${sharedrive_documents}/${A35_VERSION}"
mkdir "${sharedrive_documents}/${A35_VERSION}"
RET_CODE=$((RET_CODE + $?))
echo "> mkdir ${sharedrive_releases}/${A35_VERSION}"
mkdir "${sharedrive_releases}/${A35_VERSION}"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${image_name} ${sharedrive_documents}/${A35_VERSION}"
cp -v "${image_name}" "${sharedrive_documents}/${A35_VERSION}"
RET_CODE=$((RET_CODE + $?))
echo "> cp -v ${image_name} ${sharedrive_releases}/${A35_VERSION}"
cp -v "${image_name}" "${sharedrive_releases}/${A35_VERSION}"
RET_CODE=$((RET_CODE + $?))

header2 "Removing files"
echo "> cd ${WORKSPACE}"
cd "${WORKSPACE}" || { echo "Error: Path not found"; exit 1; }
echo "> rm -rf Operation_room"
rm -rf "Operation_room"
RET_CODE=$((RET_CODE + $?))
echo "> rm -rf release-imx8-xl-gm"
rm -rf "release-imx8-xl-gm"
RET_CODE=$((RET_CODE + $?))
echo "> rm -rf ${BASELINE_NAME:?}"
rm -rf "${BASELINE_NAME:?}"
RET_CODE=$((RET_CODE + $?))

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #