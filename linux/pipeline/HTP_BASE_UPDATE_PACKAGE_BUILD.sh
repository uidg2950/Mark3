#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016-2024 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:
# *         HTP_BASE_UPDATE_PACKAGE_BUILD.sh
# *
# *  Description:
# *
# *****************************************************************************
echo "START: $(basename $0) $(date)"

WORKSPACE=${1}
RELEASE_ID=${2}
BASELINE_NAME=${3}
CAS_TARGET_HW=${4}
FLAVOR=${5}
PREVIOUS_BUILD=${6}


echo "Import ${WORKSPACE}/.launchers/linux/common.lib library"
source ${WORKSPACE}/.launchers/linux/common.lib
echo "Import ${WORKSPACE}/.launchers/linux/base.lib library"
source ${WORKSPACE}/.launchers/linux/base.lib

# Prepare environment
PROD_STR=$(check_and_get_prod_str ${FLAVOR})
JOB_NAME=$(basename ${WORKSPACE} | cut -d@ -f1)
BASELINE_BLD_DIR="/u01/app/jenkins/builds/DSU/${JOB_NAME}"
PREVIOUS_BUILD_DIR="${BASELINE_BLD_DIR}/${PREVIOUS_BUILD}"
BANNER_FILE=$(find ${WORKSPACE}/release -name make_banner -print -quit)
UP_BANNER_DIR="${WORKSPACE}/UP_BANNER"
UP_BANNER_MIN_DIR="${WORKSPACE}/UP_BANNER_MIN"
UP_100M_DIR="${WORKSPACE}/UP_100M"
UP_10M_DIR="${WORKSPACE}/UP_10M"
UP_DIFF_RECOVERY="${WORKSPACE}/UP_DIFF_RECOVERY"
UP_DIFF_SSU="${WORKSPACE}/UP_DIFF_SSU"
UP_FULL_RECOVERY="${WORKSPACE}/UP_FULL_RECOVERY"
UP_FULL_SSU="${WORKSPACE}/UP_FULL_SSU"

UPC_DIRS=("${UP_BANNER_MIN_DIR}" "${UP_BANNER_DIR}" "${UP_100M_DIR}" "${UP_10M_DIR}")

[[ "${RELEASE_ID}" =~ otp-mdm9x(28|50).* ]] && EXTENDED="true" || EXTENDED="false"

if [ "${EXTENDED}" == "true" ]; then
    #Enhanced Update packages to be created
    UPC_DIRS+=("${UP_DIFF_RECOVERY}" "${UP_DIFF_SSU}" "${UP_FULL_RECOVERY}" "${UP_FULL_SSU}")
fi

UPC_SUB_DIRS=(base_files new_files diff_update_files non_diff_update_files signature_files additional_files xml_files)
IMAGES=("boot.*" "dsp*.ubifs" "system.ubifs")
IMAGES_MIN=("system.ubifs")
IMAGES_SSU=("dsp*.ubifs" "system.ubifs")
IMAGES_RECOVERY=("boot.img" "dsp*.ubifs" "system.ubifs")

# This is needed to create a difference with the boot image
export bld_version_number=$(grep bld_version_number ${WORKSPACE}/.build/env-buildsys-static | sed 's/.*=//' | sed 's/$/-up/')
echo "export bld_version_number=${bld_version_number}"

if [ "${PREVIOUS_BUILD}" == "update_package" ]; then
    BANNER_SUFFIX="UP"
else
    BANNER_SUFFIX="BP"
fi

# For image creation (Size)
IMG_SZ=$(get_image_size "${RELEASE_ID}")            # make "image" creates only 2K images by default

# Main execution
RET_CODE=0
PREVIOUS_BANNER=$(get_banner_text "${BANNER_FILE}")

if [ "${PREVIOUS_BUILD}" == "bullseye" ]; then
    header1 "Remove previous logs"
    rm -rfv logs/
fi

