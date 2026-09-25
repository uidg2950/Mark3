#!/usr/bin/env bash
# *****************************************************************************
# *
# *   (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: build_update_banner.sh
# *
# *   Description:
# *     Intended to follow the steps involving the update package creation.
# *     After build_bullseye.sh completes and test.cov images are generated
# *     this script is responsiable to create a delta between the images
# *     with a single change in the banner file to update the string with a
# *     custom value
# *****************************************************************************
LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee $LOGFILE);

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"
if [ "$#" -lt 2 ] || [ "$#" -gt 5 ]; then
    echo "Illegal number of parameters"
    echo "USAGE: `basename $0` <BASELINE_NAME> <SUFFIX> [BUILD_FLAG] [PROD_STR]"
    exit 1
fi

# COMMAND-LINE ARGUMENTS
WORKSPACE=$1
BASELINE_NAME=$2
SUFFIX=$3
BUILD_FLAG=$4
PROD_STR=$5
[ "$PROD_STR" ] || PROD_STR="devel"

RET_CODE=0

echo "Importing ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

# LOCAL VARIABLES
release_dir=$( [ -d "${WORKSPACE}/sdk" ] && echo "sdk" || echo "release")
BANNER_FILE=$(find ${WORKSPACE}/${release_dir} -name make_banner -print -quit)
NEW_DATE="$(date +%Y)"
NEW_BANNER=$(echo "${BASELINE_NAME}-${SUFFIX}" | tr [a-z] [A-Z])

# Main execution
pushd ${WORKSPACE}

# Try to locate banner file accordingly to involved development line
if [[ ! -e "${BANNER_FILE}" ]]; then
    # By default conti-fs contains the banner file
    package="conti-fs"

    PACKAGE_LIST_TARGET=($(get_package_list ${WORKSPACE}))
    for p in "${PACKAGE_LIST_TARGET[@]}"; do
        if [[ "${p}"  =~ .*conti-hal-fs-.* ]]; then
            package=${p}
            break
        fi
    done

    echo "make ${package} ${PROD_STR}"
    make ${package} ${PROD_STR}

    BANNER_FILE=$(find ${WORKSPACE}/${release_dir} -name make_banner -print -quit)
    [[ ! -e "${BANNER_FILE}" ]] && bail "Banner file cannot be found at ${WORKSPACE}/${release_dir}"
fi

PREVIOUS_BANNER=$(get_banner_text "${BANNER_FILE}")

header1 "preparing environment"
echo "BANNER_FILE       =     ${BANNER_FILE}"
echo "BASELINE_NAME     =     ${BASELINE_NAME}"
echo "NEW_BANNER        =     ${NEW_BANNER}"
echo "NEW_DATE          =     ${NEW_DATE}"
echo "PREVIOUS_BANNER   =     ${PREVIOUS_BANNER}"

# ESCAPE ANY FORWARD SLASH
PREVIOUS_BANNER=$(echo ${PREVIOUS_BANNER} | sed 's@\/@\\\/@g')
header1 "update banner ${NEW_BANNER}"
echo "sed -i \"s/${PREVIOUS_BANNER}/${NEW_BANNER}/g\" ${BANNER_FILE}"
sed -i "s/${PREVIOUS_BANNER}/${NEW_BANNER}/g" ${BANNER_FILE}

echo "sed -i -E s@[0-9]{2,4}\ (Aumovio)@${NEW_DATE}\ \1@g ${BANNER_FILE}"
sed -i -E "s@[0-9]{2,4}\ (Aumovio)@${NEW_DATE}\ \1@g" ${BANNER_FILE}

header1 "RESULT BANNER"
echo "grep -i ${NEW_BANNER} ${BANNER_FILE}"
grep -i "${NEW_BANNER}" ${BANNER_FILE}

# also create a banner in 'tst' partition
# search if 'tst' directory exists in release dir...
TEST_DIR=$(find ${WORKSPACE}/${release_dir} -name tst -type d -print -quit)
if [[ "$TEST_DIR" != "" ]]; then
    header1 "Saving Baseline name for tst partition version..."
    echo "$BASELINE_NAME" > "$TEST_DIR/.version"
else
    echo "'tst' partition does not exist! Cannot create tst version file!"
fi

if [ "${BUILD_FLAG}" == "true" ]; then
    header1 "MAKE IMAGE"
    make image ${PROD_STR}
    RET_CODE=$((${RET_CODE} + $?))
fi

popd
echo "END: $(basename $0) [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #
