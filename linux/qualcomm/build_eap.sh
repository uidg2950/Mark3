#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2019-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Script: build_eap.sh
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
echo "START: ${SCRIPT_NAME} $(date)"

[[ "$#" -lt 3 ]] && usage

usage(){
  echo "Usage: BASE_DIR CLOBBER REPOSITORY [TARGET]"
  echo -e "\t${SCRIPT_NAME} BASE_DIR CLOBBER REPOSITORY [TARGET]"
  exit 13
}

# Command line arguments
export BASE_DIR=$1
export CLOBBER=$2
export REPOSITORY=$3
export IMX8_BRANCH="${4:-imx-linux-sumo}"
export MACHINE="${5:-imx8qxpmek}"
export GOAL="${6:-core-image-minimal}"
export DISTRO="${7:-fslc-wayland}"

# Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
    header2 "PROMOTE ENV VARIABLES"
    echo "BUILDID=${BUILDID}" | tee BUILDID.properties
    echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
}
trap on_exit EXIT

source "${BASE_DIR}/.launchers/linux/common.lib"
source "${BASE_DIR}/.launchers/linux/qualcomm/qualcomm.lib"
source "${BASE_DIR}/.launchers/linux/qualcomm/poky.lib"

echo "Adding proxy variables"
export http_proxy="cntlm:3128"
export https_proxy="cntlm:3128"
#export CAF_URL="https://source.codeaurora.org/quic/le/le/manifest.git"
export CAF_URL="https://git.codelinaro.org/clo/le/le/manifest.git"

# Download local repo if not already available
header1 "Install repo tool"
install_repo

RET_CODE=0

# Calculate parameters
BUILD_DESCRIPTION=$(git describe)
BUILDID=$(get_qualcomm_buildid)
BASE_DIR=${PWD}

# Set the global download directory across builds
DL_DIR=$(set_dl_dir)
SSTATE_DIR=$(set_sstate_dir)
BB_NUMBER_THREADS=$(nproc)

export DL_DIR BB_NUMBER_THREADS

# Calculate chipset suffix
CHIPSET=$(echo "${BUILDID//-/ }" | awk '{print $NF}')
[ "${CHIPSET}" == "ERROR" ] && echo "ERROR: Missing chipset configuration" && exit 10

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_DESCRIPTION=${BUILD_DESCRIPTION}"
echo "BUILDID=${BUILDID}"
echo "REPOSITORY=${REPOSITORY}"
echo "CHIPSET=${CHIPSET}"
echo "CAF_URL=${CAF_URL}"
echo "IMX8_BRANCH=${IMX8_BRANCH}"
echo "IMX8_MANIFEST=${IMX8_MANIFEST}"
echo "MACHINE=${MACHINE}"
echo "GOAL=${GOAL}"
echo "DISTRO=${DISTRO}"
echo "DL_DIR=${DL_DIR}"
echo "SSTATE_DIR=${SSTATE_DIR}"
echo "SHELL=${SHELL}"
echo
echo "CLOBBER=${CLOBBER}"
echo "WORKSPACE=${BASE_DIR}"
echo
echo "***************************************"

if [ "${CLOBBER}" == "true" ]; then
    echo "Clean build environment"
    if [[ -n ${BASE_DIR} ]]; then
        pushd "${BASE_DIR}"
            git_clean
        popd
    fi
    echo "git reset --hard"
    git reset --hard
fi

header1 "Start build"
apps_proc_dir=($(find "${WORKSPACE}" -maxdepth 2 -type d -name apps_proc))  # Watch out for multiple occurrences
# Check if multiple token_value are declared
if [ "${#apps_proc_dir[@]}" -eq 1 ]; then
    apps_proc_dir="${apps_proc_dir[0]}"
elif [ "${#apps_proc_dir[@]}" -ge 2 ]; then
    apps_proc_dir="${apps_proc_dir[-1]}"
    echo "WARNING: multiple apps_proc declared, using last occurrence ${apps_proc_dir}"
else
    echo "ERROR: apps_proc_dir not found!"; exit 1
fi

