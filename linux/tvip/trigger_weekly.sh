#!/bin/bash
#*****************************************************************************
#*
#*  (c) 2018-2019 Continental Automotive Systems, Inc., all rights reserved
#*
#*  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
#*  Any reproduction of this material without written consent from
#*  Continental Automotive Systems, Inc. is strictly forbidden.
#*
#*  Filename: trigger_weekly.sh
#*
#*  Description: Create and publish a TVIP baseline along with this artifacts.
#*  Features: 1) Check for changes in submodules: Autogen, Vehicle_Tols,
#*               and conti-tvip-vuc or in conti-tvip-microsar
#*            2) Update revision control banners/versions and perform commits for
#*               conti-tvip-vuc, conti-tvip-microsar and
#*               conti-tvip-eb (conti-tvip-tresos).
#*            3) Push incremental TAGs if changes present on specified branch.
#*            4) Support to reuse workarea.
#*            5) Calculate Vehicle_Tools tag based on VUC_TAG (if applicable).
#*            6) Generate commit in Vehicle_tols only when Autogen changes
#*               (if applicable).
#*
#*****************************************************************************

LOGFILE="$(dirname $0)/$(basename $0 | cut -d. -f1).log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee "${LOGFILE}");

#----------------------------------------------------------- #
#All output from commands in this block sent to file $LOGFILE.
echo "START: $(basename $0) $(date)"

#COMMAND LINE PARAMETERS
export WORKSPACE=${1} #Ex: /u01/app/jenkins/workspace/Telematics/TVIP/TVIP_VUC_RELEASE
export PROJECT=${2} #Ex: p1/package/conti/conti-tvip-vuc
export BRANCH=${3} #Ex: master
export COMMITER=${4} #Ex: A.Garcia
export VUC_TAG=${5} #Ex: TVIP_VUC_V01.32.02 (Optional. Incremental TAGs generated if this missing)

project_name=$(basename ${PROJECT})

#Script variables

# Libs should be imported from another directory only in case of conti-tvip-eb (EB job: TVIP_IMXEB_XL_BUILD).
# Otherwise default directory could be used (VECTOR job: TVIP_VUC_BUILD_weekly).
if [ "$project_name" == "conti-tvip-eb" ]; then
    TVIP_DIR="${WORKSPACE}/${PROJECT}"
else
    TVIP_DIR="${WORKSPACE}/${project_name}"
fi

echo "Import external libraries"
if [ "$project_name" == "conti-tvip-eb" ]; then
    source "${WORKSPACE}/telematics-cm/linux/base.lib"
    source "${WORKSPACE}/telematics-cm/linux/common.lib"
    source "${WORKSPACE}/telematics-cm/linux/tvip/base.lib"
else
    source "${WORKSPACE}/.launchers/linux/base.lib"
    source "${WORKSPACE}/.launchers/linux/common.lib"
    source "${WORKSPACE}/.launchers/linux/tvip/base.lib"
fi

if [ "$#" -lt 4 ] || [ "$#" -gt 5 ]; then
    bail "Illegal number of parameters: $#"
fi

if [ "$project_name" == "conti-tvip-vuc" ]; then
    VEHICLETOOLS_DIR="${TVIP_DIR}/Vehicle_Tools"
    AUTOGEN_DIR="${VEHICLETOOLS_DIR}/Autogen"
    CONFIG_FILE_AUTOGEN="${AUTOGEN_DIR}/Configuration/legal.json"
    CONFIG_FILE_TVIP="${TVIP_DIR}/Vehicle_Micro/Middleware/Exec/src/version.h"
    fetch_submodules=true
elif [ "$project_name" == "conti-tvip-eb" ]; then
    VEHICLETOOLS_DIR=""
    AUTOGEN_DIR=""
    CONFIG_FILE_AUTOGEN=""
    CONFIG_FILE_TVIP="${TVIP_DIR}/tvip_eb/source/stubs/version.h"
    fetch_submodules=false
else
    VEHICLETOOLS_DIR=""
    AUTOGEN_DIR=""
    CONFIG_FILE_AUTOGEN=""
    CONFIG_FILE_TVIP="${TVIP_DIR}/TVIP/tvip_microsar/StartApplication/Appl/Source/CDD/version.h"
    fetch_submodules=false
fi

#Default values
HOOKS_PORT="29418"
REMOTE_BRANCH="origin/${BRANCH}"
new_vuc_tag="${VUC_TAG}"
autogen_changes="false"
read -r -d '' DATE_TEMPLATE << _EOM
#define SOFTWARE_REV_MONTH           0x_MONTH_ /* Hex representation for _MONTH_STR_      */
#define SOFTWARE_REV_DAY             0x_DAY_ /* Hex representation for _DAY_STR_      */
#define SOFTWARE_REV_YEAR            0x_YEAR_ /* Hex representation for _YEAR_STR_ (2000 = 0) */
#define SOFTWARE_REV_WEEK            0x_WEEK_ /* _WEEK_STR_th week of calendar */
_EOM

