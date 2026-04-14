#!/usr/bin/env bash
#
# Script: build_modem.sh

echo "START: $(basename $0) $(date)"
source ${WORKSPACE}/.launchers/linux/qualcomm/qualcomm.lib

if [[ "$#" -lt 2 || "$#" -gt 3 ]]; then
    echo "Illegal number of parameters"
    echo "USAGE: `basename $0` CLOBBER REPOSITORY"
    exit 1
fi

# Command line arguments
CLOBBER=$1
REPOSITORY=$2
VERBOSE=$3


[ -n "${VERBOSE}" ] && VERBOSE="--verbose=${VERBOSE}"

if [ "${CLOBBER}" == "true" ]; then
    echo "Clean build environment"
    if [ ! -z ${WORKSPACE} ]; then
        echo "rm -rf ${WORKSPACE}/*"
        rm -rf ${WORKSPACE}/*
    fi
    git reset --hard
fi

# Calculate chipset suffix
APSS_BUILDID=$(get_qualcomm_buildid)
CHIPSET=$(echo "${APSS_BUILDID//-/ }" | awk '{print $NF}')
[ "${CHIPSET}" == "ERROR" ] && echo "ERROR: Missing chipset configuration" && exit 10

# calculate_tools
toolchain=$(calculate_modem_tools ${REPOSITORY})
arm_rvct_version=$(echo "${toolchain}" | cut -d: -f1)
arm_tool_version=$(echo "${toolchain}" | cut -d: -f2)
qcom_hexagon_version=$(echo "${toolchain}" | cut -d: -f3)
qcom_idl_compiler_version=$(echo "${toolchain}" | cut -d: -f4)

# Calculate parameters
BUILD_DESCRIPTION=$(git describe)
MODEM_BUILDID=$(grep -E "MPSS" about.html | sed 's@<td>@@g; s@</td>@@g; s@[[:space:]]@@g' | tail -1)
WORKSPACE=${PWD}

# Build variables
export ARMHOME=$(fetch_revision "arm-rvct" "buic-scm:p1/package/arm/arm-rvct" "${arm_rvct_version}")
export ARMPATH=${ARMHOME}
export ARMBIN="${ARMHOME}/linux-pentium"
export ARMLIB="${ARMHOME}/lib"
export ARMINC="${ARMHOME}/include/unix"
export ARMTOOLS="${arm_tool_version}"

# Starting on LE2.* hexagon expects to have the version for the compiler to be contained in the build
export HEXAGON_ROOT=$(fetch_revision "qcom-hexagon/${qcom_hexagon_version}" "buic-scm:p1/package/qualcomm/qcom-hexagon" "${qcom_hexagon_version}")
export IDL_ROOT=$(fetch_revision "qcom-idl-compiler" "buic-scm:p1/package/qualcomm/qcom-idl-compiler" "${qcom_idl_compiler_version}")

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_DESCRIPTION=${BUILD_DESCRIPTION}"
echo "MODEM_BUILDID=${MODEM_BUILDID}"
echo "SHELL= ${SHELL}"
echo
echo "CLOBBER=${CLOBBER}"
echo "WORKSPACE=${WORKSPACE}"
echo
echo "arm_rvct_version=${arm_rvct_version}"
echo "arm_tool_version=${arm_tool_version}"
echo "qcom_hexagon_version=${qcom_hexagon_version}"
echo "qcom_idl_compiler_version=${qcom_idl_compiler_version}"
echo
echo "ARMHOME       = ${ARMHOME}"
echo "ARMBIN        = ${ARMBIN}"
echo "ARMLIB        = ${ARMLIB}"
echo "ARMINC        = ${ARMINC}"
echo "ARMTOOLS      = ${ARMTOOLS}"
echo
echo "HEXAGON_ROOT  = ${HEXAGON_ROOT}"
echo "IDL_ROOT      = ${IDL_ROOT}"
echo
echo "***************************************"

echo "Promote IDs"
echo "BUILD_DESCRIPTION=${BUILD_DESCRIPTION}" | tee BUILD_DESCRIPTION.properties
echo "MODEM_BUILDID=${MODEM_BUILDID}" | tee MODEM_BUILDID.properties

case "${REPOSITORY}" in
    mdm9650-le-?-1_amss_standard_oem )
        variant="9655.gen.prod"
        ;;
    mdm9650-le-2-3_amss_standard_oem )
        variant="9655.autonch.prod"
        ;;
    mdm9607-le-1-0-1_amss_standard_oem )
        variant="9607.gen.prod"
        ;;
    mdm9607-le-2-0-1_amss_standard_oem )
        variant="9607.genns.prod"
        ;;
    sa515m-le-2-0_amss_standard_oem )
        variant="sdx55.gen.prod"
        ;;
    *)
        variant="ERROR"
        ;;
esac

echo "Protobuf Installation"

#echo "wget https://jpa.kapsi.fi/nanopb/download/nanopb-0.3.6-linux-x86.tar.gz"
#wget https://jpa.kapsi.fi/nanopb/download/nanopb-0.3.6-linux-x86.tar.gz

echo "tar -xzvf ${WORKSPACE}/.../nanopb-0.3.6-linux-x86.tar.gz"
tar -xzvf ${WORKSPACE}/../nanopb-0.3.6-linux-x86.tar.gz

echo "mkdir -p SA515M_modem/modem_proc/ssc/api/nanopb"
mkdir -p ${WORKSPACE}/SA515M_modem/modem_proc/ssc/api/nanopb

echo " Define PB_FIELD_16BIT "
echo "sed -i 's/\/\* #define PB_FIELD_16BIT 1 \*\//#define PB_FIELD_16BIT 1/g' ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb.h"
sed -i 's/\/\* #define PB_FIELD_16BIT 1 \*\//#define PB_FIELD_16BIT 1/g' ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb.h

echo "Copy of pb.h, pb_common.h, pb_decode.h and pb_encode.h"
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb_common.h  ${WORKSPACE}/SA515M_modem/modem_proc/ssc/api/nanopb/
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb_encode.h ${WORKSPACE}/SA515M_modem/modem_proc/ssc/api/nanopb/
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb_decode.h ${WORKSPACE}/SA515M_modem/modem_proc/ssc/api/nanopb/
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb.h ${WORKSPACE}/SA515M_modem/modem_proc/ssc/api/nanopb/

echo " Create some directories "
mkdir -p ${WORKSPACE}/SA515M_modem/modem_proc/ssc/tools/nanopb
mkdir -p ${WORKSPACE}/SA515M_modem/modem_proc/ssc/utils/nanopb/pb
mkdir -p ${WORKSPACE}/SA515M_modem/modem_proc/ssc/utils/nanopb/src

echo " Copying directories "
cp -r ${WORKSPACE}/nanopb-0.3.6-linux-x86/generator  SA515M_modem/modem_proc/ssc/tools/nanopb/
cp -r ${WORKSPACE}/nanopb-0.3.6-linux-x86/generator-bin/*  SA515M_modem/modem_proc/ssc/tools/nanopb/generator/
cp -r ${WORKSPACE}/nanopb-0.3.6-linux-x86/generator/proto/google  SA515M_modem/modem_proc/ssc/utils/nanopb/pb/
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/generator/proto/nanopb.proto  SA515M_modem/modem_proc/ssc/utils/nanopb/pb/
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb_encode.c  SA515M_modem/modem_proc/ssc/utils/nanopb/src/
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb_decode.c  SA515M_modem/modem_proc/ssc/utils/nanopb/src/
cp ${WORKSPACE}/nanopb-0.3.6-linux-x86/pb_common.c  SA515M_modem/modem_proc/ssc/utils/nanopb/src/

echo " Update permissions for the nanopb executables "
chmod +x ${WORKSPACE}/SA515M_modem/modem_proc/ssc/tools/nanopb/generator/protoc
chmod +x ${WORKSPACE}/SA515M_modem/modem_proc/ssc/tools/nanopb/generator/protoc.bin
chmod +x ${WORKSPACE}/SA515M_modem/modem_proc/ssc/tools/nanopb/generator/protoc-gen-nanopb

echo "Start build"
pushd SA515M_modem/modem_proc/build/ms
echo "bash -x build.sh ${variant} -k ${VERBOSE}"
bash -x build.sh "${variant}" -k ${VERBOSE}

RET_CODE=$?

if [ ${RET_CODE} -ne 0 ]; then
    echo "ERROR: ${0}.sh failed with [${RET_CODE}] code"
    exit ${RET_CODE}
fi

popd
