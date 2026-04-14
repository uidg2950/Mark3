#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: stable_lines_update.sh
# *
# *  Description: This script will create concatenated manifest from
# *  promoted build and the previous promoted. Both will be compared
# *  and the ones with changes from package/conti will be updated.
# *
# *  The changes from the new release will be pushed into stable branches
# *  from each package. Those changes will be the new HEAD of stable branch
# *  ( in each package )
# *
# *     TP-#         Author           Date          Description of Change(s)
# *  ---------    -------------    ----------    ------------------------------------
# *  TP-18340     Julian Garcia    11/22/2017    Activation of Stable Releases
# *  TP-18340     Julian Garcia    12/05/2017    Fixes due new scope
# *  TP-18340     Julian Garcia    12/11/2017    Check if package exists
# *  TP-18340     Julian Garcia    12/05/2017    Adding remote update
# *  TP-18340     Julian Garcia    18/12/2017    Append for "properties" files
# *****************************************************************************
echo "START: $(basename $0) $(date)"

# Jenkins Parameters
PROJECT=${PROJECT}                             # otp
BASE_VERSION=${BASE_VERSION}                   # 2.y
RELEASE_ID=${RELEASE_ID}                       # otp-mdm9x28-2.y
CAS_TARGET_HW=${CAS_TARGET_HW}                 # mdm9x28
PROMOTED_VERSION=${PROMOTED_VERSION}           # otp-mdm9x28-2.x.y.z to be stable
WORKSPACE=${WORKSPACE}
MANIFEST_DIR="${WORKSPACE}/.repo/manifests"

# Local Variables
STABLE_BRANCH="stable"
LOCAL_PROMOTED="promoted"
REMOTE_STABLE_BRANCH="refs/heads/${STABLE_BRANCH}"
REMOTE_CONTI_PACKAGES="buic-scm:/p1/package/conti"

# Promote
echo "STABLE_BRANCH=${STABLE_BRANCH}"  >> ${WORKSPACE}/${JOB_NAME}.properties

# Import libraries
echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib

cd ${WORKSPACE}

header1 "UPDATING STABLE BRANCHES"

# Calculating previous otp baseline
header2 " PREVIOUS OTP PROMOTED "
export PREVIOUS_BASELINE=$(get_latest_remote_baseline ${CAS_TARGET_HW} ${PROJECT} ${STABLE_BRANCH}-${BASE_VERSION} buic-scm:p1/project/otp/release-${CAS_TARGET_HW}-${STABLE_BRANCH})

# PROMOTE ENV VARIABLES
# This value will be used by the reversive_update.sh script.
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"  >> ${WORKSPACE}/${JOB_NAME}.properties

PREVIOUS_BASELINE=`echo ${PREVIOUS_BASELINE} | sed '/stable-/s///g'`
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"

# Fetching PREVIOUS_BASELINE
echo "repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PREVIOUS_BASELINE} -g all"
repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PREVIOUS_BASELINE} -g all
repo sync -c -j4 --force-sync
repo sync -c -j4 --force-sync

# Old Manifest
header2 "GET CONCATENATED MANIFEST MANIFEST FROM ${PREVIOUS_BASELINE}"
echo "repo manifest -r  > ${WORKSPACE}/build_manifest_old.xml"
repo manifest -r  > ${WORKSPACE}/build_manifest_old.xml

header2 " CREATING CONCATENATED MANIFEST FROM ${PROMOTED_VERSION}"
# Set workarea to create the concatenated manifest from the previous baseline
echo "repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PROMOTED_VERSION} -g all"
repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PROMOTED_VERSION} -g all
repo sync -c -j4 --force-sync
repo sync -c -j4 --force-sync
# New concatenated Manifest
echo "repo manifest -r  > ${WORKSPACE}/build_manifest_new.xml"
repo manifest -r  > ${WORKSPACE}/build_manifest_new.xml

#For Git Merges
diff -U3 ${WORKSPACE}/build_manifest_old.xml ${WORKSPACE}/build_manifest_new.xml | grep '^\-.*<.*"package/conti' |  sed -e 's#.*package/conti/##' -e "s#\".*##" 2>/dev/null > CONTI_PACKAGE
diff -U3 ${WORKSPACE}/build_manifest_old.xml ${WORKSPACE}/build_manifest_new.xml | grep '^\-.*<.*"package/conti' |  sed -e 's#.*upstream="##' -e "s#\".*##" 2>/dev/null > BRANCH

# Mapping Packages & Revisions
mapfile -t CONTI_PACKAGE < CONTI_PACKAGE
mapfile -t BRANCH < BRANCH

#Branchs & Git Merge

