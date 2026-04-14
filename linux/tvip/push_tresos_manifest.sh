# *****************************************************************************
# *
# *  (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: push_tresos_manifest.sh
# *
# *  Description: Push conti-tvip-tresos manifest to git
# *
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
LOGFILE=$(dirname $0)/"${SCRIPT_NAME%.*}.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

# ----------------------------------------------------------- #
# All output from commands in this block sent to file $LOGFILE.
echo "START: ${SCRIPT_NAME} $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1} #Ex: /u01/app/jenkins/workspace/Telematics/TVIP/TVIP_VUC_RELEASE
export BASELINE_NAME=${2}  #Ex: TVIP_IMXEB_XL_V03.0.0.1
export PREVIOUS_BASELINE=${3} #Ex: TVIP_IMXEB_XL_V03.0.0.0
export MANIFEST_BRANCH=${4} #Ex: master
export SCOPE=${5} #Ex: Public

echo "Import external libraries"
source "${WORKSPACE}/telematics-cm/linux/base.lib"
source "${WORKSPACE}/telematics-cm/linux/tvip/base.lib"
source "${WORKSPACE}/telematics-cm/linux/common.lib" 

if [ "$#" -lt 4 ] || [ "$#" -gt 5 ]; then
    bail "Illegal number of parameters: $#"
fi

MANIFESTS_DIR=${WORKSPACE}/.repo/manifests
RELEASE_DIR=${WORKSPACE}
MANIFEST_REMOTE=$(git --git-dir="${MANIFESTS_DIR}/.git" config --get remote.origin.url)

mkdir "${WORKSPACE}/.build"
cp "${WORKSPACE}/build_manifest.xml" "${WORKSPACE}/.build/manifest-main.xml"

if [[ "${SCOPE}" == "public" ]]; then
   PUSH_RESULTS="true"
else
   PUSH_RESULTS="false"
fi

header2 "Committing manifest"
echo "> commit_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${RELEASE_DIR} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
commit_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${RELEASE_DIR}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
RET_CODE=$?

header2 "Verifying manifest"
echo "> verify_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${PREVIOUS_BASELINE} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
verify_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
RET_CODE=$((RET_CODE + $?))

header2 "PUSHING MANIFEST"
echo "> push_manifest ${WORKSPACE} ${MANIFESTS_DIR} ${MANIFEST_REMOTE} ${BASELINE_NAME} ${PREVIOUS_BASELINE} ${MANIFEST_BRANCH} ${PUSH_RESULTS}"
push_manifest "${WORKSPACE}" "${MANIFESTS_DIR}" "${MANIFEST_REMOTE}" "${BASELINE_NAME}" "${PREVIOUS_BASELINE}" "${MANIFEST_BRANCH}" "${PUSH_RESULTS}"
RET_CODE=$((RET_CODE+$?))

if [[ "${PUSH_RESULTS}" == "true" ]]; then
	regexes=(
		"^p1/package/conti"
	)
	header2 "TAG BASELINE"
	for regex in "${regexes[@]}"; do
		echo "tag_tresos_baseline ${WORKSPACE} ${BASELINE_NAME} ${regex}"
		tag_tresos_baseline "${WORKSPACE}" "${BASELINE_NAME}" "${regex}"
		RET_CODE=$((RET_CODE + $?))
	done

    if [ ${RET_CODE} -ne 0 ]; then
        echo "Skipping tagging telematics-cm as RET_CODE is ${RET_CODE}"
    else
	    # Finally tag telematics-cm
	    tag_telematics_cm "${WORKSPACE}/telematics-cm" "${BASELINE_NAME}"
    fi

fi

echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #