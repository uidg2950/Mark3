#!/bin/bash
# *****************************************************************************
# *
# *   (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: build_bullseye.sh
# *
# *   Description:
# *
# *****************************************************************************
LOGFILE="`dirname $0`/`basename $0 | cut -d. -f1`.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee $LOGFILE);

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"
if [ "$#" -lt 3 -o "$#" -gt 6 ]; then
    echo "Illegal number of parameters: $#"
    echo "USAGE: `basename $0` <BASELINE_NAME> <MODULE> [KLOCWORK_PROJECT] [KLOCWORK_SERVER] [RELEASE_ID]"
    echo "  MODULE:  [APP|MODEM]"
    echo "  KLOCWORK_PROJECT:  e.g: OTP_Conti_Pckgs | OTP_Conti_Pckgs_2.y"
    echo "  KLOCWORK_PROJECT:  e.g: zuasxxxx.zu.mx.conti.de:8098"
    echo "  RELEASE_ID:        e.g: otp-2.y"
    exit 1
fi

# COMMAND-LINE ARGUMENTS
WORKSPACE=${1}
BASELINE_NAME=${2}
MODULE=${3}
KLOCWORK_PROJECT=${4}
KLOCWORK_SERVER=${5}
RELEASE_ID=${6}
FLAVOR=${7}

echo "Importing ${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"
echo "Importing ${WORKSPACE}/.launchers/linux/klocwork.lib"
source "${WORKSPACE}/.launchers/linux/klocwork.lib"

# LOCAL VARIABLES
PROD_STR=$(check_and_get_prod_str ${FLAVOR})

BANNER_FILE=$(find ${WORKSPACE}/release -name make_banner -print -quit)
BULLSEYE_DIR="/u01/app/bullseye"
BULLSEYE_FLAG="BULLSEYE VARIABLES"
ENV_COMMON="${WORKSPACE}/.build/env-common"
COV_TARGET_ENV="${WORKSPACE}/package/conti/conti-fs/fsskel/etc/BullseyeCoverageEnv.txt"
COV_EXCLUDE=''

# BULLSEYE_RESOURCES
BULLSEYE_RESOURCES="${WORKSPACE}/.launchers/linux/bullseye"
COV_EXCLUDE_TARGETS="${BULLSEYE_RESOURCES}/BullseyeCoverageTargetExclusions.txt"

# Parse the target exclusions
sed -i -e 's/#.*$//' -e '/^$/d' ${COV_EXCLUDE_TARGETS}  # remove comments
mapfile -t COV_EXCLUDE_TARGETS < ${COV_EXCLUDE_TARGETS}

if [ "${MODULE}" == "APP" ]; then
    COV_EXCLUDE_FILE="${BULLSEYE_RESOURCES}/BullseyeCoverageFileExclusions_${RELEASE_ID}"

    if [ ! -f "$HOME/.klocwork/ltoken" ]; then
        echo "There isn't klocwork ltoken file"
        exit 1
    fi

    kw_init ${KLOCWORK_SERVER} ${KLOCWORK_PROJECT}
    IFS=' ' read -ra PACKAGES <<< $(kw_modules)
    for package in "${COV_EXCLUDE_TARGETS[@]}"; do
        echo "Removing ${package} from targets to compile"
        PACKAGES=(${PACKAGES[@]/${package}})
    done

    header1 "Remove modules without target"
    PACKAGES_TMP=()  # Holds the final result
    PACKAGE_LIST_TARGET=($(get_package_list ${WORKSPACE}))
    for package in ${PACKAGES[@]}; do
        if [[ ! ${PACKAGE_LIST_TARGET[@]} =~ .*${package}.* ]]; then
            echo "WARNING: No target for ${package}, check the module list"
        else
            PACKAGES_TMP+=(${package})
        fi
    done
    PACKAGES=("${PACKAGES_TMP[@]}")

else
    PACKAGES=(conti-nad--cust-app-qmi conti-nad--wap-monitor conti-nadif qcom-modem)
    COV_EXCLUDE_FILE="${BULLSEYE_RESOURCES}/BullseyeCoverageFileExclusions_MODEM"
fi
COV_EXCLUDE="--import ${COV_EXCLUDE_FILE}"