header2 " MERGES FOR CONTI PACKAGES "
CPCOUNT=${#CONTI_PACKAGE[@]}
for (( c=0;c<$CPCOUNT;c++ )); do
  header2 "MERGING CHANGES FOR ${CONTI_PACKAGE[${c}]} PACKAGE..."
  if [ -d ${WORKSPACE}/package/conti/${CONTI_PACKAGE[${c}]} ]; then
    pushd ${WORKSPACE}/package/conti/${CONTI_PACKAGE[${c}]}
    # Stable Branch Exist?
    BRANCH_EXIST=`git ls-remote --heads ${REMOTE_CONTI_PACKAGES}/${CONTI_PACKAGE[${c}]} | grep ${REMOTE_STABLE_BRANCH} | wc -l`
    # Local branch based on the commit from the release
    echo "git checkout -b ${LOCAL_PROMOTED}"
    git checkout -b ${LOCAL_PROMOTED}
    # Merge Stable branch or Create it.
    if [ ${BRANCH_EXIST} -eq 1 ]; then
       echo "Stable Branch Exists for ${CONTI_PACKAGE[${c}]}"
       # Updating references
       git remote update --prune
       # Checkout Stable Branch
       echo "git checkout -b ${STABLE_BRANCH} origin/${STABLE_BRANCH}"
       git checkout -b ${STABLE_BRANCH} origin/${STABLE_BRANCH}
       echo "Merging Stable Branch..."
       # Merge changes to stable branch
       echo "git merge ${LOCAL_PROMOTED}"
       git merge ${LOCAL_PROMOTED}
       RET_CODE=$((${RET_CODE} + $?))
       if [ ${RET_CODE} -ne 0 ]; then
          echo "ERROR: unable to merge new changes into ${STABLE_BRANCH} branch from ${CONTI_PACKAGE[${c}]}"
          exit ${RET_CODE}
       fi
    fi
    RET_CODE=$((${RET_CODE} + $?))
    popd
  else
  echo "NOTE: ${CONTI_PACKAGE[${c}]} was removed from this release, please verify the changes made in the manifests "
  fi
done

if [ ${RET_CODE} -eq 0 ]; then
   for (( c=0;c<$CPCOUNT;c++ )); do
     if [ -d ${WORKSPACE}/package/conti/${CONTI_PACKAGE[${c}]} ]; then
       header2 "PUSHING CHANGES FOR ${CONTI_PACKAGE[${c}]} PACKAGE..."
       pushd ${WORKSPACE}/package/conti/${CONTI_PACKAGE[${c}]}
       # Push changes to stable branch for ${CONTI_PACKAGE[${c}]}
       echo "git push origin HEAD:${REMOTE_STABLE_BRANCH}"
       git push origin HEAD:${REMOTE_STABLE_BRANCH}
       RET_CODE=$((${RET_CODE} + $?))
       if [ ${RET_CODE} -ne 0 ]; then
          echo "ERROR: unable to push new changes to ${STABLE_BRANCH} branch for ${CONTI_PACKAGE[${c}]}"
          exit ${RET_CODE}
       fi
       echo "Stable Branch for ${CONTI_PACKAGE[${c}]} was created/updated"
       popd
    else
    echo "Nothing to do for ${CONTI_PACKAGE[${c}]}"
    fi 
  done
else
   echo "ERROR: unable to push new changes into stable branches due merge issues"
   exit ${RET_CODE}
fi

header2 " MAIN REPOSITORY "
MAIN=`diff -U3 ${WORKSPACE}/build_manifest_old.xml ${WORKSPACE}/build_manifest_new.xml | grep '^\-.*<.*"project' |  sed -e 's#.*project/otp/##' -e "s#\".*##"`
MAIN_BRANCH=`diff -U3 ${WORKSPACE}/build_manifest_old.xml ${WORKSPACE}/build_manifest_new.xml | grep '^\-.*<.*"project' |  sed -e 's#.*upstream="##' -e "s#\".*##"`

# This value will be used by the reversive_update.sh script.
echo "MAIN=${MAIN}"  >> ${WORKSPACE}/${JOB_NAME}.properties

if [ -n "${MAIN}" ]; then
   pushd ${WORKSPACE}/project/
   # Stable Branch Exist?
   BRANCH_EXIST=`git ls-remote --heads buic-scm:p1/project/otp/main | grep ${REMOTE_STABLE_BRANCH} | wc -l`
   # Local branch based on the commit from the release
   echo "git checkout -b ${LOCAL_PROMOTED}"
   git checkout -b ${LOCAL_PROMOTED}
   if [ ${BRANCH_EXIST} -eq 1 ]; then
      # Updating references
      git remote update --prune
      echo "git checkout -b ${STABLE_BRANCH} origin/${STABLE_BRANCH}"
      git checkout -b ${STABLE_BRANCH} origin/${STABLE_BRANCH}
      echo "Merging Stable Branch..."
      # Merge changes to stable branch
      echo "git merge ${LOCAL_PROMOTED}"
      git merge ${LOCAL_PROMOTED}
      RET_CODE=$?
      if [ ${RET_CODE} -ne 0 ]; then
         echo "ERROR: unable to merge new changes into ${STABLE_BRANCH} branch from main repository"
         exit ${RET_CODE}
      fi
   fi
   echo "git push origin HEADS:${REMOTE_STABLE_BRANCH}"
   git push origin HEAD:${REMOTE_STABLE_BRANCH}
   RET_CODE=$?
   if [ ${RET_CODE} -ne 0 ]; then
      echo "ERROR: unable to push new changes to ${STABLE_BRANCH} branch for main repository"
      exit ${RET_CODE}
   fi
   popd
else
   echo "NOTIFICATION: No new changes to be merged in main repository"
fi