#Handle exit codes to always promote variables
function on_exit {
    echo "Trapping on exit code: $?"
}
trap on_exit EXIT

get_date_banner()
{
    month=$(printf "%02x" $(date +%m | sed -e 's/^0*//g') | tr '[:lower:]' '[:upper:]')
    month_str=$(date +%b)
    day_str=$(date +%d)
    day=$(printf "%02x" $(echo "${day_str}" | sed -e 's/^0*//g') | tr '[:lower:]' '[:upper:]')
    year=$(printf "%02x" $(date +%y) | tr '[:lower:]' '[:upper:]')
    year_str=$(date +%Y)
    week_str=$(date +%V )
    week=$(printf "%02x" $(echo "${week_str}" | sed -e 's/^0*//g') | tr '[:lower:]' '[:upper:]')
    banner=$(echo "${DATE_TEMPLATE}" | sed 's@_MONTH_@'$month'@')
    banner=$(echo "${banner}" | sed 's@_MONTH_STR_@'$month_str'@')
    banner=$(echo "${banner}" | sed 's@_DAY_@'$day'@')
    banner=$(echo "${banner}" | sed 's@_DAY_STR_@'$day_str'@')
    banner=$(echo "${banner}" | sed 's@_YEAR_@'$year'@')
    banner=$(echo "${banner}" | sed 's@_YEAR_STR_@'$year_str'@')
    banner=$(echo "${banner}" | sed 's@_WEEK_@'$week'@')
    banner=$(echo "${banner}" | sed 's@_WEEK_STR_@'$week_str'@')
    echo "${banner}"
}

generate_revision_crl()
{
    commiter=${1?commiter param is required}
    version=${2?version param is required}

    date=$(date +%d-%b-%y)
    commiter=$(echo $commiter | cut -c 1-16)
    s1=$(printf ' %.s' $(eval "echo {1..$((6))}");)
    s2=$(printf ' %.s' $(eval "echo {1..$((16))}");)
    s3=$(printf ' %.s' $(eval "echo {1..$((16-${#commiter}))}");)
    echo "*   ${date}${s1}-${s2}${commiter}${s3}Update for ${version}"
}

header1 "Pushing new TVIP release"
echo "WORKSPACE:     ${WORKSPACE}"
echo "PROJECT:       ${PROJECT}"
echo "BRANCH:        ${BRANCH}"
echo "COMMITER:      ${COMMITER}"
echo "VUC_TAG:       ${VUC_TAG}"

header2 "BUILD AREA"
echo "Moving to: ${WORKSPACE}"
cd ${WORKSPACE}

# No need to fetch git repo for conti-tvip-eb. It is fetched before in HTP-TVIP-BUILD-AUTOSAR.groovy.
# Otherwise it should be fetched for conti-tvip-vuc and conti-tvip-microsar
if [ "$project_name" != "conti-tvip-eb" ]; then
    header2 "Fetching main repo"
    git_clone_project $WORKSPACE $PROJECT $BRANCH $fetch_submodules
    RET_CODE=$((${RET_CODE} + $?))
    [ ${RET_CODE} -ne 0 ] && bail "Unable to clone project ${PROJECT}"
fi

header3 "Calculate TAG for ${PROJECT}"
pushd "${TVIP_DIR}"
vuc_tag="$(git describe --abbrev=0 --tags)"
echo "vuc_tag=${vuc_tag}"

# Generate a new tag if VUC_TAG missing or trying to push an existent TAG
[ -z "${VUC_TAG}" ] || [ "${VUC_TAG}" == "${vuc_tag}" ] && new_vuc_tag=$(calculate_new_tag $vuc_tag)
echo "new_vuc_tag=${new_vuc_tag}"
popd

if [[ ! -z "${AUTOGEN_DIR}" ]]; then
    header3 "Handling changes in Autogen"
    [ ! -d "${AUTOGEN_DIR}" ] && bail "Unable to find ${AUTOGEN_DIR}"
    pushd $AUTOGEN_DIR
    autogen_tag="$(git describe --abbrev=0 --tags)"
    echo "autogen_tag=${autogen_tag}"

    echo "Comparing current tag location against branch"
    commit_candidate=$(get_commit_to_push_tag $REMOTE_BRANCH $autogen_tag)
    echo "commit candidate=${commit_candidate}"

    if [ -n "${commit_candidate}" ]; then
        autogen_changes="true"
        new_autogen_tag=$(calculate_new_tag $autogen_tag)
        echo "new_autogen_tag=${new_autogen_tag}"

        echo -e "\nUpdating config file..."
        [ ! -f "${CONFIG_FILE_AUTOGEN}" ] && bail "Unable to find ${CONFIG_FILE_AUTOGEN}"
        autogen_version=$(grep 'VERSION' "${CONFIG_FILE_AUTOGEN}" | cut -d':' -f2 | sed -E 's@("|[[:space:]])@@g')
        echo "autogen_version=${autogen_version}"
        sed -i 's@'$autogen_version'@'$new_autogen_tag'@' $CONFIG_FILE_AUTOGEN
        git diff

        echo "Commiting changes..."
        # Due to developers sometimes forgot to update the $CONFIG_FILE_AUTOGEN
        if [ ! "${new_autogen_tag}" == "${autogen_version}" ]; then
            echo "Generating commit message due to mismatch version with ${CONFIG_FILE_AUTOGEN}"
            commit_and_push_withtag $new_autogen_tag $BRANCH $CONFIG_FILE_AUTOGEN
        else
            echo "Pushing TAG"
            push_with_tag $new_autogen_tag $BRANCH
        fi
    else
        echo "Nothing to do, no changes present on top of TAG:${autogen_tag}"
    fi
    popd
