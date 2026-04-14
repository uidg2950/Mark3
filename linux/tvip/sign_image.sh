#!/bin/bash
# shellcheck disable=SC1073
# shellcheck source=/dev/null
# *****************************************************************************
# *
# *  (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: sign_image.sh
# *
# *  Description: This script is designed to create signed binaries,
# *  if there is no A35 version specified in the parameters, the script will
# *  take as base the last successfully created baseline.
# *
# *  Prerequisites:
# *  1. telematics-cm workspace
# *
# *****************************************************************************
SCRIPT_NAME=$(basename "${0}")
# ----------------------------------------------------------- #
echo "START: ${SCRIPT_NAME} $(date)"

# COMMAND LINE PARAMETERS
export WORKSPACE=${1} #Ex: /u01/app/jenkins/workspace/Telematics/TVIP/TVIP_VUC_RELEASE
export BASELINE_NAME=${2}  #Ex: TVIP_IMXEB_XL_V03.0.0.1
export RELEASE_ID=${3} #Ex: tvip_tresos
export A35_VERSION=${4} #Ex: otp-imx8-3.2.8.19.1 or - for use previous baseline
# COMMAND LINE PARAMETERS ONLY FOR CI JOBS
export GERRIT_CHANGE_NUMBER=${5} #Ex: 182801 Only for CI jobs
export GERRIT_PATCHSET_NUMBER=${6} #Ex: 4 Only for CI jobs
export JOB_BASE_NAME=${7} #Ex: XL_CI if is trigger by CI jobs
export CAS_TARGET_HW=${8} #Ex: imx8-xl-gm for finding previous baseline
export BASE_VERSION=${9} #Ex: sa515m-le-2-1-3.y for finding previous baseline

echo "Import external libraries"
source "${WORKSPACE}/.launchers/linux/base.lib"
source "${WORKSPACE}/.launchers/linux/tvip/base.lib"
source "${WORKSPACE}/.launchers/linux/common.lib"

#Variables
if [[ "$JOB_BASE_NAME" == "XL_CI" ]];then
    PROJECT='otp'
    CI_FOLDER='ZUD6265G'
    RELEASE_REMOTE="buic-scm:p1/project/${PROJECT}/release-${CAS_TARGET_HW}-lfs"
    if [[ "$A35_VERSION" == "-" ]];then
        echo "GET THE LAST SUCCESSFUL A35_VERSION"
        A35_VERSION=$(get_latest_remote_baseline "${CAS_TARGET_HW}" "${PROJECT}" "${BASE_VERSION}" "${RELEASE_REMOTE}")
        echo "Previous baseline:  ${A35_VERSION}"
    fi
    sharedrive_ci="/u01/app/jenkins/builds/${CI_FOLDER}/${JOB_BASE_NAME}/${GERRIT_CHANGE_NUMBER}/${GERRIT_PATCHSET_NUMBER}/${BASELINE_NAME}"
else
    sharedrive_documents="/u01/app/jenkins/documents/${RELEASE_ID}/${BASELINE_NAME}"
    if [ -d "${sharedrive_documents}" ]
    then
        echo "Directory ${sharedrive_documents} exists"
    else
        echo "Error: Directory ${sharedrive_documents} does not exist."
        exit 1
    fi
    sharedrive_releases="/u01/app/jenkins/releases/TVIP/${RELEASE_ID}/${BASELINE_NAME}"
    if [ -d "${sharedrive_releases}" ]
    then
        echo "Directory ${sharedrive_releases} exists"
    else
        echo "Error: Directory ${sharedrive_releases} does not exists."
        exit 1
    fi
fi
image_name="uuu-flash-spinor-emmc.zip"

