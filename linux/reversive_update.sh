#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: reversive_update.sh
# *
# *  Description: This script will manages the update of stable manifest and
# *  versions to be used in for the new branches.
# *
# *     TP-#         Author           Date          Description of Change(s)
# *  ---------    -------------    ----------    ------------------------------------
# *  TP-18340     Julian Garcia    12/05/2017    Fixes due new scope
# *  TP-18340     Julian Garcia    12/13/2017    New function update revisions
# *  TP-18340     Julian Garcia    12/18/2017    MAIN & STABLE_BRANCH variables
# *****************************************************************************

# Jenkins Parameters
PROJECT=${PROJECT}                            # otp
BASE_VERSION=${BASE_VERSION}                  # 2.y
RELEASE_ID=${RELEASE_ID}                      # otp-mdm9x28-2.y
CAS_TARGET_HW=${CAS_TARGET_HW}                # mdm9x28
PROMOTED_VERSION=${PROMOTED_VERSION}          # otp-mdm9x28-2.x.y.z to be stable
WORKSPACE=${WORKSPACE}
MANIFEST_DIR="${WORKSPACE}/.repo/manifests"
PREVIOUS_BASELINE=${PREVIOUS_BASELINE}        # previous otp-mdm9x28-2.x.y.z
MAIN=${MAIN}                                  # to know if there were updates in main
STABLE_BRANCH=${STABLE_BRANCH}

# Local Variables
FRAMEWORK_DIR="${WORKSPACE}/platform-framework/manifest"
HAL_DIR="${WORKSPACE}/platform-hal/manifest"

# Export libraries
echo "Import external libraries"
source ${WORKSPACE}/.launchers/linux/base.lib
source ${WORKSPACE}/.launchers/linux/common.lib

cd ${WORKSPACE}

header1 "REVERSIVE UPDATE"

# Getting manifests to be "promoted".
echo "repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PROMOTED_VERSION} -g all"
repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PROMOTED_VERSION} -g all
echo "repo sync -c -j4 --force-sync"
repo sync -c -j4 --force-sync

# Manifests from promoted #
echo cp ${FRAMEWORK_DIR}/default-framework.xml ${WORKSPACE}/
echo cp ${HAL_DIR}/default-hal.xml ${WORKSPACE}/
echo cp ${MANIFEST_DIR}/default.xml ${WORKSPACE}/
cp ${FRAMEWORK_DIR}/default-framework.xml ${WORKSPACE}/
cp ${HAL_DIR}/default-hal.xml ${WORKSPACE}/
cp ${MANIFEST_DIR}/default.xml ${WORKSPACE}/

# Mapping Packages & Revisions
mapfile -t CONTI_PACKAGE < CONTI_PACKAGE
mapfile -t BRANCH < BRANCH

header2 "Updating revisions for conti packages"
# Updating revisions for conti packages & main.
# framework & hal manifests
DEFAULT_FILE=('default-framework.xml' 'default-hal.xml')
FCOUNT=${#DEFAULT_FILE[@]}
COUNT=${#CONTI_PACKAGE[@]}
for (( i=0;i<$COUNT;i++ )); do
 if [ -d package/conti/${CONTI_PACKAGE[${i}]} ]; then
    for (( j=0;j<$FCOUNT;j++ )); do
       #echo ''sed -i '/'${CONTI_PACKAGE[${i}]}'/s/revision=.*"//g' ${DEFAULT_FILE[${j}]}''
       sed -i '/'${CONTI_PACKAGE[${i}]}'/s/revision=.*"//g' ${DEFAULT_FILE[${j}]}
       #echo ''sed -i '/'${CONTI_PACKAGE[${i}]}'/s/\/>/revision="stable"\/>/g' "${DEFAULT_FILE[${j}]}"
       sed -i '/'${CONTI_PACKAGE[${i}]}'/s/\/>/revision="stable"\/>/g' ${DEFAULT_FILE[${j}]}
       echo " revision for ${CONTI_PACKAGE[${i}]} is now pointing to the "${STABLE_BRANCH}" branch"
    done
 else
 echo "NOTE: ${CONTI_PACKAGE[${i}]} is not part of this release line"
 fi
done

if [ -n "${MAIN}" ]; then
   header2 "Updating revision for main repository"
   sed -i '/project\/otp\/main/s/revision=.*"//g' default.xml
   echo "sed -i /project\/otp\/main/s/revision=.*\"//g default.xml"
   sed -i '/project\/otp\/main/s/\/>/revision="stable"\/>/g' default.xml
   echo "sed -i /project\/otp\/main/s/\/>/revision="stable"\/>/g default.xml"
fi


header2 "Updating Framework & Hal versions"
# Updating Framework & Hal Versions
# Adding "stable"
PLATFORM=( 'otp-framework' 'otp-hal-mdm9x28' )
FRAHAL=( 'framework' 'hal' )
COUNT=${#PLATFORM[@]}
sed -i '/project\/otp-/s/revision=.*"//g' default.xml
for (( j=0;j<$COUNT;j++ )); do
    NEW_VERSION=`grep -o ${PLATFORM[${j}]}-.*[0-9] ${MANIFEST_DIR}/default.xml | sed 's/'${PLATFORM[${j}]}'-/'${PLATFORM[${j}]}'-stable-/g'`
    echo ''sed -i '/.*-'${FRAHAL[${j}]}'\/manifest/s/>/revision="'${NEW_VERSION}'\">/g' default.xml''
    sed -i '/.*-'${FRAHAL[${j}]}'\/manifest/s/>/revision="'${NEW_VERSION}'\">/g' default.xml
done

header2 "Getting previous 'stable' manifests for apply updates."
# Getting "stable" manifests for updates.
PREVIOUS_BASELINE=${PREVIOUS_BASELINE}
echo "PREVIOUS_BASELINE=${PREVIOUS_BASELINE}"
echo "repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PREVIOUS_BASELINE} -g all"
repo init -u buic-scm:p1/project/${PROJECT}/manifest -b ${PREVIOUS_BASELINE} -g all
echo "repo sync -c -j4 --force-sync"
repo sync -c -j4 --force-sync

# Adding new manifests
cp ${WORKSPACE}/default-framework.xml ${FRAMEWORK_DIR}/
cp ${WORKSPACE}/default-hal.xml ${HAL_DIR}/
cp ${WORKSPACE}/default.xml  ${MANIFEST_DIR}/


header2 "Commits for hal & framework manifests"
# Commits for hal & framework manifests
OTP_STABLE=( 'otp-framework' 'otp-hal-mdm9x28' )
REPOS=( ${FRAMEWORK_DIR} ${HAL_DIR} )
COUNT=${#OTP_STABLE[@]}
for (( k=0;k<$COUNT;k++ )); do
    pushd ${REPOS[${k}]}
    git add -A
    baseline_name=`grep -o ${OTP_STABLE[${k}]}-stable-.*[0-9] ${MANIFEST_DIR}/default.xml`
    git commit -m "${baseline_name} baseline" --no-verify
    RET_CODE=$?
    if [ ${RET_CODE} -eq 0 ]; then
       echo "PUSHING NEW ${baseline_name} BASELINE"
       echo "git push origin HEAD:refs/heads/${baseline_name}"
       git push origin HEAD:refs/heads/${baseline_name}
       RET_CODE=$?
       if [ ${RET_CODE} -ne 0 ]; then
          echo "ERROR: unable to push new ${baseline_name} baseline"
          exit ${RET_CODE}
       fi
    else
       echo "ERROR: unable to commit new baseline"
       exit ${RET_CODE}
    fi
    popd
done

header2 "Commit for main manifest"
# Commit for main manifest
pushd ${MANIFEST_DIR}
git add -A
baseline_name=`echo $PROMOTED_VERSION | sed 's/otp-mdm9x28/otp-mdm9x28-stable/g'`
git commit -m "${baseline_name} baseline" --no-verify
RET_CODE=$?
if [ ${RET_CODE} -eq 0 ]; then
    echo "PUSHING NEW ${baseline_name} BASELINE"
    echo "git push origin HEAD:refs/heads/${baseline_name}"
    git push origin HEAD:refs/heads/${baseline_name}
    RET_CODE=$?
    if [ ${RET_CODE} -ne 0 ]; then
       echo "ERROR: unable to push new ${baseline_name} baseline"
       exit ${RET_CODE}
    fi
else
    echo  "ERROR: unable to commit new baseline"
    exit ${RET_CODE}
fi
popd

header2 "Updating .y stable line"
# Updating .y stable line
REPOS=( ${FRAMEWORK_DIR} ${HAL_DIR} ${MANIFEST_DIR} )
BRANCHES=( 'otp-framework-stable-1.y' 'otp-hal-mdm9x28-stable-1.y' 'otp-mdm9x28-stable-2.y' )
COUNT=${#REPOS[@]}
for (( l=0;l<$COUNT;l++ )); do
    pushd ${REPOS[${l}]}
    echo "git push origin HEAD:refs/heads/${BRANCHES[${l}]}"
    git push origin HEAD:refs/heads/${BRANCHES[${l}]}
    RET_CODE=$?
    if [ ${RET_CODE} -ne 0 ]; then
       echo "ERROR: unable to push new baseline into ${BRANCHES[${l}]} branch"
       exit ${RET_CODE}
    fi
    popd
done

# Cleaning workspace
header2 " CLEANING WORKSPACE"
FILES=(default-framework.xml default-hal.xml default.xml)
for FILE in "${FILES[@]}"; do
       echo "rm -rf ${WORKSPACE}/${FILE}"
       rm -rf ${WORKSPACE}/${FILE}
done