# GLOBAL VARIABLES
export COVFILE="${WORKSPACE}/package/test.cov"
export PATH="${BULLSEYE_DIR}/tools/bin:${PATH}"
#export COVLM="${BULLSEYE_DIR}/license/BullseyeCoverageLicenseManagerLinux"
export COVLM="${BULLSEYE_DIR}/license/BullseyeCoverageLicenseManagerUbuntu"
export BULLSEYE_BIN_PATH="${BULLSEYE_DIR}/tools/bin"


# Main exeution
echo "Moving to: ${WORKSPACE}"
cd ${WORKSPACE}
if [ ! -e $COVLM ]; then
    echo "License location not mounted, run the following as root:"
    echo "mount ${BULLSEYE_DIR}/license"
    exit
fi


header1 "PREPARING ENVIRONMENT"
echo "BANNER_FILE     =     ${BANNER_FILE}"
echo "BASELINE_NAME   =     ${BASELINE_NAME}"
echo "WORKSPACE       =     ${WORKSPACE}"
echo "COV_EXCLUDE_FILE=     ${COV_EXCLUDE_FILE}"
echo "COVFILE         =     ${COVFILE}"
echo "ENV_COMMON      =     ${ENV_COMMON}"
echo "PACKAGES        =     ${PACKAGES[@]}"
echo "PROJECT_ROOT    =     ${WORKSPACE}"


header1 "ICKY HACK! ICKY HACK"
grep "${BULLSEYE_FLAG}" "${ENV_COMMON}"
if [ $? != 0 ]; then
    echo "# ${BULLSEYE_FLAG}" | tee --append ${ENV_COMMON}
    echo "export LD_LIBRARY_PATH=${BULLSEYE_DIR}/tools/lib:\${LD_LIBRARY_PATH}" | tee --append ${ENV_COMMON}
    echo "export PATH=${BULLSEYE_DIR}/tools/bin:\${PATH}" | tee --append ${ENV_COMMON}
else
    echo " ===== BULLSEYE: FLAG already present"
fi
cat ${ENV_COMMON}

header1 "REMOVING PREVIOUS COVFILE"
restore $COVFILE

header1 "CREATE INITIAL COVFILE from conti-ipc"
debug "cov01 --on --verbose"
cov01 --on --verbose

make conti-ipc-clobber ${PROD_STR} && \
make conti-ipc-uninstall ${PROD_STR} && \
make conti-ipc ${PROD_STR} VV=1;

debug "cov01 --off --verbose"
cov01 --off -v

header1 "Remove all region selections"
debug "covselect --deleteAll"
covselect --deleteAll --verbose

header1 "Import excludes and covfile"
debug "covselect \"$COV_EXCLUDE\" -f \"$COVFILE\" --verbose"
eval covselect "$COV_EXCLUDE" -f "$COVFILE" --verbose

header1 "List all regions"
debug "covselect --list --verbose"
covselect --list --verbose

header1 "Start coverage build"
debug "cov01 --on --verbose"
cov01 --on -v

OPTS="VV=1"
[ "${MODULE}" != "APP" ] && OPTS="BC=1 UNIT_TEST=1 ${OPTS}"

header1 "Cleaning previous compilation"
for pckg in ${PACKAGES[@]}; do
    make ${pckg}-clobber ${PROD_STR} && \
    make ${pckg}-purge ${PROD_STR} && \
    make ${pckg}-uninstall ${PROD_STR}
done

header1 "Generate Build Specification"
RET_CODE=0
echo "make ${PROD_STR} ${OPTS} J=1"
make ${PROD_STR} ${OPTS} J=1
RET_CODE=$?

debug "cov01 --off --verbose"
cov01 --off --verbose

header1 "Preparing conti-fs"
cp -v "${BULLSEYE_RESOURCES}/BullseyeCoverageEnv.txt" ${COV_TARGET_ENV}

echo "make conti-fs ${PROD_STR} V=1"
make conti-fs ${PROD_STR} V=1
RET_CODE=$((${RET_CODE}+$?))

echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} BE true ${PROD_STR}"
bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} BE true ${PROD_STR}
RET_CODE=$((${RET_CODE}+$?))

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
# ----------------------------------------------------------- #