if [ "${PREVIOUS_BUILD}" == "update_package" ]; then
    header1 "COPY PLATFORM IMAGES"
    if [ -d "${WORKSPACE}/release/images" ]; then
        if [ "${RELEASE_ID}" == "otp-ipth-1.y" ]; then
            mkdir -p ${PREVIOUS_BUILD_DIR} --verbose
            echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/release/images ${PREVIOUS_BUILD_DIR}"
            rsync -av --no-o --no-g --delete "${WORKSPACE}/release/images" "${PREVIOUS_BUILD_DIR}"
        else
            for DIR in "${UPC_DIRS[@]}"; do
                for SUB_DIR in "${UPC_SUB_DIRS[@]}"; do
                    mkdir -p ${DIR}/${SUB_DIR} --verbose
                done

                #Determining images to be used
                case ${DIR} in
                    ${UP_BANNER_MIN_DIR})
                        MYIMAGES=("${IMAGES_MIN[@]}")
                        ;;
                    ${UP_DIFF_SSU}|${UP_FULL_SSU})
                        MYIMAGES=("${IMAGES_SSU[@]}")
                        ;;
                    ${UP_DIFF_RECOVERY}|${UP_FULL_RECOVERY})
                        MYIMAGES=("${IMAGES_RECOVERY[@]}")
                        ;;
                    *)
                        MYIMAGES=("${IMAGES[@]}")
                        ;;
                esac

                if [ ! "${DIR}" == "${UP_FULL_RECOVERY}" ] && [ ! "${DIR}" == "${UP_FULL_SSU}" ]; then
                    echo "Processing for ${MYIMAGES}"
                    for image in "${MYIMAGES[@]}"; do
                        cp -v ${WORKSPACE}/release/images/devel/2K/${image} ${DIR}/base_files
                    done
                else
                    # base_files are required just for DIFF packages
                    echo "base_files not required for Full package: ${DIR}"
                fi
            done
        fi
    else
        echo "Directory ${WORKSPACE}/release/images is not available"
    fi
fi

