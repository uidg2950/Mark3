#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2017-2022 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Script: build_apss.sh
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
export BASE_DIR="${1:-$PWD}"
export CLOBBER=$2
export REPOSITORY=$3
export TARGET=${4}
export ONLY_FETCH=$5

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
source "${BASE_DIR}/.launchers/linux/artifactory.lib"

echo "Adding proxy variables"
export http_proxy="cntlm:3128"
export https_proxy="cntlm:3128"
export CAF_URL="https://dallas.source.codeaurora.org/quic/le/le/manifest.git"
#export CAF_URL="https://source.codeaurora.org/quic/le/le/manifest.git"

# Download local repo if not already available
header1 "Install repo tool"
install_repo

RET_CODE=0

# Calculate parameters
BUILD_DESCRIPTION=$(git describe)
BUILDID=$(get_qualcomm_buildid)

# Set the global download directory across builds
DL_DIR=$(set_dl_dir)
SSTATE_DIR=$(set_sstate_dir)
BB_NUMBER_THREADS=$(nproc)

#export DL_DIR SSTATE_DIR BB_NUMBER_THREADS
export DL_DIR BB_NUMBER_THREADS

# Calculate chipset suffix
CHIPSET=$(echo "${BUILDID//-/ }" | awk '{print $NF}')
[[ -z "${TARGET}" ]] && TARGET=$(calculate_chipset_target "${CHIPSET}")
[[ "${CHIPSET}" == "ERROR" ]] && bail "Missing chipset configuration"

echo "***************************************"
echo "                DETAILS"
echo
echo "BUILD_DESCRIPTION=${BUILD_DESCRIPTION}"
echo "BUILDID=${BUILDID}"
echo "REPOSITORY=${REPOSITORY}"
echo "CHIPSET=${CHIPSET}"
echo "TARGET=${TARGET}"
echo "CAF_URL=${CAF_URL}"
echo "DL_DIR=${DL_DIR}"
echo "SSTATE_DIR=${SSTATE_DIR}"
echo "SHELL=${SHELL}"
echo
echo "CLOBBER=${CLOBBER}"
echo "BASE_DIR=${BASE_DIR}"
echo "ONLY_FETCH=${ONLY_FETCH}"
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
apps_proc_dirs=($(find "${BASE_DIR}" -maxdepth 2 -type d -name apps_proc)) # Multiple occurrences
# Check if multiple token_value are declared
if [ "${#apps_proc_dirs[@]}" -eq 1 ]; then
    apps_proc_dir="${apps_proc_dirs[0]}"
elif [ "${#apps_proc_dirs[@]}" -ge 2 ]; then
    apps_proc_dir="${apps_proc_dirs[-1]}"
    echo "WARNING: multiple apps_proc declared, using last occurrence ${apps_proc_dir}"
else
    bail "ERROR: apps_proc_dir not found!"
fi