else
    echo "No autogen to be build for ${project_name}"
fi #AUTOGEN_DIR

if [[ ! -z "${VEHICLETOOLS_DIR}" ]]; then
    header3 "Handling changes in Vehicle_Tools"
    [ ! -d "${VEHICLETOOLS_DIR}" ] && bail "Unable to find ${VEHICLETOOLS_DIR}"
    pushd $VEHICLETOOLS_DIR

    vehicletools_tag="$(git describe --abbrev=0 --tags)"
    echo "vehicletools_tag=${vehicletools_tag}"

    echo "Comparing current tag location against branch"
    commit_candidate=$(get_commit_to_push_tag $REMOTE_BRANCH $vehicletools_tag)
    echo "commit candidate=${commit_candidate}"

    if [ -n "${commit_candidate}" ] || [ "${autogen_changes}" == true ]; then
        new_vehicletools_tag=$(echo $new_vuc_tag | sed 's@VUC_@TOOLS_@')
        echo "new_vehicletools_tag=${new_vehicletools_tag}"

        echo "Commiting changes..."
        if [ "${autogen_changes}" == true ]; then
            echo "Generating commit message due to changes in Autogen..."
            commit_and_push_withtag $new_vehicletools_tag $BRANCH
        else
            echo "Pushing TAG"
            push_with_tag $new_vehicletools_tag $BRANCH
        fi
    else
        echo "Nothing to do, no changes present on top of TAG:${vehicletools_tag}, neither Autogen"
    fi
    popd
else
    echo "No Vehicle_tools to be build for ${project_name}"
fi #VEHICLETOOLS_dir

header3 "Handling changes in ${project_name}"
[ ! -d "${TVIP_DIR}" ] && bail "Unable to find ${TVIP_DIR}"
pushd $TVIP_DIR

new_vuc_tag_trimmed=$(echo $new_vuc_tag | sed 's@VUC_@@')
echo "new_vuc_tag_trimmed=${new_vuc_tag_trimmed}"

echo -e "\nUpdating config file..."
[ ! -f "${CONFIG_FILE_TVIP}" ] && bail "Unable to find ${CONFIG_FILE_TVIP}"
vuc_version=$(grep '#define[[:space:]]*_PLTF_VERSION_ID_' ${CONFIG_FILE_TVIP} | uniq | cut -d'"' -f2 | sed -E 's@[[:space:]]@@g')
echo "vuc_version=${vuc_version}"

# Insert revision control line
revision_crl=$(generate_revision_crl "$COMMITER" $new_vuc_tag_trimmed)

sed -i -e "/Update for $vuc_version/a"$'\\\n'"$revision_crl"$'\n' "$CONFIG_FILE_TVIP"
sed -i 's@_PLTF_VERSION_ID_     \"'$vuc_version'\"@_PLTF_VERSION_ID_     \"'$new_vuc_tag_trimmed'\"@' $CONFIG_FILE_TVIP

if [ "$project_name" == "conti-tvip-vuc" ]; then
    # Delete old date banner
    line_num=$(grep -n SOFTWARE_REV_MONTH $CONFIG_FILE_TVIP | head -1 | cut -d':' -f1)
    sed -i "$line_num,$((10#$line_num + 3))d" $CONFIG_FILE_TVIP
    # Insert new date banner
    banner=$(get_date_banner)
    gawk -i inplace -v "n=${line_num}" -v "s=$banner" '(NR==n) { print s } 1' $CONFIG_FILE_TVIP
else
    echo "No banner to update for $project_name"
fi
git diff

echo "Committing changes..."
if [ "$project_name" = "conti-tvip-eb" ]; then
    echo "commit_and_push_without_tag $new_vuc_tag $BRANCH $CONFIG_FILE_TVIP"
    commit_and_push_without_tag "$new_vuc_tag" "$BRANCH" "$CONFIG_FILE_TVIP"
else
    echo "commit_and_push_withtag $new_vuc_tag $BRANCH $CONFIG_FILE_TVIP"
    commit_and_push_withtag "$new_vuc_tag" "$BRANCH" "$CONFIG_FILE_TVIP"
fi
popd
