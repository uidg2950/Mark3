#!/usr/bin/env bash
#
# Script: build_boot.sh

echo "START: $(basename $0) $(date)"
source "${WORKSPACE}/.launchers/linux/qualcomm/qualcomm.lib"

if [[ "$#" -lt 2 || "$#" -gt 3 ]]; then
    echo "Illegal number of parameters"
    echo "USAGE: `basename $0` CLOBBER REPOSITORY"
    exit 1
fi

# Command line arguments
CLOBBER=${1}
REPOSITORY=${2}
VERBOSE=${3}


[[ -n "${VERBOSE}" ]] && VERBOSE="--verbose=${VERBOSE}"

if [ "${CLOBBER}" == "true" ]; then
    echo "Clean build environment"
    if [ -n "${WORKSPACE}" ]; then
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
BOOT_BUILDID=$(grep -E "BOOT" about.html | sed 's@<td>@@g; s@</td>@@g; s@[[:space:]]@@g' | tail -1)
WORKSPACE=${PWD}

# Build variables
export ARMHOME=$(fetch_revision "arm-rvct" "buic-scm:p1/package/arm/arm-rvct" "${arm_rvct_version}")
export ARMBIN="${ARMHOME}/bin64"
export ARMLIB="${ARMHOME}/lib"
export ARMINC="${ARMHOME}/include"
export ARMTOOLS="${arm_tool_version}"
export ARMLMD_LICENSE_FILE="30119@ls_rb_armlmd_ww_1.conti.de"

# We need to modify the path
export ARM_COMPILER_PATH="${ARMHOME}/bin64"
export PYTHON_PATH="$(dirname $(which python))"
export PATH="$MAKE_PATH:${PYTHON_PATH}:${ARM_COMPILER_PATH}:$PATH"

# FIXME: workaround
export ARMCC5_ASMOPT="--licretry --diag_suppress=9931"
export ARMCC5_CCOPT="--licretry --diag_suppress=9931"
export ARMCC5_FROMELFOPT="--licretry --diag_suppress=9931"
export ARMCC5_LINKOPT="--licretry --diag_suppress=9931"

# Starting on LE2.* hexagon expects to have the version for the compiler to be contained in the build
export HEXAGON_ROOT=$(fetch_revision "qcom-hexagon/${qcom_hexagon_version}" "buic-scm:p1/package/qualcomm/qcom-hexagon" "${qcom_hexagon_version}")
export IDL_ROOT=$(fetch_revision "qcom-idl-compiler" "buic-scm:p1/package/qualcomm/qcom-idl-compiler" "${qcom_idl_compiler_version}")

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_DESCRIPTION=${BUILD_DESCRIPTION}"
echo "BOOT_BUILDID=${BOOT_BUILDID}"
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
echo "BOOT_BUILDID=${BOOT_BUILDID}" | tee BOOT_BUILDID.properties

case "${REPOSITORY}" in
    mdm9650-le-?-1_amss_standard_oem )
        target_family="9x55"
        ;;
    mdm9607-le-?-0-1_amss_standard_oem )
        target_family="9x07"
        ;;
    sa415m-le-?-?_amss_standard_oem )
        target_family="sdx24"
        ;;
    *)
        target_family="ERROR"
        ;;
esac

echo "Start build"
boot_images_dir=($(find "${WORKSPACE}" -maxdepth 3 -type d -name boot_images))  # Watch out for multiple occurrences
boot_images_dir="${boot_images_dir[0]}"

pushd "${boot_images_dir}/build/ms"
    echo "bash build.sh TARGET_FAMILY=${target_family} --prod"
    bash build.sh TARGET_FAMILY=${target_family} --prod
    RET_CODE=$?
popd

[[ ${RET_CODE} -ne 0 ]] && echo "ERROR: ${0}.sh failed with [${RET_CODE}] code"

exit "${RET_CODE}"