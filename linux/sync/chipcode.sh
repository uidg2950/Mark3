#!/usr/bin/env bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: chipcode.sh
# *
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo "Illegal number of parameters: $#"
    exit 1
fi

REPOSITORY=${1}
CREDENTIALS=${2}

WORKSPACE=${PWD}
source "${WORKSPACE}/.launchers/linux/common.lib"
source "${WORKSPACE}/.launchers/linux/sync/sync.lib"


# Convert to lowercase
BUIC_HOST="buic-scm"
CODEX="https://codex.qti.qualcomm.com/cas"
REPOSITORY=$(echo "${REPOSITORY}" | tr '[:upper:]' '[:lower:]')
case "${REPOSITORY}" in
    # Any other case should use SUFFIX="systems"
    *)
        SUFFIX="guadalajara-mexico-s-a-de-c-v"
        ;;
esac
ORGANIZATION="continental-automotive-${SUFFIX}"
CHIPCODE="https://qpm-git.qualcomm.com/home2/git/${ORGANIZATION}"
BUIC_QCOM_BASE="p1/package/qualcomm"
BUIC_QCOM_REPO="${BUIC_QCOM_BASE}/${REPOSITORY}.git"
CODEX_REPO=`echo p1/package/qualcomm/${REPOSITORY}.git | tr '/' '-'`

echo "#########################################"
echo "                DETAILS"
echo ""
echo "REPOSITORY=${REPOSITORY}"
echo "CHIPCODE=${CHIPCODE}"
echo "CREDENTIALS=${CREDENTIALS}"
echo "#########################################"
echo "                PROXY"
declare -x ftp_proxy="cntlm:3128"
declare -x http_proxy="cntlm:3128"
declare -x https_proxy="cntlm:3128"
export | grep proxy
echo "#########################################"
#################################### SETUP #################################
if [ ! -e HEAD ]; then
    git init --bare
    git config remote.origin.url "${CHIPCODE}/${REPOSITORY}.git"
    # Codex requires this to workaround "the Peer's Certificate issuer is not recognized."
    git config http.sslVerify "false"
fi

# Set credentials file
set_store ${CREDENTIALS}

if git remote | grep ${BUIC_HOST} > /dev/null; then
    echo "${BUIC_HOST} remote already present"
else
    git remote add ${BUIC_HOST} ${BUIC_HOST}:${BUIC_QCOM_REPO}
fi
git remote -v