header2 "Creating folder to initiate IMX8 repo"
echo "> pushd ${WORKSPACE}"
pushd "${WORKSPACE}" || { echo "Error: Path not found"; exit 1; }
    if [ -d "Temp_workspace" ]
    then
        echo "Temp_workspace already exist, cleaning area"
        rm -rf "Temp_workspace"
        RET_CODE=$?
        if [ $RET_CODE -ne 0 ]; then
            echo "DEBUG: Unable to remove Temp_workspace."
            exit 1
        fi
    fi
    echo "> mkdir Temp_workspace"
    mkdir "Temp_workspace"
    RET_CODE=$((RET_CODE + $?))
    if [ $RET_CODE -ne 0 ]; then
        echo "DEBUG: Could't create the Temp_ workspace directory"
        exit 1
    fi

    header2 "Initiating Repo"
    pushd "Temp_workspace" || { echo "Error: Path not found"; exit 1; }
        echo "> repo init -u buic-scm:p1/project/otp/manifest -b ${A35_VERSION} -g all --quiet --repo-branch=stable-conti --repo-url=buic-scm:IIC_SW_Tools/git-repo --no-repo-verify"
        repo init -u buic-scm:p1/project/otp/manifest -b "${A35_VERSION}" -g all --quiet --repo-branch=stable-conti \
        --repo-url=buic-scm:IIC_SW_Tools/git-repo --no-repo-verify || { echo "Error: repo init failed"; exit 1; }
        echo "> repo sync  --force-sync --force-broken --quiet"
        repo sync  --force-sync --force-broken --quiet || { echo "Error: repo sync failed"; exit 1; }

        # FETCH M4TcpGm.bin
        if [[ "$JOB_BASE_NAME" == "XL_CI" ]];then
            header2 "FETCH M4 BINARY FROM DIDT6639"
            M4_BINARY_FILE="${WORKSPACE}/Temp_workspace/package/nxp/imx-m4-demos/M4TcpGm_DXL.bin"
            if [ -e "${sharedrive_ci}/${BASELINE_NAME}.7z" ]; then
                cp -v "${sharedrive_ci}/${BASELINE_NAME}.7z" "${WORKSPACE}/Temp_workspace"; RET_CODE=$?
                if [ $RET_CODE -ne 0 ]; then
                    echo "DEBUG: TVIP CI binaries couldn't be downloaded from [${sharedrive_ci}]."
                    exit 1
                else
                    p7zip -d "${BASELINE_NAME}.7z" > /dev/null; RET_CODE=$?
                    if [ $RET_CODE -ne 0 ]; then
                        echo "DEBUG: Unable to unpack [${BASELINE_NAME}] binaries."
                        exit 1
                    else
                        M4_BINARY_NAME='M4TcpGm.bin'
                        M4_BINARY_PATH="${BASELINE_NAME}/TVIP/tvip_microsar/StartApplication/Appl/${M4_BINARY_NAME}"
                        cp -v -f "${M4_BINARY_PATH}" "${M4_BINARY_FILE}"; RET_CODE=$?
                        if [ $RET_CODE -ne 0 ]; then
                            echo "DEBUG: Binaries not copied [${M4_BINARY_FILE}]."
                            exit 1
                        fi
                    fi
                fi
            else
                echo "Could't found the 7zip file"
                exit 1
            fi
        else
            header2 "Checkout ${BASELINE_NAME} to use M4.bin on imx-m4-demos"
            echo "> pushd package/nxp/imx-m4-demos"
            pushd "package/nxp/imx-m4-demos" || { echo "Error: Path not found"; exit 1; }
                echo "> git checkout refs/tags/${BASELINE_NAME}"
                git checkout "${BASELINE_NAME}"; RET_CODE=$?
                if [ $RET_CODE -ne 0 ]; then
                    echo "DEBUG: Tag ${BASELINE_NAME} has not been found."
                    exit 1
                fi
            popd
        fi
        #Sign Image
        header2 "Signing image"
        echo "> make M=1 bootstrap"
        make M=1 bootstrap || { echo "Error: make M=1 bootstrap failed"; exit 1; }
        if [[ "$RELEASE_ID" == "tvip_tresos" ]];then
            echo "> make imx-firmware M4_VARIANT=tresos"
            make imx-firmware M4_VARIANT=tresos || { echo "make imx-firmware M4_VARIANT=tresos failed"; exit 1; }
        else
            echo "> make imx-firmware"
            make imx-firmware || { echo "make imx-firmware failed"; exit 1; }
        fi
        echo "> make imx-mkimage"
        make imx-mkimage || { echo "make imx-mkimage failed"; exit 1; }
        #prepare linux (needed by external kernel modules)
        echo "> make linux--headers"
        make linux--headers || { echo "make linux--headers failed"; exit 1; }
        echo "> make cryptodev-linux--initramfs"
        make cryptodev-linux--initramfs || { echo "make cryptodev-linux--initramfs failed"; exit 1; }
        #create initramfs
        echo "> make conti-dm-verity"
        make conti-dm-verity || { echo "make conti-dm-verity failed"; exit 1; }
        #include RSA public key inside kernel image
        echo "> make linux"
        make linux || { echo "make linux failed"; exit 1; }
        echo "> make cryptodev-linux"
        make cryptodev-linux || { echo "make cryptodev-linux failed"; exit 1; }
        echo "> make image"
        make image || { echo "make image failed"; exit 1; }

        if [[ "$RELEASE_ID" == "tvip_tresos" ]];then
            image_name="${A35_VERSION}_eb_signed.tar.gz"
        else
            image_name="${A35_VERSION}_xl_signed.tar.gz"
        fi
        echo "> tar -czf ${image_name} release/images"
        tar -czf "${image_name}" "release/images"
        RET_CODE=$((RET_CODE + $?))
        if [ $RET_CODE -ne 0 ]; then
            echo "DEBUG: Tar archive has not been created, compression fails."
            exit 1
        fi
        header2 "Copying image to Sharedrive"
        if [[ "$JOB_BASE_NAME" == "XL_CI" ]];then
            if [ -d "${sharedrive_ci}/${A35_VERSION}" ]
            then
                echo "Path ${sharedrive_ci}/${A35_VERSION} alredy exist"
            else
                echo "> mkdir ${sharedrive_ci}/${A35_VERSION}"
                mkdir "${sharedrive_ci}/${A35_VERSION}"
                RET_CODE=$((RET_CODE + $?))
                if [ $RET_CODE -ne 0 ]; then
                    echo "DEBUG: Unable to create the directory."
                    exit 1
                fi
            fi
            echo "> cp -vf ${WORKSPACE}/Temp_workspace/release/images/devel/4K/uuu-flash-spinor-emmc.zip ${sharedrive_ci}/${A35_VERSION}"
            cp -vf "${WORKSPACE}/Temp_workspace/release/images/devel/4K/uuu-flash-spinor-emmc.zip" "${sharedrive_ci}/${A35_VERSION}"
            RET_CODE=$((RET_CODE + $?))
            if [ $RET_CODE -ne 0 ]; then
                echo "DEBUG: Unable to copy the file."
                exit 1
            fi
            echo "> cp -vf ${WORKSPACE}/Temp_workspace/release/images/devel/4K/uuu-flash-octal-spinor-emmc.zip ${sharedrive_ci}/${A35_VERSION}"
            cp -vf "${WORKSPACE}/Temp_workspace/release/images/devel/4K/uuu-flash-octal-spinor-emmc.zip" "${sharedrive_ci}/${A35_VERSION}"
            RET_CODE=$((RET_CODE + $?))
            if [ $RET_CODE -ne 0 ]; then
                echo "DEBUG: Unable to copy the file."
                exit 1
            fi
            echo "> cp -vf ${WORKSPACE}/Temp_workspace/release/images/devel/4K/tp-pers-install.tar.gz ${sharedrive_ci}/${A35_VERSION}"
            cp -vf "${WORKSPACE}/Temp_workspace/release/images/devel/4K/tp-pers-install.tar.gz" "${sharedrive_ci}/${A35_VERSION}"
            RET_CODE=$((RET_CODE + $?))
            if [ $RET_CODE -ne 0 ]; then
                echo "DEBUG: Unable to copy the file."
                exit 1
            fi
        else
            echo "> mkdir ${sharedrive_documents}/${A35_VERSION}"
            mkdir "${sharedrive_documents}/${A35_VERSION}"
            RET_CODE=$((RET_CODE + $?))
            if [ $RET_CODE -ne 0 ]; then
                echo "DEBUG: Unable to create the directory."
                exit 1
            fi
            echo "> mkdir ${sharedrive_releases}/${A35_VERSION}"
            mkdir "${sharedrive_releases}/${A35_VERSION}"
            RET_CODE=$((RET_CODE + $?))
            if [ $RET_CODE -ne 0 ]; then
                echo "DEBUG: Unable to create the directory."
                exit 1
            fi
            echo "> cp -v ${image_name} ${sharedrive_documents}/${A35_VERSION}"
            cp -v "${image_name}" "${sharedrive_documents}/${A35_VERSION}"
            RET_CODE=$((RET_CODE + $?))
            if [ $RET_CODE -ne 0 ]; then
                echo "DEBUG: Unable to copy the file."
                exit 1
            fi
            echo "> cp -v ${image_name} ${sharedrive_releases}/${A35_VERSION}"
            cp -v "${image_name}" "${sharedrive_releases}/${A35_VERSION}"
            RET_CODE=$((RET_CODE + $?))
            if [ $RET_CODE -ne 0 ]; then
                echo "DEBUG: Unable to copy the file."
                exit 1
            fi
        fi

    popd
    header2 "Cleaning workspace"
    echo "> rm -rf Temp_workspace"
    rm -rf "Temp_workspace"
    RET_CODE=$((RET_CODE + $?))
    if [ $RET_CODE -ne 0 ]; then
        echo "DEBUG: Unable to remove Temp_workspace."
        exit 1
    fi
popd
echo "END: ${SCRIPT_NAME} [${RET_CODE}]: $(date)"
# ----------------------------------------------------------- #