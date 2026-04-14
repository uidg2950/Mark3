#!/bin/bash
# *****************************************************************************
# *
# *  (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: UPC_sign.sh
# *
# *
# *  Description: Sign with SHA256 and MD5 update packages for testing.
# *
# *******************************************************************************

UPC_path=${1}       #  */otp-x.y.z.w-devel/update_package/UPC/gen_2.y_to_2.yU
output_path=${2}    #  */otp-x.y.z.w-devel/update_package/UPC/gen_2.y_to_2.yU-signed

#Generate keys
PRIVATE_KEY="private.pem"
PUBLIC_KEY="public.pem"

openssl genrsa -out ${PRIVATE_KEY} 1024
openssl rsa -in ${PRIVATE_KEY} -outform PEM -pubout -out ${PUBLIC_KEY}

mkdir -vp ${output_path}/{diff,delta}/{SHA256,MD5}/{Individuall_sign,Overall}
mkdir -vp ${output_path}/No_signed

package_array=("diff" "delta")
#Find directories to copy update package in
for package in "${package_array[@]}"; do
    for directory in $(find ${output_path}/${package} -type d -empty); do
        #Get encrypt_type  SHA256 or MD5
        encrypt_type=$(basename $(dirname ${directory}))
        #Copying update packages and sign
        cp -f ${UPC_path}/*e_${package}_2* ${directory}
        if [[ ${directory} = *${encrypt_type}*Overall* ]]
            then
            echo "signing with "${encrypt_type}" at "${directory}
            openssl dgst -${encrypt_type} -sign ${PRIVATE_KEY} -out ${directory}/update_package_${package}_2K.sig ${directory}/update_package_${package}_2K.zip
        elif [[ ${directory} = *${encrypt_type}*Individuall* ]]
            then
            unzip -o ${directory}/update_package_${package}_2K.zip -d ${directory} && rm ${directory}/update_package_${package}_2K.zip

            for file in $(find ${directory} -regex '.*\..*'"${package}" -type f); do #finds .diff and .ubifs_delta
                echo "signing with "${encrypt_type}" at "${directory}
                openssl dgst -${encrypt_type} -sign ${PRIVATE_KEY} -out ${file%\.${package}}.sig ${file}
            done

            cp ${directory}/update_package_descriptor.xml ${output_path}/
            zip -jrm ${directory}/update_package_${package}_2K.zip ${directory}/*
            openssl dgst -${encrypt_type} -sign ${PRIVATE_KEY} -out ${directory}/update_package_${package}_2K.sig ${directory}/update_package_${package}_2K.zip
        fi
    done
    cp -f ${UPC_path}/*e_${package}_2* ${output_path}/No_signed
done
mv ${PRIVATE_KEY} ${PUBLIC_KEY} ${output_path}