pushd "${apps_proc_dir}"
    header1 "Modify repo commands"
    sed -i "s@${REPO} init@${REPO} init --quiet @g" syncbuild.sh            ## Reduce load on the logs
    sed -i 's@--no-tags@--quiet@g' syncbuild.sh                             ## In order to promote in buic server we need to download all the tags
    sed -i 's@--repo-url=[^ ][^ ]*@@g' syncbuild.sh                         ## Remove repo variants
    sed -i 's@--repo-branch=[^ ][^ ]*@@g' syncbuild.sh                      ## Remove repo variants
    
    # Disable sslVerify as a workaround to avoid "Unable to get local issuer certificate"
    match_pattern='${REPO} init'
    inject_sslVerify_false="export GIT_SSL_NO_VERIFY=true"
    sed -i "/${match_pattern}/ a ${inject_sslVerify_false}" syncbuild.sh


    # Remove references to git protocol
    match_pattern="\${REPO} init"

    # Add patch for python-protobuf
    python_protobuf_dir="${apps_proc_dir}/poky/meta-qti-bsp/recipes-devtools/python"
    python_protobuf_append="${python_protobuf_dir}/python-protobuf_%.bbappend"
    replace_echo="[ -d ${python_protobuf_dir} ] && echo -e \"DEPENDS += \\\\\"python-six\\\\\"\" > ${python_protobuf_append}"
    sed -i "/${match_pattern}/ a ${replace_echo}" syncbuild.sh

    # Add buildhistory feature
    match_pattern="# Set build command."
    buildhistory_cmd="[[ -f ./conf/local.conf ]] && echo -e \'INHERIT += \"buildhistory\"\\\nBUILDHISTORY_COMMIT = \"1\"\\\n\' >> ./conf/local.conf"
    sed -i "/${match_pattern}/ a ${buildhistory_cmd}" syncbuild.sh

    # Show all differences
    git diff -- syncbuild.sh

    # the pre-compiled binaries have a problem with the directory files being duplicated
    skip_dir_files "sources/meta-qti-eap-prop/recipes-core/diag/diag_git.bbappend"

    # END: syncbuild.sh

    # Start build
    set -x;

    export LC_ALL=en_US.UTF-8
    export LANG=en_US.UTF-8
    export LANGUAGE=en_US.UTF-8

    echo "bash -x syncbuild.sh ${BUILDID} ${TARGET:-unknown} ${CAF_URL}"
    bash -x syncbuild.sh "${BUILDID}" "${TARGET:-unknown}" "${CAF_URL}"
    RET_CODE=$((RET_CODE + $?))
    set +x;

    # Return the code to the previous commit
    git checkout -- syncbuild.sh
popd # apps_proc
[[ "${RET_CODE}" -ne 0 ]] && bail "syncbuild.sh failed with [${RET_CODE}] code"

echo "Calculate kernel version(s)"
# e.g.:linux-imx-4.14.98/ -> 4.14.98
recipes_kernel_linux="${apps_proc_dir}/sources/meta-qti-eap/recipes-kernel/linux"
linux_version=$(find "${recipes_kernel_linux}" -maxdepth 1 -type d -name 'linux-imx*' | sort -V | tail -1 | sed -Es 's/.*-(.*)/\1/g')
echo "linux_version=${linux_version}"

# Download i.MX8 repo
IMX8_SOURCES="${WORKSPACE}/imx8_sources"
mkdir -p "${IMX8_SOURCES}"
pushd "${IMX8_SOURCES}"
    set -x;
    repo init -u https://source.codeaurora.org/external/imx/imx-manifest -b "${IMX8_BRANCH}" --no-clone-bundle --quiet
    RET_CODE=$((RET_CODE + $?))

    # e.g.: imx-4.14.98-2.0.0_ga.xml / imx-4.14.78-1.0.0_ga.xml
    if [[ -z "${IMX8_MANIFEST}" ]] || [[ "${IMX8_MANIFEST}" == "null" ]]; then
      IMX8_MANIFEST=$(find .repo/manifests -name "imx-${linux_version}*ga*" -printf "%f\n")
    fi

    repo sync -c -j4 -m "${IMX8_MANIFEST:?Manifest not defined}" --quiet
    RET_CODE=$((RET_CODE + $?))

    set +x;
popd
[[ "${RET_CODE}" -ne 0 ]] &&  bail "Failed to sync ${IMX8_BRANCH}:${IMX8_MANIFEST}"

# Copy the EAP package inside the AP repo:
if [[ -d "${apps_proc_dir}" ]]; then


    echo "Remove non-QTI projects from the workspace"
    rm -rf "${apps_proc_dir}/sources/poky"
    rm -rf "${apps_proc_dir}/sources/meta-openembedded"
    rm -rf ${apps_proc_dir}/sources/meta-freescale*

    echo "> Copy meta-build packages from QTI"
    echo "> rsync -a --stats --exclude='build' '${apps_proc_dir}/' '${IMX8_SOURCES}'"
    rsync -a --stats --exclude="build" "${apps_proc_dir}/" "${IMX8_SOURCES}"
fi

# Integration steps taken from '80-PN065-44'
# 1) Add the machine configuration changes:

# 1a) Calculate the target. qemuarm64 is the closes thing we have for imx8 right now.
#     If TARGET is not available use 'eap-imx64-cv2x' instead
TARGET="eap-imx64-cv2x"
QEMUARM64_CONF="${IMX8_SOURCES}/sources/meta-qti-eap/conf/machine/qemuarm64.conf"
if [[ -f "${QEMUARM64_CONF}" ]]; then
    TARGET=$(grep '^TARGET =' "${QEMUARM64_CONF}" | sed -E 's/TARGET = "(.*)"/\1/g')
fi

# 1b) Add the TARGET to the machine config
YOCTO_MACHINE_FILE="${IMX8_SOURCES}/sources/meta-fsl-bsp-release/imx/meta-bsp/conf/machine/${MACHINE}.conf"
if [[ -f "${YOCTO_MACHINE_FILE}" ]]; then
    # 2) Mask the systemd bbappend file
    if ! grep 'START: APPEND EAP CHANGES' -q "${YOCTO_MACHINE_FILE}"; then
        echo "Patching ${YOCTO_MACHINE_FILE}"
        patch_machine_file "${YOCTO_MACHINE_FILE}" "${linux_version}"
    else
        echo "File ${YOCTO_MACHINE_FILE} already patched"
    fi
else
    bail "YOCTO_MACHINE_FILE is not present"
fi
# 1c) Report the TARGET being used
header2 "Report calculated TARGET"
[[ -f "${YOCTO_MACHINE_FILE}" ]] && grep '^TARGET = ' "${YOCTO_MACHINE_FILE}"

# 3) Add the EAP bundle package groups to the image recipe:
IMAGE_RECIPE_FILE=$(find "${IMX8_SOURCES}/sources" -name "${GOAL}.bb" | head -1)
if [[ -f "${IMAGE_RECIPE_FILE}" ]]; then
    if ! grep 'START: APPEND EAP CHANGES' -q "${IMAGE_RECIPE_FILE}"; then
        cat <<EOF >> "${IMAGE_RECIPE_FILE}"
# START: APPEND EAP CHANGES
IMAGE_INSTALL += "packagegroup-telematics-utils"
IMAGE_INSTALL += "packagegroup-telematics-qti"
IMAGE_INSTALL_append_cv2x += "packagegroup-telematics-cv2x-qti"
# END: APPEND EAP CHANGES
EOF
    else
        echo "File ${IMAGE_RECIPE_FILE} already patched"
    fi
else
    bail "IMAGE_RECIPE_FILE not found"
fi

# 4) Add the EAP meta layers to the bblayers base file
BBLAYERS_CONF=$(find "${IMX8_SOURCES}/sources" -name 'bblayers.conf')
if [[ -f "${BBLAYERS_CONF}" ]]; then
    if ! grep 'START: APPEND EAP CHANGES' -q "${BBLAYERS_CONF}"; then
        patch_bb_layers "${BBLAYERS_CONF}" "${linux_version}"
    else
        echo "File ${BBLAYERS_CONF} already patched"
    fi
else
    bail "BBLAYERS_CONF not found"
fi
set +x;

pushd "${IMX8_SOURCES}"
    # Accept End User License Agreement (EULA) automatically
    setup_environment=$(realpath "setup-environment")
    sed -i 's/read REPLY/REPLY=y/' "${setup_environment}"
    sed -i 's/more -d/#more -d/' "${setup_environment}"

    # Run the build command:
    INIT_SCRIPT=$([[ -f "imx-setup-release.sh" ]] && echo "imx-setup-release.sh" || echo "fsl-setup-release.sh")
    MACHINE="${MACHINE}" DISTRO="${DISTRO}" source "${INIT_SCRIPT}" -b build
    RET_CODE=$((RET_CODE + $?))

    header1 "Compile"

    # FIXME: problems with the proxy
    fix_gpu_sdk "${IMX8_SOURCES}"

    # Enable information gathering using Yocto's buildhistory
    enable_buildhistory

    bitbake "${GOAL}" -k
    RET_CODE=$((RET_CODE + $?))

    # Save a brief version of bitbake environment info for debug and release tracking purposes
    bitbake -e | grep -E '^[[:alnum:]_-]*=[[:alnum:]_-]*' > "${BASE_DIR}/bitbake_env"

popd
[ "${RET_CODE}" -ne 0 ] && echo "ERROR: syncbuild.sh failed with [${RET_CODE}] code"

# Generate a softlink to the build resources so Jenkins can take care of it.
ln -sfv $(realpath --relative-to="${PWD}" "${IMX8_SOURCES}/build") "${WORKSPACE}/build"

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
exit ${RET_CODE}
