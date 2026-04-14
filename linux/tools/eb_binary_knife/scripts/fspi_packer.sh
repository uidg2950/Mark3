#!/bin/bash
# *****************************************************************************
# *
# * (c) 2021-2022 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     fspi_packer.sh
# *
# * Description: Script that creates the binary imx-fspi-header.bin
# * used for the stitching.
# *
# *****************************************************************************

# $1 is the binary file fspi_header, this file is taken from imx
fspi_header="${1}"
mv flash.bin qspi-flash
awk '{s="00000000"$1;l=length(s);if(!((NR-1)%4))printf "%08x ",(NR-1)*4;for(i=7;i>0;i-=2)
     printf " %s",substr(s,l-i,2);if(!(NR%4))printf "\n";}' "${fspi_header}" > qspi-tmp
xxd -r qspi-tmp qspi-header
if [ $# -eq 2 ] && [ "$2" -eq 0 ]; then
    dd if=qspi-header of=qspi-header.off bs=1k seek=0
else
    dd if=qspi-header of=qspi-header.off bs=1k seek=1
fi
dd if=qspi-flash of=qspi-flash.off bs=1k seek=4
dd if=qspi-header.off of=qspi-flash.off conv=notrunc
mv qspi-flash.off flash.bin
cp qspi-header.off imx-fspi-header.bin
rm qspi-tmp qspi-header* qspi-flash*
echo "F(Q)SPI IMAGE PACKED"

