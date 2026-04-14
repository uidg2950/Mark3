#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2017 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: remove_local_tags.sh
# *
# *  Description: Remove local tags not present in remote repository
# *
# *
# *****************************************************************************

# Check for the remote tags
remote_tag=$(git ls-remote --tags origin | cut -d '/' -f 3)

# Count the remote tags
count_remote_tags=$(echo "$remote_tag" | wc -l)

# Check for the local tags
local_tag=$(git tag -l)

# Count the local tags
count_local_tags=$(echo "$local_tag" | wc -l)

# Compare, if there are more tags in local than in remote list
if [ "${count_local_tags}" -gt "${count_remote_tags}" ]; then
    # Compare and list local tags not found in remote, take first column values
    tags_not_found=$(comm -23 <(echo "${local_tag}") <(echo "${remote_tag}"))
    # Erase tags not found in remote
    echo ${tags_not_found} ${REPO_PROJECT}
    git tag -d ${tags_not_found}
fi