if [ -d "${WORKSPACE}/release/images" ]; then
    header1 "CREATE BANNER DELTA IMAGE"
    echo "bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} ${BANNER_SUFFIX} true ${PROD_STR}"
    bash ${WORKSPACE}/.launchers/linux/build_update_banner.sh ${WORKSPACE} ${BASELINE_NAME} ${BANNER_SUFFIX} true ${PROD_STR}

    if [ "${RELEASE_ID}" == "otp-ipth-1.y" ]; then

        header1 "COPY BANNER UPDATE IMAGES"
        mkdir -p "${PREVIOUS_BUILD_DIR}/images_upc" --verbose
        echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/release/images/ ${PREVIOUS_BUILD_DIR}/images_upc"
        rsync -av --no-o --no-g --delete ${WORKSPACE}/release/images/ "${PREVIOUS_BUILD_DIR}/images_upc"
    else
        BANNER_CHANGED=false
        for DIR in "${UPC_DIRS[@]}"; do
            if [ "${DIR}" == "${UP_BANNER_MIN_DIR}" ];then
                header1 "COPY BANNER UPDATE IMAGES"
                for image in "${IMAGES_MIN[@]}"; do
                    cp -v ${WORKSPACE}/release/images/devel/2K/${image} ${DIR}/new_files
                done
            else
                if [ "${EXTENDED}" == "true" ]; then
                    if [ "${BANNER_CHANGED}" = false ]; then
                        header2 "Change in linux package for boot image"
                        UTS_FILE="${WORKSPACE}/package/opensource/linux/include/linux/uts.h"
                        echo "sed -i 's/\"Linux\"/\"Linux-UP\"/g' ${UTS_FILE}"
                        sed -i 's/"Linux"/"Linux-UP"/g' ${UTS_FILE}

                        echo "ssh -tt localhost \"cd ${WORKSPACE} && make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}\""
                        ssh -tt localhost "cd ${WORKSPACE} && make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
                        BANNER_CHANGED=true
                    fi
                fi
                #Determining images to be used
                case ${DIR} in
                    ${UP_BANNER_MIN_DIR})
                        MYIMAGES=("${IMAGES_MIN[@]}")
                        ;;
                    ${UP_DIFF_SSU}|${UP_FULL_SSU})
                        MYIMAGES=("${IMAGES_SSU[@]}")
                        ;;
                    ${UP_DIFF_RECOVERY}|${UP_FULL_RECOVERY})
                        MYIMAGES=("${IMAGES_RECOVERY[@]}")
                        ;;
                    *)
                        MYIMAGES=("${IMAGES[@]}")
                        ;;
                esac

                header1 "COPY BANNER UPDATED IMAGES"
                for image in "${MYIMAGES[@]}"; do
                    if [[ "${DIR}" =~ UP_FULL_.* ]]; then
                        cp -v ${WORKSPACE}/release/images/devel/2K/${image} ${DIR}/non_diff_update_files
                    else
                        cp -v ${WORKSPACE}/release/images/devel/2K/${image} ${DIR}/new_files
                    fi
                done
            fi
        done

        header1 "CREATE BOOT IMAGE OF 100M"
        BOOT_IMAGE=$(find ${UP_100M_DIR}/new_files/ -regextype posix-egrep -regex '.*/boot\.(img|mbn)$' -print -quit)
        [ -z "${BOOT_IMAGE}" ] && bail "No boot.[img|mbn] could be found at ${UP_100M_DIR}"
        BOOT_IMAGE_BAK=${BOOT_IMAGE}.bak
        BULK=${UP_100M_DIR}/new_files/bulk

        echo "mv ${BOOT_IMAGE} ${BOOT_IMAGE_BAK}"
        mv ${BOOT_IMAGE} ${BOOT_IMAGE_BAK}

        echo "dd if=/dev/urandom of=${BULK} bs=1M count=100"
        dd if=/dev/urandom of=${BULK} bs=1M count=100

        echo "cat ${BOOT_IMAGE_BAK} ${BULK} > ${BOOT_IMAGE}"
        cat ${BOOT_IMAGE_BAK} ${BULK} > ${BOOT_IMAGE}

        rm -v ${BULK} ${BOOT_IMAGE_BAK}


        header1 "CREATE SYSTEM IMAGE OF UP_10M"
        echo "sed -i '/create-image ]; then/i dd if=\/dev\/urandom of=\${prodfsdir}\/root\/delta_file bs=1M count=10' ${WORKSPACE}/tools/build/scripts/install-prodfs"
        sed -i '/create-image ]; then/i dd if=\/dev\/urandom of=${prodfsdir}\/root\/delta_file bs=1M count=10' ${WORKSPACE}/tools/build/scripts/install-prodfs

        export PATH=$PATH:/usr/bin:/sbin
        header2 "MAKE image${IMG_SZ}"
        echo "make image${IMG_SZ} ${PROD_STR}"
        make "image${IMG_SZ}" ${PROD_STR}

        for image in "${IMAGES[@]}"; do
            cp -v ${WORKSPACE}/release/images/devel/2K/${image} ${UP_10M_DIR}/new_files
        done

        header2 "Remove custom changes"
        if [ "${EXTENDED}" == "true" ]; then
            echo "sed -i 's/\"Linux-UP\"/\"Linux\"/g' ${UTS_FILE}"
            sed -i 's/"Linux-UP"/"Linux"/g' ${UTS_FILE}

            echo "ssh -tt localhost \"cd ${WORKSPACE} && make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}\""
            ssh -tt localhost "cd ${WORKSPACE} && make ${PROD_STR} CAS_TARGET_HW=${CAS_TARGET_HW}"
        fi
        echo "sed -i '/delta_file/d' ${WORKSPACE}/tools/build/scripts/install-prodfs"
        sed -i '/delta_file/d' ${WORKSPACE}/tools/build/scripts/install-prodfs

        export PATH=$PATH:/usr/bin:/sbin
        echo "make ${PROD_STR} ${CAS_TARGET}"
        make ${PROD_STR} ${CAS_TARGET}
    fi
else
    echo "Directory ${WORKSPACE}/release/images is not available"
fi

if [ "${PREVIOUS_BUILD}" == "bullseye" ]; then
    header1 "copying logs"
    cp -rv logs/ "${BASELINE_BLD_DIR}/${PREVIOUS_BUILD}/logs_upc"
fi

