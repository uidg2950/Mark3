#!/usr/bin/env bash
#
# Script: build_tz.sh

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
TZ_BUILDID=$(grep -E "TZ" about.html | sed 's@<td>@@g; s@</td>@@g; s@[[:space:]]@@g' | tail -1)
WORKSPACE=${PWD}

# Build variables
export ARMHOME=$(fetch_revision "arm-rvct" "buic-scm:p1/package/arm/arm-rvct" "${arm_rvct_version}")
export ARMPATH="${ARMHOME}"
export ARMBIN="${ARMHOME}/bin"
export ARMLIB="${ARMHOME}/lib"
export ARMINC="${ARMHOME}/include"
export ARMINCLUDE="${ARMINC}"
export ARMTOOLS="${arm_tool_version}"
export ARMLMD_LICENSE_FILE="30119@ls_rb_armlmd_ww_1.conti.de"

# We need to modify the path
export ARM_COMPILER_PATH="${ARMBIN}"
export PYTHON_PATH="$(dirname $(which python))"
export PATH="${MAKE_PATH}:${PYTHON_PATH}:${ARM_COMPILER_PATH}:$PATH"

# FIXME: workaround
export ARMCC5_ASMOPT="--licretry --diag_suppress=9931"
export ARMCC5_CCOPT="--licretry --diag_suppress=9931"
export ARMCC5_FROMELFOPT="--licretry --diag_suppress=9931"
export ARMCC5_LINKOPT="--licretry --diag_suppress=9931"

# TZ Build configuration
export SCONS_OVERRIDE_NUM_JOBS="1"

# Starting on LE2.* hexagon expects to have the version for the compiler to be contained in the build
export HEXAGON_ROOT=$(fetch_revision "qcom-hexagon/${qcom_hexagon_version}" "buic-scm:p1/package/qualcomm/qcom-hexagon" "${qcom_hexagon_version}")
export IDL_ROOT=$(fetch_revision "qcom-idl-compiler" "buic-scm:p1/package/qualcomm/qcom-idl-compiler" "${qcom_idl_compiler_version}")

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_DESCRIPTION=${BUILD_DESCRIPTION}"
echo "TZ_BUILDID=${TZ_BUILDID}"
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
echo "ARMPATH       = ${ARMPATH}"
echo "ARMBIN        = ${ARMBIN}"
echo "ARMLIB        = ${ARMLIB}"
echo "ARMINC        = ${ARMINC}"
echo "ARMINCLUDE    = ${ARMINCLUDE}"
echo "ARMTOOLS      = ${ARMTOOLS}"
echo
echo "HEXAGON_ROOT  = ${HEXAGON_ROOT}"
echo "IDL_ROOT      = ${IDL_ROOT}"
echo
echo "ARM_COMPILER_PATH = ${ARM_COMPILER_PATH}"
echo
echo "***************************************"

echo "Promote IDs"
echo "BUILD_DESCRIPTION=${BUILD_DESCRIPTION}" | tee BUILD_DESCRIPTION.properties
echo "TZ_BUILDID=${TZ_BUILDID}" | tee TZ_BUILDID.properties

case "${REPOSITORY}" in
    mdm9650-le-?-1_amss_standard_oem )
        chipset="mdm9x55"
        ;;
    mdm9607-le-?-0-1_amss_standard_oem )
        chipset="mdm9x07"
        ;;
    *)
        chipset="ERROR"
        ;;
esac

# FIXME: values hardcoded
echo "FIXME: workaround for fixed environment"
#sed -i 's@source @./@g' trustzone_images/build/ms/build.sh
rm trustzone_images/build/ms/setenv.sh

echo "Start build"
pushd trustzone_images/build/ms
echo "bash -x build.sh CHIPSET=${chipset} tz"
bash -x build.sh CHIPSET=${chipset} tz
RET_CODE=$?
popd

# FIXME: reset the value for the source file
git checkout -- trustzone_images/build/ms/build.sh

if [ ${RET_CODE} -ne 0 ]; then
    echo "ERROR: $(basename ${0}) failed with [${RET_CODE}] code"
    exit ${RET_CODE}
fi