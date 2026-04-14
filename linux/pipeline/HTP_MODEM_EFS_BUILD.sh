#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: HTP_MODEM_EFS_BUILD.sh
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

echo "Import library .launchers/linux/common.lib"
source .launchers/linux/common.lib

# Jenkins environment
RELEASE_ID=${RELEASE_ID}
BASELINE_NAME=${BASELINE_NAME}
BUILD_FILES_URL=${BUILD_FILES_URL}
GERRIT_REFSPEC=${GERRIT_REFSPEC}
GERRIT_BRANCH=${GERRIT_BRANCH}
GERRIT_CHANGE_NUMBER=${GERRIT_CHANGE_NUMBER}
GERRIT_PATCHSET_NUMBER=${GERRIT_PATCHSET_NUMBER}
GERRIT_CHANGE_COMMIT_MESSAGE=${GERRIT_CHANGE_COMMIT_MESSAGE}
JOB_BASE_NAME=${JOB_BASE_NAME:-${JOB_NAME}}

header1 "JENKINS ENVIRONMENT"
echo "RELEASE_ID        =   ${RELEASE_ID}"
echo "WORKSPACE         =   ${WORKSPACE}"
echo "GERRIT_REFSPEC    =   ${GERRIT_REFSPEC}"

if [ "${RELEASE_ID}" == "otp-1.y" ]; then
    GERRIT_PROJECT="/p1/package/qualcomm/qcom-mdm9x15-modem-efs"
    MCFG_CONF=("mcfg_sw")
elif [ "${RELEASE_ID}" == "otp-mdm9x28-2.y" ]; then
    GERRIT_PROJECT="/p1/package/qualcomm/qcom-mdm9x28-modem-efs"
    MCFG_CONF=("mcfg_sw" "mcfg_hw")
else
    echo "RELEASE_ID not valid"
    exit 1
fi

STAGE_BLD_DIR="/u01/app/jenkins/builds/DSU/${JOB_BASE_NAME}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}"
EFS_REPO_DIR="${WORKSPACE}/efs"
MCFG_CFG_DIR="${EFS_REPO_DIR}/modem_proc/mcfg/configs"
MCFG_GEN_DIR="${EFS_REPO_DIR}/modem_proc/mcfg/mcfg_gen"

header1 "Details"
echo "RELEASE_ID             =  ${RELEASE_ID}"
echo "STAGING_DIR            =  ${STAGING_DIR}"
echo "STAGE_BLD_DIR          =  ${STAGE_BLD_DIR}"
echo "BUILD_FILES_URL        =  ${BUILD_FILES_URL}"
echo "MODEM_PROC_DIR         =  ${MODEM_PROC_DIR}"
echo "MCFG_GEN_DIR           =  ${MCFG_GEN_DIR}"
echo "MCFG_CFG_DIR           =  ${MCFG_CFG_DIR}"
echo ""

# Verifying Tag Length
header2 "Tag's Length Verification"
COMMIT_MESSAGE=$(echo "${GERRIT_CHANGE_COMMIT_MESSAGE}" | base64 --decode)
tag_suffix=$(echo "${GERRIT_BRANCH}" | cut -d'_' -f2-)
tag_name="$(echo  "${COMMIT_MESSAGE}" | head -n1 | cut -d ":" -f2 )"
tag_name="${tag_name//[[:blank:]]/}"
if [[ "${tag_suffix}" != "${GERRIT_BRANCH}" ]]; then
    #suffix needed
    tag_name="${tag_name}_${tag_suffix}"
fi
tag_length=$(echo "${tag_name}" | wc -c)

# Maximum length allowed is 35 characters.
if [ "${tag_length}" -gt 35 ]; then
    bail "The length of the tag ${tag_name} is ${tag_length} characters, allowed length is 35 characters"
fi


if [ ! -d "${EFS_REPO_DIR}" ]; then
    git clone buic-scm:${GERRIT_PROJECT} efs
fi

cd "${EFS_REPO_DIR}"
git clean -Xfd
git reset --hard

git config remote.origin.url buic-scm:${GERRIT_PROJECT}
git fetch origin "${GERRIT_REFSPEC}" && git checkout FETCH_HEAD

cd "${MCFG_GEN_DIR}"

commit_xml_files=`git diff HEAD^ HEAD --name-only | grep "mcfg_gen/generic/.*\.xml"`
if [ -z "${commit_xml_files}" ]; then
    echo "ERROR: Not a xml change"
    exit 1
fi

#Get all directories with xml file modifications and delete the unchanged xml
xml_dirs=''
source_dirs=`git diff HEAD^ HEAD --name-only | grep "mcfg_gen/generic/.*\.xml" | xargs -n1 dirname | uniq`
source_dirs=`echo ${source_dirs} | sed "s;modem_proc/mcfg/mcfg_gen/;;g"`
for directory in "${source_dirs}"; do
    for xml_file in $(find ${directory} -type f -iname "*.xml"); do
        if ! [[ "${commit_xml_files}" =~ "${xml_file}" ]]; then
            rm "${xml_file}"
        fi
    done
done

for source in ${source_dirs}; do
    for mcfg_conf in "${MCFG_CONF[@]}"; do
        echo "perl ../build/build_mcfgs.pl --configs=${mcfg_conf}:all --force-rebuild -xml --source-dir=${source}"
        perl ../build/build_mcfgs.pl --configs=${mcfg_conf}:all --force-rebuild -xml --source-dir=${source}
    done
done

mkdir -vp "${STAGE_BLD_DIR}"
if [ -d "${MCFG_CFG_DIR}" ]; then
    cp -r ${MCFG_CFG_DIR}/* "${STAGE_BLD_DIR}"
else
    echo "ERROR: Any image was generated"
fi
echo "END: $(basename $0) [${RET_CODE}]: $(date)"
