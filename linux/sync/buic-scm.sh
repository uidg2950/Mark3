#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *
# *
# *  Description:
# *
# *****************************************************************************
source .launchers/linux/common.lib
source .launchers/linux/sync/sync.lib

export http_proxy=http://con-dpk-asg-01.conti.de:8080
export https_proxy=http://con-dpk-asg-01.conti.de:8080

echo "START: $(basename $0) $(date)"
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo "Illegal number of parameters: $#"
    exit 1
fi
REPOSITORY=$1
CREDENTIALS=$2


# Convert to lowercase
BUIC_HOST="buic-scm"
CODEX="https://codex.qti.qualcomm.com/cas"
CHIPCODE="https://chipcode.qti.qualcomm.com/continental-automotive-guadalajara-mexico-s-a-de-c-v"
REPOSITORY=$(echo "${REPOSITORY}" | tr '[:upper:]' '[:lower:]')
BUIC_QCOM_BASE="p1/package/qualcomm"
BUIC_QCOM_REPO="${BUIC_QCOM_BASE}/${REPOSITORY}.git"
CODEX_REPO=$(echo p1/package/qualcomm/${REPOSITORY}.git | tr '/' '-')

echo "#########################################"
echo "                DETAILS"
echo ""
echo "REPOSITORY=${REPOSITORY}"
echo ""


#################################### CODEX #################################
header1 "FETCH BUIC-SCM"
if [ ! -e HEAD ]; then
    git init --bare
    git config remote.origin.url "${CODEX}/${CODEX_REPO}"
fi

# Set credentials file
#set_store ${CREDENTIALS}

echo "git -c core.askpass=false fetch --tags origin refs/heads/*:refs/heads/*"
git -c core.askpass=false fetch --tags origin refs/heads/*:refs/heads/* > ${REPOSITORY}.update  2>&1
cat ${REPOSITORY}.update

# Promote changes
echo "Promote changes"
cp -v ${REPOSITORY}.update /u01/app/jenkins/documents/mdm_sync

#################################### BUIC-SCM #################################
header1 "Push to ${BUIC_HOST}"
if git remote | grep ${BUIC_HOST} > /dev/null; then
    echo "${BUIC_HOST} remote already present"
else
    git remote add ${BUIC_HOST} ${BUIC_HOST}:${BUIC_QCOM_REPO}
fi
git remote -v

header2 "PUSH HEADS"
git push --all ${BUIC_HOST} -v

header2 "PUSH TAGS"
git push --tags ${BUIC_HOST} -v


#################################### BUIC-SCM #################################
header1 "PUSH BACK TO CODEX"
echo "git -c core.askpass=false fetch --tags ${BUIC_HOST} refs/heads/*:refs/heads/*"
git -c core.askpass=false fetch --tags ${BUIC_HOST} refs/heads/*:refs/heads/*

header2 "PUSH HEADS"
git push --all origin -v

header2 "PUSH TAGS"
git push --tags origin -v

###############################################################################
echo "END: $(basename $0) [${RET_CODE}]: $(date)"
