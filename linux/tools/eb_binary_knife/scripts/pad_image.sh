#!/bin/bash
# *****************************************************************************
# *
# * (c) 2021-2022 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     pad_images.sh
# *
# * Description: Script that returns the size of the binary selected.
# *
# *****************************************************************************

# $1 expected the file that will be measured
measure_file="${1}"
if [ -f "${measure_file}" ]; then
    let size=$(wc -c "${measure_file}" | awk '{print $1}')
    let padded_size=$(((size + 7) & ~7))

        if [ ${size} != ${padded_size} ]
        then
        echo "${measure_file}" "is padded to" ${padded_size}
        objcopy -I binary -O binary --pad-to ${padded_size} "${measure_file}"
    fi
fi
