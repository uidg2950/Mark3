#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2019 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: sync_imx.sh
# *
# *  Description: Keep on sync imx8 conti repos with external counterparts:
# *               Refer to repo_map on linux/sync/sync.lib to configure the list.
# *               The list can enable or disable the push to conti repos.
# *               push-disabled repos via sync.lib allow to track new releases
# *               without clone the whole repo. Specific releases can be pushed
# *               individually using the 'git push' generated commands.
# *
# *****************************************************************************
echo "START: $(basename "$0") $(date)"

# COMMAND LINE PARAMETERS
# Final decision to push to repository is taken as an AND between PUSH_ENABLED
# in this script and individual configurations of 'PUSH_ENABLED' from repo_map
CHIPSET="${1}"
PUSH_ENABLED="${2}"
DEBUG_ENABLED="${3}"

echo "Import external libraries"
source .launchers/linux/common.lib
source .launchers/linux/sync/sync.lib

if [ "$#" -ne 3 ]; then
    bail "Illegal number of parameters: $#"
fi

# SCRIPT VARIABLES
BUIC_HOST="buic-scm"
SYNC_DIR="/u01/app/jenkins/documents/${CHIPSET}_sync"
export http_proxy="http://cntlm:3128"
export https_proxy="https://cntlm:3128"

PUSH(){
    [ "${PUSH_ENABLED}" == true ] && [ "${push_enabled}" == true ] && "${@}"
}

DEBUG(){
    [ "${DEBUG_ENABLED}" == true ] && "${@}"
}

echo "***************************************"
echo "             GLOBAL DETAILS"
echo
echo "CHIPSET=${CHIPSET}"
echo "PUSH_ENABLED=${PUSH_ENABLED}"
echo "DEBUG_ENABLED=${DEBUG_ENABLED}"
echo "***************************************"

# Sanity checks
[[ -d "${SYNC_DIR}" ]] || mkdir -p "${SYNC_DIR}"

for repo_pair in $(get_associative_list "${CHIPSET}_detached"); do
    push_enabled=$(echo "${repo_pair}" | cut -d'@' -f1)
    external_repo=$(echo "${repo_pair}" | cut -d'@' -f2)
    conti_repo=$(echo "${repo_pair}" | cut -d'@' -f3)

    echo "***************************************"
    echo "                DETAILS"
    echo
    echo "push_enabled=${push_enabled}"
    echo "external_repo=${external_repo}"
    echo "conti_repo=${conti_repo}"
    echo "***************************************"

    pkg_dir=$(basename "${external_repo}" | sed 's@.git@@g')
    pkg_dir="${pkg_dir}.git"

    [ ! -d "${pkg_dir}" ] && mkdir "${pkg_dir}"
    pushd "${pkg_dir}"

        ## EXTERNAL
        header4 "FETCH ORIGIN FROM EXTERNAL"
        if [ ! -e HEAD ]; then
            git init --bare
            git config remote.origin.url "${external_repo}"
        fi
        git remote -v

        echo "git -c core.askpass=false fetch --tags origin refs/heads/*:refs/heads/*"
        git -c core.askpass=false fetch --tags origin refs/heads/*:refs/heads/* > "${pkg_dir}.update"  2>&1
        cat "${pkg_dir}.update"

        # Promote changes
        echo "Promote changes"
        cp -v "${pkg_dir}.update" "${SYNC_DIR}/"
        [[ $? -ne 0 ]] && bail "Unable to copy artifacts to ${SYNC_DIR}"

        ## CONTI
        header4 "PUSH TO CONTI ${BUIC_HOST}"
        if git remote | grep ${BUIC_HOST} > /dev/null; then
            echo "${BUIC_HOST} remote already present"
        else
            git remote add "${BUIC_HOST}" "${conti_repo}"
        fi
        git remote -v

        header4 "PUSH HEADS"
        PUSH git push --all "${BUIC_HOST}" -v

        header4 "PUSH TAGS"
        PUSH git push --tags "${BUIC_HOST}" -v

        # Get remote branches to create _cas counterparts later
        remote_branches=$(git ls-remote --heads --quiet \
                        | grep refs | cut -f2 | sed 's@refs/heads/@@g')

        header4 "Create _cas branches if needed"
        for branch in $remote_branches; do
            cas_branch="${branch}_cas"
            echo "[${branch} -> ${cas_branch}]"
            if [[ $(git ls-remote --heads ${conti_repo} ${cas_branch} | wc -l) -eq 0 ]]; then

                echo "> git push ${BUIC_HOST} ${branch}:${cas_branch}"
                PUSH git push $BUIC_HOST $branch:$cas_branch -v
            else
                echo "${cas_branch} branch creation not needed. Already exists on remote"
            fi
        done
    popd

done

###############################################################################
echo "END: $(basename "$0") [${RET_CODE}]: $(date)"
