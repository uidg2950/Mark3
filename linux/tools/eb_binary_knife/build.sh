#!/bin/bash
# *****************************************************************************
# *
# * (c) 2021-2022 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     build.sh
# *
# * Description: Script used for stitch the EB images in the M4.
# *
# * Prerequisites:
# * The script will be running in the same directory with next files:
# *   1. M4TcpEB.bin from M4                      8. mmc-rootfs.img
# *   2. mx8dxla1-ahab-container.img from imx     9. mmc-dmtable.img
# *   3. mx8dxl-scfw-tcm.bin from imx             10.mmc-bootfs.img
# *   4. u-boot-atf.bin from imx                  11.mmc_app_data.img
# *   5. flash_ddr_uboot.bin from imx             12.mmc_app_cache.img
# *   6. mkimage_imx8 from imx                    13.m4_tsw.bin
# *   7. uuu.auto from imx
# * Also the tool needs the directory scripts/ with the binaries file fspi_header 200Mhz from imx
# * and two more scripts, these files are in telematics-cm\linux\tools\eb_binary_knife\scripts:
# *   1. fspi_packer.sh
# *   2. pad_image.sh
# *
# *****************************************************************************

# Handle exit codes
function on_exit {
    echo "Trapping on exit code: ${RET_CODE}"
}

trap on_exit EXIT

echo "*******Starting Image stitching*********"
#Variebles
WORKSPACE=$(pwd)
FLAGS=${1} #Ex: String_Variable="-soc DXL -rev A0 -sw_version 0 -append mx8dxla1-ahab-container.img \
           #    -c -flags 0x01600000 -scfw mx8dxl-scfw-tcm.bin -ap u-boot-atf.bin \
           #    a35 0x80000000 -p3 -m4 M4TcpEB.bin 0 0x80100000 -dummy 0x110000 -out flash.bin"
read -r -d '' DEFAULT_FLAGS << _EOM
-soc DXL -rev A0 -sw_version 0 -append mx8dxla1-ahab-container.img -c -flags 0x01600000 -scfw mx8dxl-scfw-tcm.bin -ap u-boot-atf.bin a35 0x80000000 -p3 -m4 M4TcpEB.bin 0 0x80100000 -dummy 0x110000 -out flash.bin
_EOM
FILES=('M4TcpEB.bin' 'mx8dxla1-ahab-container.img' 'mx8dxl-scfw-tcm.bin' 'u-boot-atf.bin' 'flash_ddr_uboot.bin'
       'mkimage_imx8' 'uuu.auto' 'mmc-rootfs.img' 'mmc-dmtable.img' 'mmc-bootfs.img' 'mmc_app_data.img'
       'mmc_app_cache.img' 'm4_tsw.bin')
FILES_SCRIPT=('fspi_header' 'fspi_packer.sh' 'pad_image.sh')

RET_CODE=0

#Set up
echo "Running ${0} in ${WORKSPACE}"
for file in "${FILES[@]}"
do
    if [[ -n $(find "${WORKSPACE}" -name "${file}") ]]; then
        echo "${file} found"
    else
        RET_CODE=$((RET_CODE + $?))
        echo "${file} missing"
        echo "Aborting stitching..."
        exit "${RET_CODE}"
    fi
done
for file in "${FILES_SCRIPT[@]}"
do
    if [[ -n $(find "${WORKSPACE}"/scripts -name "${file}") ]]; then
        echo "${file} found"
    else
        RET_CODE=$((RET_CODE + $?))
        echo "${file} missing"
        echo "Aborting stitching..."
        exit "${RET_CODE}"
    fi
done

#Below command was provided by NXP along with Octal DDR SPI headers
[[ -z "${FLAGS}" ]] && FLAGS="${DEFAULT_FLAGS}"
command="${WORKSPACE}/mkimage_imx8 ${FLAGS}"
echo "${command}"
eval "${command}"
RET_CODE=$((RET_CODE + $?))
[[ ${RET_CODE} -ne 0 ]] && echo "Fail on exec mkimage_imx8" && exit 1

echo "cp -v flash.bin flash-1.bin"
cp -v flash.bin flash-1.bin
echo "mv -v flash.bin flash-test.bin"
mv -v flash.bin flash-test.bin
echo "xxd -g2 -e flash-test.bin temp.txt"
xxd -g2 -e flash-test.bin temp.txt
echo "xxd -r temp.txt flash.bin"
xxd -r temp.txt flash.bin
sync;
echo "mv -v flash.bin scripts/"
mv -v flash.bin scripts/
cd scripts || exit $((RET_CODE + $?))
echo "${WORKSPACE}/scripts/fspi_packer.sh ${WORKSPACE}/scripts/fspi_header"
"${WORKSPACE}/scripts/fspi_packer.sh" "${WORKSPACE}/scripts/fspi_header"
echo "mv -v ${WORKSPACE}/scripts/flash.bin ${WORKSPACE}"
mv -v "${WORKSPACE}/scripts/flash.bin" "${WORKSPACE}"
cd "${WORKSPACE}" || exit $((RET_CODE + $?))

#Rename the file & remove the temp generated file
echo "mv flash.bin flash_spinor_all.bin"
mv flash.bin flash_spinor_all.bin
echo "rm -f flash-test.bin flash-1.bin temp.txt"
rm -f flash-test.bin flash-1.bin temp.txt
echo "rm -f uuu-flash-spinor-emmc-no-linux-dxl.zip"
rm -f uuu-flash-spinor-emmc-no-linux-dxl.zip
echo "rm -f ${WORKSPACE}/scripts/sqspi-flash ${WORKSPACE}/scripts/qspi-header.off"
rm -f "${WORKSPACE}/scripts/sqspi-flash" "${WORKSPACE}/scripts/qspi-header.off"
echo "Generating zip file"
zip uuu-flash-spinor-emmc.zip flash_spinor_all.bin flash_ddr_uboot.bin uuu.auto \
    mmc-rootfs.img mmc-dmtable.img mmc-bootfs.img mmc_app_data.img mmc_app_cache.img m4_tsw.bin
RET_CODE=$((RET_CODE + $?))
echo ""
echo "*******completed*********"
echo ""
echo ""
exit "${RET_CODE}"