header1 "CREATE UPDATE PACKAGE"
if [ "${RELEASE_ID}" == "otp-ipth-1.y" ]; then
    echo "${WORKSPACE}/.launchers/linux/build_update_package.sh ${WORKSPACE} ${BASELINE_BLD_DIR} ${PREVIOUS_BUILD} ${CAS_TARGET_HW} ${PREVIOUS_BANNER}"
    bash ${WORKSPACE}/.launchers/linux/build_update_package.sh ${WORKSPACE} ${BASELINE_BLD_DIR} ${PREVIOUS_BUILD} ${CAS_TARGET_HW} ${PREVIOUS_BANNER}
    RET_CODE=$?
else
    for UPC_DIR in "${UPC_DIRS[@]}"; do
        header2 "UPDATE PACKAGE FOR: ${UPC_DIR}"
        echo "bash ${WORKSPACE}/.launchers/linux/build_redbend_update_package.sh ${WORKSPACE} ${RELEASE_ID} ${UPC_DIR} ${CAS_TARGET_HW}"
        bash ${WORKSPACE}/.launchers/linux/build_redbend_update_package.sh ${WORKSPACE} ${RELEASE_ID} ${UPC_DIR} ${CAS_TARGET_HW}
        RET_CODE=$?
    done
fi

#if [[ "${EXTENDED}" == "true" ]]; then
#    header1 "UPLOAD ISO PACKAGE ON REDBEND SERVER"

#    ISO_PACKAGE="redbend_up_test.iso"
#    UPD_FILE="${UP_BANNER_DIR}/${ISO_PACKAGE}"
#    UPD_FILE_RECOVERY="${UP_FULL_RECOVERY}/${ISO_PACKAGE}"
#    UPD_FILE_SSU="${UP_FULL_SSU}/$ISO_PACKAGE"
#    UPD_FILE_RECOVERY_DIFF="${UP_DIFF_RECOVERY}/${ISO_PACKAGE}"
#    UPD_FILE_SSU_DIFF="${UP_DIFF_SSU}/${ISO_PACKAGE}"
#    UPC_RB_FILES=("${UPD_FILE}" "${UPD_FILE_RECOVERY}" "${UPD_FILE_SSU}" "${UPD_FILE_RECOVERY_DIFF}" "${UPD_FILE_SSU_DIFF}")

#    RB_FILE=("BANNER" "RECOVERY" "SSU" "RECOVERY_DIFF" "SSU_DIFF")
#    RB_TYPE=0
#    for RB_DIR in "${UPC_RB_FILES[@]}"; do
#        if [[ -e "${RB_DIR}" ]] ; then
#            echo "python3 ${WORKSPACE}/.launchers/linux/redbend/rb_upload_package.py ${BASELINE_NAME}_${RB_FILE[$RB_TYPE]} ${RB_DIR}"
#            python3 ${WORKSPACE}/.launchers/linux/redbend/rb_upload_package.py ${BASELINE_NAME}_${RB_FILE[$RB_TYPE]} ${RB_DIR}
#            RET_CODE=$((${RET_CODE} + $?))
#            ((RB_TYPE++))
#        else
#            echo "ERROR: ${RB_DIR} missing into package folder."
#        fi
#    done
#fi

header1 "COPY DELTA IMAGES"
if [ -d "${WORKSPACE}/UPC" ]; then
    echo "rsync -av --no-o --no-g --delete ${WORKSPACE}/UPC ${PREVIOUS_BUILD_DIR}"
    rsync -av --no-o --no-g --delete "${WORKSPACE}/UPC" "${PREVIOUS_BUILD_DIR}"
elif [ -d "${UP_BANNER_DIR}" ]; then
    for DIR in "${UPC_DIRS[@]}"; do
        [ -d "${DIR}" ] && rsync -av --no-o --no-g --delete "${DIR}" "${PREVIOUS_BUILD_DIR}"
    done
else
    echo "ERROR: No contents are available, check ${WORKSPACE}" | tee "${PREVIOUS_BUILD_DIR}/ERROR.txt"
fi

echo "END: $(basename $0) [${RET_CODE}]: $(date)"
exit ${RET_CODE}
