#!/bin/bash
# ******************************************************************************
# *
# *   (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: create-pdproj.sh
# *
# *   Description:
# *   This script will create all the repositories required for a new project (PD Project).
# *   Manifest, Main and Release folder will be created based on the existing rules  with 
# *   the basic description in each case.
# *   Initial Manifest & Main config are covered based on the chipset to be used.
# *		
# *
# *   Revision History:
# *
# *   CR#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    -----------------------------------
# *          Julian Garcia    28/04/2016    Init version
# *	     Julian Garcia    06/05/2016    Adding Initial Manifest & Overrides Fn.
# * 	     Julian Garcia    07/05/2016    Initial Commit for $PD_PROJECT Manifest
# *          Julian Garcia    09/05/2016    Adding Initial "Main" Config Fn.
# *          Julian Garcia    11/05/2016    Initial Commit for $PD_PROJECT Main.
# *          Julian Garcia    17/05/2016    Main Configuration based on Chipset Baseline.
# *          Julian Garcia    24/05/2016    Improvements on INIT_MAIN Fn.
# *          Julian Garcia    31/05/2016    Removing some unnecessary "echo"
# *         
# ******************************************************************************

#***************	Variables
PD_PROJECT=$1
DEV_LINE=$2
BASELINE=$3
CHIPSET=`echo $BASELINE | cut -d- -f2`

#*************** Functions

DEFAULT ()
{
echo '<?xml version="1.0" encoding="UTF-8"?>
   <manifest>
       <remote name="origin"
               fetch="buic-scm:"
               review="buic-scm.auto.automotive-wan.com"/>

       <default revision="master"
                remote="origin"/>

       <project path="platform/manifest"
                name="p1/project/otp/manifest"
                revision="'$BASELINE'">
          <linkfile src="default.xml" dest=".repo/local_manifests/10-platform.xml"/>
       </project>

       <project path=".repo/project-manifest"
                name="p1/project/'$PD_PROJECT'/manifest"
                revision="'$PD_PROJECT'-'$DEV_LINE'">
          <linkfile src="platform-overrides.xml" dest=".repo/local_manifests/90-platform-overrides.xml"/>
       </project>

   </manifest>'
}

OVERRIDES ()
{

echo '<?xml version="1.0" encoding="UTF-8"?>
    <manifest>
        <remove-project name="p1/project/otp/main"/>

        <project path="project"
                 name="p1/project/'$PD_PROJECT'/main"/>

    </manifest>'
}

INIT_MANIFEST ()
{
cd manifest
git add .
git commit -m "Initial manifests files for ${PD_PROJECT} Project"
git push origin HEAD:refs/heads/$PD_PROJECT-$DEV_LINE
cd ..
}

INIT_MAIN ()
{
cd main
mkdir $PD_PROJECT
cp -rL $CHIPSET/* $PD_PROJECT
shopt -s extglob
`rm -rf !($PD_PROJECT)`

sed -i 's/CAS_TARGET_HW='$CHIPSET'/CAS_TARGET_HW='$PD_PROJECT'/g;s/TVN/""/g;s/CAS_PROJECT='$CHIPSET'/CAS_PROJECT='$PD_PROJECT'/g' $PD_PROJECT/config/board
sed -i 's/.repo\/manifests/platform\/manifest/g' $PD_PROJECT/config/package

git add -A
git commit -m "Initial configuration for ${PD_PROJECT} Project"
git push buic-scm:p1/project/${PD_PROJECT}/main HEAD:refs/heads/master
}

REPS=( "manifest" "main" "release" )
DESC=( "Repository for $PD_PROJECT Manifest" "Main files for $PD_PROJECT" "$PD_PROJECT SW Releases" )
LIST=${#REPS[@]}

#***************	Quick Menu

if [ -z "$PD_PROJECT" ];then
        echo "[ <PROJECT_NAME> <DEV_LINE> <BASELINE> ]"
        exit
fi

#***************	Creation of Repositories

echo "#***************	Creating repositories for '$PD_PROJECT' Project in Gerrit "
for (( i=0;i<$LIST;i++ )); do
        echo "Creating ${REPS[${i}]} repository for $PD_PROJECT Project..."
        ssh  buic-scm "gerrit create-project --name \"p1/project/$PD_PROJECT/${REPS[${i}]}\" --description \"${DESC[${i}]}\" --parent \"Conti Projects\""
done

#***************	Overview of Projects
echo 
echo "	Repositories ( Description)"
echo "	-------------"
for (( i=0;i<$LIST;i++ )); do
        echo  -e "      p1/project/$PD_PROJECT/${REPS[${i}]} ( ${DESC[${i}]} )"
done
echo

#***************	Initial Manifest & Overrides
echo "#***************  Initialization of Manifest & Overrides files "
git clone buic-scm:p1/project/$PD_PROJECT/manifest

DEFAULT $PD_PROJECT $DEV_LINE $BASELINE > manifest/default.xml
OVERRIDES $PD_PROJECT > manifest/platform-overrides.xml
echo

#***************  Initial commit for Manifest
echo '#***************  Initial commit for '$PD_PROJECT' Manifest '
INIT_MANIFEST
echo

#***************	Initialization of Main Folder

echo "#***************  Initialization of Main files for $PD_PROJECT Project"
git clone buic-scm:p1/project/otp/main
echo

echo '#***************  Initial commit for Main '$PD_PROJECT' folder '
INIT_MAIN
