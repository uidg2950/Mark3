#!/bin/bash
#******************************************************************************
# *
# *   (c) 2013-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: build_documentation.sh
# *
# *   Description: This script compares the api from a previous build and
# *   creates new documentation if the api has changed and will upload it
# *
#******************************************************************************

##To install diff2html-cli:
# apt-get install -y npm
# npm config set strict-ssl false
# npm install -g n
# n stable
## Log out (or close terminal) and log in again (open terminal)
# npm install -g diff2html-cli
# apt-get remove nodejs #to remove outdated version
WORKSPACE=${1?WORKSPACE is required}
API_DIR=${2?API_DIR is required}
PREVIOUS_API=${3?PREVIOUS_API is required}
BUILD_FILES_URL=${4?BUILD_FILES_URL is required}
RELEASE_ID=${5?RELEASE_ID is required}
BASELINE_NAME=${6?BASELINE_NAME is required}
PUSH_RESULTS=${7?PUSH_RESULTS is required}
REFACTORING=${8?REFACTORING is required}


call_verbosely()
{
    echo "$*"
    "$@"
}

is_selinux_enabled_on_target()
{
    # apart from configuration setting, it is also required that the
    # most important repositories are avail in working area:
    grep -E "^SELINUX=(enforcing|permissive)" "${BUILD_FILES_URL}/layers/project"/*/config/pkgcfg/selinux/config >/dev/null 2>/dev/null \
        && [ -d "${BUILD_FILES_URL}/package/opensource/refpolicy" ] \
        && [ -d "${BUILD_FILES_URL}/package/conti/conti-tp-core-sepolicy" ]
}

echo "Import common.lib library"
source "${WORKSPACE}/.launchers/linux/common.lib"
echo "Import api_html.lib library"
source "${WORKSPACE}/.launchers/linux/api_html.lib"

pushd "${WORKSPACE}"
# Cleanup
[ -d "${WORKSPACE}/docs" ] && rm -rf ${WORKSPACE}/docs
mkdir -pv "${WORKSPACE}/docs" --verbose

if [ "$PREVIOUS_API" != "-" -a -d "$PREVIOUS_API" ]; then
    API_DIFF_FILE="${WORKSPACE}/docs/api.diff"
    API_DIFF_HTML="${WORKSPACE}/docs/api_diff.html"

    header1 "Creating api_diff"
    #Try to exclude comments and a comment with timestamp
    IGNORE_PATTERN=('"It was generated on"')
    for PATTERN in "${IGNORE_PATTERN[@]}"; do
        EXCLUDE=$EXCLUDE" -I "${PATTERN}
    done

    echo "eval diff -ruw ${EXCLUDE} ${PREVIOUS_API} ${API_DIR} > ${API_DIFF_FILE}"
    eval diff -ruw ${EXCLUDE} "${PREVIOUS_API}" "${API_DIR}" > "${API_DIFF_FILE}"

    #Formating diff file for compatibility with diff2html
    sed -i "s,${PREVIOUS_API},a/${PREVIOUS_API},g" "${API_DIFF_FILE}"
    sed -i "s,${API_DIR},b/${API_DIR},g" "${API_DIFF_FILE}"
    #Removes timestamps, e.g: 2016-02-11 09:10:12.191514994 -0600
    sed -i "s/[0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\} [0-9]\{2\}:[0-9]\{2\}:[0-9]\{2\}\.[0-9]* [-+][0-9]\{4\}//g" "${API_DIFF_FILE}"

    ADD_TABLES=$(grep -c "Only in" ${API_DIFF_FILE})
    if [ "${ADD_TABLES}" != 0 ]; then
        mapfile -t removed < <(grep 'Only in a/' ${API_DIFF_FILE})
        mapfile -t added < <(grep 'Only in b/' ${API_DIFF_FILE})
        sed -i '/Only in/d' ${API_DIFF_FILE}
    fi

    if [ ! -s "${API_DIFF_FILE}" ]; then
        # We don't exit as there might be changes on mainpage.dox  (not header files)
        echo "API hasn't changed"
    else
        #Check if diff2html is available
        [ "$(command -v diff2html)" == "" ] && bail "diff2html not found"
        echo "diff2html --style side -F ${API_DIFF_HTML} -i file -- ${API_DIFF_FILE}"
        diff2html --style side -F "${API_DIFF_HTML}" -i file -- "${API_DIFF_FILE}"
        sed -i 's/<title>.*<\/title>/<title>API DIFF<\/title>/' "${API_DIFF_HTML}"
        sed -i '/<h1>.*<\/h1>/d' "${API_DIFF_HTML}"

        if [ "${ADD_TABLES}" != 0 ]; then
            REMOVED_TABLE=""
            ADDED_TABLE=""
            if [ -n "${removed}" ]; then
                create_table removed[@] "REMOVED" "$PREVIOUS_API" REMOVED_TABLE
            fi

            if [ -n "${added}" ]; then
                create_table added[@] "ADDED" "$API_DIR" ADDED_TABLE
            fi
            TABLES="${REMOVED_TABLE}${ADDED_TABLE}"

            cp ${API_DIFF_HTML} ${API_DIFF_HTML}.orig
            awk -v r="$TABLES" '/<\/table><\/div>/{print; print r;next}1' ${API_DIFF_HTML}.orig > ${API_DIFF_HTML}
            rm ${API_DIFF_HTML}.orig
        fi
    fi
else
    echo "No PREVIOUS_API ${PREVIOUS_API} available"
fi

if is_selinux_enabled_on_target ; then
    header1 "Generate SELinux policy documentation"
    call_verbosely make -C "${BUILD_FILES_URL}" refpolicy-doc
    # if command fails, the next make command will automatically fail as well -> we can ignore the return value here
fi

header1 "Generate Doxygen documentation"
call_verbosely make -C "${BUILD_FILES_URL}" conti-tp-common-docs
RET_CODE=$?

if [ "${RET_CODE}" -eq 0 ]; then
    header2 "Copying platform"
    platform_doc="${BUILD_FILES_URL}/package/conti/conti-tp-common/sdk-doc/doxyoutput/html"
    if [ -d "${platform_doc}" ]; then
        cp -Rv "${platform_doc}" "${WORKSPACE}/docs/telematics"
    fi

    header2 "Copying hal"
    hal_doc="${BUILD_FILES_URL}/package/conti/conti-tp-common/sdk-doc/hal/doxyoutput/html"
    if [ -d "${hal_doc}" ]; then
        cp -Rv "${hal_doc}" "${WORKSPACE}/docs/telematics_hal"
    fi

    header2 "Copying framework"
    framework_doc="${BUILD_FILES_URL}/package/conti/conti-tp-common/sdk-doc/framework/doxyoutput/html"
    if [ -d "${framework_doc}" ]; then
        cp -Rv "${framework_doc}" "${WORKSPACE}/docs/telematics_framework"
    fi
else
    echo "Unable to make conti-tp-common-docs, exiting"
    exit ${RET_CODE}
fi

header1 "Copy Modem ICD documentation"
mkdir -p "${WORKSPACE}/docs/ICD" --verbose
if [[ "${RELEASE_ID}" =~ sa(4|5)15m ]]; then
    modem_dir="SA*_modem"
    find "${BUILD_FILES_URL}/package/qualcomm/qcom-modem/${modem_dir}/modem_proc/nad/api/" -regextype posix-egrep -regex '.*\.(html|css)' -exec cp -v {} docs/ICD \;
else
    find "${BUILD_FILES_URL}/package/qualcomm/qcom-modem/modem_proc/nad/api/" -regextype posix-egrep -regex '.*\.(html|css)' -exec cp -v {} docs/ICD \;
fi

# FIXME: Future integrators I hope you fix the duplication when executing this scrip twice ;)
header1 "Deploy documentation"
if [ "${PUSH_RESULTS}" = "true" ] || [[ ! "${REFACTORING}" =~ .*JENKINS.* ]]; then
    # This is share drive used for storing the SDKs
    dir_sdk_remote="/u01/app/jenkins/documents/sdk_documents"
    if [ -d "${dir_sdk_remote}" ]; then
        echo "Deploying documentation to ${dir_sdk_remote}"
        baseline_dox_dir="${WORKSPACE}/${BASELINE_NAME}" # Hopefully these variables are never empty
        [ -d "${baseline_dox_dir}" ] && rm -rf "${baseline_dox_dir}" --preserve-root
        mv -v "${WORKSPACE}/docs" "${baseline_dox_dir}"
        rsync -r -a --verbose "${baseline_dox_dir}"  "${dir_sdk_remote}/${RELEASE_ID}"
        # Create link to the latest baseline
        url="http://${DOCUMENTATION_SERVER}/sdk/${RELEASE_ID}/${BASELINE_NAME}/"
        html_latest="<html><script>window.location.href='${url}'</script></html>"
        echo "creating link to latest ---> ${BASELINE_NAME}"
        echo "${html_latest}" > "${dir_sdk_remote}/${RELEASE_ID}/latest.html"
    else
        bail "sharedrive ${dir_sdk_remote} not available"
    fi

    target_docdir="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}"
    if [ -d "${target_docdir}" ]; then
        echo "Deploying documentation tarball to ${target_docdir}"
        baseline_dox_file="${BASELINE_NAME}_doxygen.tar.gz"
        echo "tar -zcf ${baseline_dox_file} ${BASELINE_NAME}"
        tar -zcf "${baseline_dox_file}" "${BASELINE_NAME}"
        rsync -r -a --verbose "${baseline_dox_file}" "${target_docdir}"
    else
        bail "The tarball file ${baseline_dox_file} couldn't deployed"
    fi
else
    echo "Deployment is not enabled"
    echo "PUSH_RESULTS=${PUSH_RESULTS}"
fi
popd

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