#################################### BUIC-SCM #################################
header1 "${BUIC_HOST}"
echo "git -c core.askpass=false fetch --tags ${BUIC_HOST} refs/heads/*:refs/heads/*"
git -c core.askpass=false fetch --tags ${BUIC_HOST} refs/heads/*:refs/heads/*

[ $? -ne 0 ] && exit 1

#################################### CHIPCODE #################################
header1 "FETCH ORIGIN"
echo "git -c core.askpass=false fetch --force --tags origin refs/heads/*:refs/heads/*"
git -c core.askpass=false fetch --force --tags origin refs/heads/*:refs/heads/* > ${REPOSITORY}.update  2>&1

echo "Tag fetch complete"

[ $? -ne 0 ] && exit 1

# Get changes in EFS files
new_tags=($( grep 'new tag' ${REPOSITORY}.update  | tr -s ' ' | cut -d' ' -f 5))
if [ "${#new_tags[@]}" -ne 0 ]; then
    efs_script_files='modem_proc/mcfg/mcfg_gen/scripts/data/efs_files'
    efs_conf_files='modem_proc/mcfg/mcfg_gen/generic'

    for tag in "${new_tags[@]}"; do
        changes=$(git diff ${tag}^ ${tag} --name-status | grep -e ${efs_conf_files} -e ${efs_script_files})

        if [ -n "${changes}" ]; then
            sed -i '/'${tag}'/r /dev/stdin' ${REPOSITORY}.update <<< "   efs changes:
${changes}"
        fi
    done
fi

cat ${REPOSITORY}.update

# Promote changes
echo "Promote changes"
cp -v ${REPOSITORY}.update /u01/app/jenkins/documents/mdm_sync

if [ 0 -eq 1 ]; then
    #################################### CODEX ###################################
    header1 "CODEX"
    if git remote | grep codex > /dev/null; then
        echo -e "codex remote already present\n"
    else
        git remote add codex ${CODEX}/${CODEX_REPO}
    fi
    git remote -v

    if [[ ${REPOSITORY} =~ mdm9650-le-2-1 ]]; then
        header2 "PUSH HEADS"
        echo "time git -c core.askpass=false push --all codex -v"
        PUSH_START=$(date +%s)
        time git -c core.askpass=false push --all codex -v

        header2 "PUSH TAGS"
        echo "time git -c core.askpass=false push --tags codex -v"
        time git -c core.askpass=false push --tags codex -v
        PUSH_END=$(date +%s)
        PUSH_TIME=$((PUSH_END - PUSH_START))
        echo "Push took ${PUSH_TIME} seconds"
        if [ $PUSH_TIME -le 60 ] ; then
            echo "Waiting 1 minute before next push..."
            sleep 1m
        elif [ $PUSH_TIME -le 900 ] ; then
            echo "Waiting 15 minutes before next push..."
            sleep 15m
        else
            echo "Waiting $((PUSH_TIME * 2 / 60)) minutes before next push..."
            sleep $((PUSH_TIME * 2))s
        fi

        header2 "FETCH"
        echo "git -c core.askpass=false fetch --tags codex refs/heads/*:refs/heads/*"
        git -c core.askpass=false fetch --tags codex refs/heads/*:refs/heads/* > ${REPOSITORY}-codex.update  2>&1
        cat ${REPOSITORY}-codex.update

        echo "Promote changes"
        cp -v ${REPOSITORY}-codex.update /u01/app/jenkins/documents/mdm_sync
    fi
fi

#################################### BUIC-SCM #################################
header1 "${BUIC_HOST}"
header2 "PUSH HEADS"
echo "time git push --force --all ${BUIC_HOST} -v"
PUSH_START=$(date +%s)
time git push --force --all ${BUIC_HOST} -v

header2 "PUSH TAGS"
echo "time git push --force --tags ${BUIC_HOST} -v"
time git push --force --tags ${BUIC_HOST} -v
PUSH_END=$(date +%s)
PUSH_TIME=$((PUSH_END - PUSH_START))
echo "Push took ${PUSH_TIME} seconds"
if [ $PUSH_TIME -le 60 ] ; then
    echo "Waiting 1 minute before next push..."
    sleep 1m
elif [ $PUSH_TIME -le 900 ] ; then
    echo "Waiting 15 minutes before next push..."
    sleep 15m
else
    echo "Waiting $((PUSH_TIME * 2 / 60)) minutes before next push..."
    sleep $((PUSH_TIME * 2))s
fi



############################### BSP AND MODEM #################################
case "${REPOSITORY}" in
    mdm9615-le-5-0_amss_oem_wtrmod-wtrmod | mdm9615-le-5-5-1_amss_oem)
        PUSH_BSP="qcom-mdm9x15"
        ;;
    mdm9607-le-2-0-1_amss_standard_oem )
        PUSH_BSP="qcom-mdm9x28"
        ;;
    mdm9607-le-2-2_amss_standard_oem )
        PUSH_BSP="qcom-mdm9x28-le-2-2"
        ;;
    mdm9607-le-2-4_amss_standard_oem )
        PUSH_BSP="qcom-mdm9x28-le-2-4"
        ;;
    mdm9640-le-3-1_amss_standard_oem )
        PUSH_BSP="qcom-mdm9x40"
        ;;
    mdm9650-le-2-1_amss_standard_oem )
        PUSH_BSP="qcom-mdm9x50"
        ;;
    mdm9650-le-2-3_amss_standard_oem )
        PUSH_BSP="qcom-mdm9x50-le-2-3"
        ;;
    sa415m-le-1-7_amss_standard_oem )
        PUSH_BSP="qcom-sa415m-le-1-7"
        ;;
    sa415m-le-1-7_amss_standard_oem_imx )
        PUSH_BSP="qcom-sa415m-le-1-7-imx"
        ;;
    sa515m-le-2-0_amss_standard_oem )
        PUSH_BSP="qcom-sa515m-le-2-0"
        ;;
    sa515m-le-2-0_amss_standard_oem_eap )
        PUSH_BSP="qcom-sa515m-le-2-0-eap"
        ;;
    sa515m-le-2-1_amss_standard_oem )
        PUSH_BSP="qcom-sa515m-le-2-1"
        ;;
    sa515m-le-2-1_amss_standard_oem_eap )
        PUSH_BSP="qcom-sa515m-le-2-1-eap"
        ;;
    sa515m-le-2-1-1_amss_standard_oem )
        PUSH_BSP="qcom-sa515m-le-2-1-1"
        ;;
    sa515m-le-2-1-1_amss_standard_oem_eap )
        PUSH_BSP="qcom-sa515m-le-2-1-1-eap"
        ;;
    sa515m-le-2-1-3_amss_standard_oem )
        PUSH_BSP="qcom-sa515m-le-2-1-3"
        ;;
    sa515m-le-2-1-3_amss_standard_oem_eap )
        PUSH_BSP="qcom-sa515m-le-2-1-3-eap"
        ;;
esac

if [ ! -z "${PUSH_BSP}" ]; then
    header1 "${PUSH_BSP}"
    PUSH_BSP="${BUIC_QCOM_BASE}/${PUSH_BSP}"
    PUSH_MODEM="${PUSH_BSP}-modem"
    PUSH_BOOT="${PUSH_BSP}-boot"
    [[ ! "${PUSH_BSP}" =~ .*-sa[0-9]{3,3}m-.* ]] && PUSH_RPM="${PUSH_BSP}-rpm" || PUSH_RPM="${PUSH_BSP}-aop"
    PUSH_TZ="${PUSH_BSP}-tz"
    PUSH_UEFI="${PUSH_BSP}-uefi"

    header2 "TAGS"
    for repo in ${PUSH_BSP} ${PUSH_MODEM} ${PUSH_BOOT} ${PUSH_RPM} ${PUSH_TZ} ${PUSH_UEFI}; do
        remote="${BUIC_HOST}:/${repo}"
        git ls-remote ${remote} --exit-code 2> /dev/null
        if [ $? = 0 ]; then
            # Qualcomm changes the hashes for the tags every once in a while, so we only push new ones
            # Check if the tag already exist
            local_tags=($(git tag -l))
            local_cas_tag="${local_tag}_cas"

            for local_tag in "${local_tags[@]}"; do

                # Point to the commit not the tag
                hash=$(git rev-parse --verify "${local_tag}"^{commit})

                if ! git ls-remote --exit-code --tags ${remote} refs/tags/${local_tag} &>/dev/null; then
                    echo "time git push -v --force ${remote} refs/tags/${local_tag}:refs/tags/${local_tag}"
                    PUSH_START=$(date +%s)
                    time git push -v --force "${remote}" "refs/tags/${local_tag}:refs/tags/${local_tag}"
                    PUSH_END=$(date +%s)
                    PUSH_TIME=$((PUSH_END - PUSH_START))
                    echo "Push took ${PUSH_TIME} seconds"
                    if [ $PUSH_TIME -le 60 ] ; then
                        echo "Waiting 1 minute before next push..."
                        sleep 1m
                    elif [ $PUSH_TIME -le 900 ] ; then
                        echo "Waiting 15 minutes before next push..."
                        sleep 15m
                    else
                        echo "Waiting $((PUSH_TIME * 2 / 60)) minutes before next push..."
                        sleep $((PUSH_TIME * 2))s
                    fi
                fi

                # Push the continenta development branch if it does not exist
                if [[ "${PUSH_BSP}" =~ .*-sa[0-9]{3,3}m.*-([[:alpha:]]+) ]]; then
                    if [[ "${BASH_REMATCH[1]}" =~ eap|imx ]]; then
                        branches=("${PUSH_BSP}-eap")
                    else
                        # BSP is an special case here
                        branches=(${PUSH_BSP}-bsp ${PUSH_MODEM} ${PUSH_BOOT} ${PUSH_RPM} ${PUSH_TZ} ${PUSH_UEFI})
                    fi
                    # Create the branches in the same repository. Usuallthe the BSP one
                    for suffix in ${branches[@]}; do
                        suffix=$(echo "${suffix//-/ }" | awk '{print $NF}')
                        local_cas_tag="${local_tag}-${suffix}_cas"

                        if ! git ls-remote --exit-code ${remote} refs/heads/${local_cas_tag} &>/dev/null; then
                            echo "time git push -v ${remote} ${hash}:refs/heads/${local_cas_tag}"
                            PUSH_START=$(date +%s)
                            time git push -v "${remote}" "${hash}:refs/heads/${local_cas_tag}"
                            PUSH_END=$(date +%s)
                            PUSH_TIME=$((PUSH_END - PUSH_START))
                            echo "Push took ${PUSH_TIME} seconds"
                            if [ $PUSH_TIME -le 60 ] ; then
                                echo "Waiting 1 minute before next push..."
                                sleep 1m
                            elif [ $PUSH_TIME -le 900 ] ; then
                                echo "Waiting 15 minutes before next push..."
                                sleep 15m
                            else
                                echo "Waiting $((PUSH_TIME * 2 / 60)) minutes before next push..."
                                sleep $((PUSH_TIME * 2))s
                            fi
                        fi
                    done
                fi
            done
        else
            echo "${remote} is not available for pushing"
        fi
    done
else
    echo "bsp and modem push is not enabled"
fi
###############################################################################
echo "END: $(basename $0) [${RET_CODE}]: $(date)"
