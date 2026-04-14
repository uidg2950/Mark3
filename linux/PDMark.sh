#!/bin/bash
WORK_AREA=`dirname $0`
LOGFILE="`dirname $0`/`basename $0 | cut -d. -f1`.log"
echo "LOGGING to ${LOGFILE}"
exec > >(tee $LOGFILE);

# Quick Menu
if [ -z "$1" ];then
        echo "[ subaru-era | ford | toyota / project base / otp generic base ]"
        exit
fi
echo
echo "@@@@@@@@@@ Build Description @@@@@@@@@@"
echo
echo "Build description: "
echo
echo "Project: $1"
echo "Project Base: "$1"-$2"
echo "OTP Generic Base: otp-$3"
#echo "New Release: "$1"-$4"
echo
echo
echo "@@@@@@@@@@ Build Area Creation @@@@@@@@@@"

echo "Moving to: ${WORK_AREA}"
cd ${WORK_AREA}

echo "New Repository for $1 will be created "
echo "repo init -u buic-scm:p1/project/$1/manifest -b "$1"-$2" -g all
repo init -u buic-scm:p1/project/$1/manifest -b "$1"-"$2" -g all
echo
#
# Configuration of platform version.
# This instruction modifies the platform manifest revision on the default.xml file.
sed -i s/otp-.*$/otp-$3\"\>/g .repo/manifests/default.xml
#
#
echo "@@@@@@@@@@@ Firs repo sync @@@@@@@@@@"
export PATH=$PATH:/usr/bin:/sbin
repo sync
echo
echo "@@@@@@@@@@@ Second repo sync @@@@@@@@@@"
export PATH=$PATH:/usr/bin:/sbin
repo sync
echo
echo "@@@@@@@@@@ Build Execution @@@@@@@@@@"
#make target for specific project
export PATH=$PATH:/usr/bin:/sbin
echo "make CAS_TARGET_HW=$1 V=1"
make CAS_TARGET_HW=$1 V=1

#make conti-fs
echo "make conti-fs V=1"
export PATH=$PATH:/usr/bin:/sbin
make conti-fs V=1

#make conti-boot
export PATH=$PATH:/usr/bin:/sbin
echo "make conti-boot V=1"
make conti-boot V=1

#make image
export PATH=$PATH:/usr/bin:/sbin
echo "make image V=1"
make image V=1

