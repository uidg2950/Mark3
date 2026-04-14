#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: git-lfs-puller.sh
# *  Important: TP started to push git-lfs releases on ~May 11th 2022 for
# *             sa(4|5)15m, so baselines older than that are not supported here
# *             and can be downloaded directly from Gerrit.
# *             However, this script is fully compatible with non-lfs releases
# *             still not migrated to git-lfs like imx8.
# *
# *****************************************************************************

usage() {
    echo "
    Description: Current implementation of git-lfs for release areas does not
    allow to download/inspect real file contents from traditional
    GUI tools like Gerrit or Artifactory. Lfs objects are downloaded
    instead. This script receives a baseline version name to:
    1) Download/configure a release area compatible with git/lfs.
    2) Perform a git-lfs checkout to link lfs objects with real files
    from Artifactory.
    3) Generate a .tar.gz file with contents of release/*

    Usage: $(basename $0) <BASELINE_VERSION>
    e.g.: $(basename $0) otp-sa515m-le-2-1-3.1.13.38"
}

[[ "$#" -lt 1 ]] && { usage; exit 1; }

export bld_top_dir=$(pwd)
export bld_script_dir=${bld_top_dir}/tools/build/scripts
MANIFESTS_DIR=${bld_top_dir}/.repo/manifests
layer_dir=${bld_top_dir}/layers/project
bld_dry_run=0
bld_log_dir=${bld_top_dir}

baseline_version=$1
lfs_param=$2
use_lfs=${lfs_param:=""}

# Use repo to initialize a workspace with a known structure needed to call
# Vivace tools like 'get_token()' and 'pull_release_area()'
repo init -u buic-scm:p1/project/otp/manifest -b ${baseline_version} -g tools --quiet  --repo-branch=stable-conti --repo-url=buic-scm:IIC_SW_Tools/git-repo --no-repo-verify
repo sync
[[ $? -ne 0 ]] && { echo "Unable to repo init"; exit 1; }

# Use existing tools to calculate CAS_TARGET_HW and RELEASE_REMOTE
source ${bld_top_dir}/tools/build/scripts/misc/bootstrap
CAS_TARGET_HW=$(get_token "CAS_TARGET_HW" "${layer_dir}/layer.conf" "config")
echo "CAS_TARGET_HW=${CAS_TARGET_HW}"

MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)
RELEASE_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url | sed 's/manifest/release/')
RELEASE_REMOTE="${RELEASE_REMOTE}-${CAS_TARGET_HW}"
case "${CAS_TARGET_HW}" in
    "sa415m"|"sa515m"|"imx8-xl-gm"|"imx8")    RELEASE_REMOTE="${RELEASE_REMOTE}${use_lfs}"    ;;
esac
echo "RELEASE_REMOTE=${RELEASE_REMOTE}"

rm -rf release
pull_release_area ${bld_top_dir} ${RELEASE_REMOTE} ${baseline_version}
[[ $? -ne 0 ]] && { echo "Unable to pull release area"; exit 1; }

echo "tar --exclude='release/.git' -zcvf ${baseline_version}_release.tar.gz release"
tar --exclude='release/.git' -zcvf "${baseline_version}_release.tar.gz" release
[[ $? -ne 0 ]] && { echo "Unable create .tar.gz compressed file"; exit 1; }

exit 0