pushd "${apps_proc_dir}"

    header1 "Modify repo commands"

    # The next block needs to write literal expansions so they can be propagated till execution time
    # SC2016: Expressions don't expand in single quotes, use double quotes for that.
    # shellcheck disable=SC2016
    sed -i 's@${REPO} init@${REPO} init --quiet @g' syncbuild.sh            ## Reduce load on the logs
    # shellcheck disable=SC2016
    sed -i 's@${REPO} init@${REPO} init --no-clone-bundle @g' syncbuild.sh  ## Remove bundles

    sed -i -E 's@JOB=[[:digit:]]+@JOB=1@g' syncbuild.sh                       ## Reduce threads to 1
    sed -i 's@--no-tags@--quiet@g' syncbuild.sh                             ## In order to promote in buic server we need to download all the tags
    sed -i 's@--repo-url=[^ ][^ ]*@@g' syncbuild.sh                         ## Remove repo variants
    sed -i 's@--repo-branch=[^ ][^ ]*@@g' syncbuild.sh                      ## Remove repo variants

    # Remove references to git protocol
    # Remove lines of code that replace git links to https links
    # git config of uidg4627@telematics-qcom14 container modified
    # [url "https://source.codeaurora.org/"] insteadOf = git://source.codeaurora.org
    # [url "https://codeaurora.org/"] insteadOf = git://codeaurora.org

    # Add a repo sync --hard to overcome the previous git clean
    # shellcheck disable=SC2016
    match_pattern='${REPO} sync'
    insert_repo_forall="\${REPO} forall -c 'git reset --hard'"
    sed -i "/${match_pattern}/ a ${insert_repo_forall}" syncbuild.sh

    # At this point repo sync are already finish we can proceed to add commands

    # Turn off -D (debug mode)
    match_pattern="  cd poky"
    insert_no_debug="  [ -f build/conf/set_bb_env.sh ] && sed -i 's/bitbake -D/bitbake/g' build/conf/set_bb_env.sh"
    sed -i "/${match_pattern}/ a ${insert_no_debug}" syncbuild.sh

    # Whitelist the SSTATE_DIR so we can cache our builds
    insert_sstate_dir="  [ -f build/conf/set_bb_env.sh ] && sed -i 's/DL_DIR/DL_DIR SSTATE_DIR/g' build/conf/set_bb_env.sh"
    sed -i "/${match_pattern}/ a ${insert_sstate_dir}" syncbuild.sh

    # Interesting that the targets for building both regular and perf images need an extra 's' not supported as TARGET
    # Replace references to images(s) -> image so we can directly support the build command
    # This entry point is located after the sync is complete and before the execution starts
    match_pattern="  cd poky"
    inject_target='[ -f build/conf/set_bb_env.sh ] && sed -i "s/-images/-image/g" build/conf/set_bb_env.sh'
    sed -i "/${match_pattern}/ a ${inject_target}" syncbuild.sh

    # This entry point is located after the sync is complete and before the execution starts
    match_pattern="# Set build command."

    # Once vendor moved its source code, once fixed on selinux layer this can be removed
    meta_directories_root="${apps_proc_dir}/poky/meta"
    replace_tresys="find ${meta_directories_root}\* -type f -exec sed -i 's@git://github.com/TresysTechnology@https://github.com/SELinuxProject@g' {} \+"
    sed -i "/${match_pattern}/ a ${replace_tresys}" syncbuild.sh

    # Add patch for python-protobuf
    python_protobuf_dir="${apps_proc_dir}/poky/meta-qti-bsp/recipes-devtools/python"
    python_protobuf_append="${python_protobuf_dir}/python-protobuf_%.bbappend"
    replace_echo="[ -d ${python_protobuf_dir} ] && echo -e \"do_install_prepend () {\n\texport https_proxy=\\\\\"cntlm:3128\\\\\"\n}\" > ${python_protobuf_append}"
    sed -i "/${match_pattern}/ a ${replace_echo}" syncbuild.sh

    # Extract poky version in order to speed the build with the sstate.yoctoproject.org repository
    # 1) Calculate the poky version
    # 2) Strip the previous version for SSTATE_MIRRORS
    # 3) Update with the new value pointing to sstate.yoctoproject.org
    local_conf="${apps_proc_dir}/poky/build/conf/local.conf"
    # Fermi uses meta-poky while Bell/Watson stick to meta-yocto
    poky_conf="${apps_proc_dir}/poky/meta-*/conf/distro/poky.conf"
    insert_distro_version="DISTRO_VERSION=\$(sed -nr 's@^DISTRO_VERSION = \"(.*)\"@\\\\1@p' ${poky_conf})"
    delete_sstate_mirrors="sed -i '/^SSTATE_MIRRORS/d' ${local_conf}"
    update_sstate_mirrors="echo -e \"SSTATE_MIRRORS ?= \\\\\"file://.* http://sstate.yoctoproject.org/\${DISTRO_VERSION}/PATH;downloadfilename=PATH\\\\\"\" >> ${local_conf}"
    sed -i -e "/${match_pattern}/ a ${insert_distro_version}" \
           -e "/${match_pattern}/ a ${delete_sstate_mirrors}" \
           -e "/${match_pattern}/ a ${update_sstate_mirrors}" \
            syncbuild.sh

    # Interesting that the targets for building both regular and perf images need an extra 's' not supported as TARGET
    # Force the value for TARGET to our needs and skip the validations done in syncbuild.sh
    # This entry point is located after the sync is complete and before the execution starts
    inject_target="TARGET=${TARGET}"
    sed -i "/${match_pattern}/ a ${inject_target}" syncbuild.sh

    # Only fetch flag
    if [ "${ONLY_FETCH}" == "true" ]; then
        echo "Sync Qualcomm tags into Conti repositories"
        sed -i "/${BUILD_CMD}/d" syncbuild.sh
    fi

    # Show all differences
    git diff -- syncbuild.sh
    # END: syncbuild.sh

    set -x
    export LC_ALL=en_US.UTF-8
    export LANG=en_US.UTF-8
    export LANGUAGE=en_US.UTF-8
    set +x

    echo "bash syncbuild.sh ${BUILDID} ${TARGET}"
    bash syncbuild.sh "${BUILDID}" "${TARGET}"
    RET_CODE=$((RET_CODE + $?))

    [ ${RET_CODE} -ne 0 ] && echo "ERROR: syncbuild.sh failed with [${RET_CODE}] code"
    # Return the code to the previous commit
    git checkout -- syncbuild.sh

    echo "Package intermediate artifacts"
    for package in "refpolicy-mls"; do
        echo "> package_artifacts ${REPOSITORY} ${package}"
        package_artifacts "${REPOSITORY}" "${package}"
        ARTIFACTS=$( find ${apps_proc_dir}/poky/build/tmp-glibc/deploy/images/ -regextype posix-extended -regex ".*(refpolicy|patches)\.tar.*");
        for paths in $ARTIFACTS; do
              file_name="${paths##*/}";
              file_path=${paths%$file_name};
              echo -e "> upload artifacts :\n${file_path}\n ${REPOSITORY}\n ${BUILDID}\n ${file_name}\n ${DRY_RUN}"
              upload_artifacts "${file_path}" "${REPOSITORY}" "${BUILDID}" "${file_name}" "${DRY_RUN}"
              RET_CODE=$((RET_CODE + $?))
        done
    done

popd # apps_proc

# Copy the 4K image to the root dir
echo "Promoting 4K images to the root dir"
if [ -f ./common/config/contents_4k.xml ]; then
    cp -v --backup=numbered ./common/config/contents_4k.xml contents.xml
fi

# Generate a symbolic link to the build resources so Jenkins can take care of it.
ln -sfv $(realpath --relative-to="${PWD}" "${apps_proc_dir}/poky/build") "${BASE_DIR}/build"

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
exit ${RET_CODE}
