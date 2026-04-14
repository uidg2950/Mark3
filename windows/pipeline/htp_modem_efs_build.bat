 ECHO OFF
 REM  *************************************************************************
 REM  *
 REM  * (c) 2016 - 2025 Continental Automotive Systems, Inc., all rights reserved
 REM  *
 REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETA
 REM  * Any reproduction of this material without written consent from
 REM  * Continental Automotive Systems, Inc. is strictly forbidden.
 REM  *
 REM  * Filename:
 REM  *             htp_modem_efs_build.bat
 REM  *
 REM  * Description:
 REM  *
 REM  * Revision History:
 REM  *
 REM  * CR#    Author           Date          Description of Change(s)
 REM  * -----  -------------    ----------    ---------------------------------
 REM  *        A.Quintero       03/10/2016    init version
 REM  *        D.Delgado        03/30/2016    pull EFS from gerrit
 REM COMMAND LINE ARGUMENTS
 SET RELEASE_ID=%1
 SET STAGING_DIR=%2
 SET GERRIT_REFSPEC=%3
 SET GERRIT_CHANGE_NUMBER=%4
 SET GERRIT_PATCHSET_NUMBER=%5

 SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639

 REM PARSE THE BUILD

 SET STAGE_BLD_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\builds\DSU\%JOB_NAME%\%GERRIT_CHANGE_NUMBER%\%GERRIT_PATCHSET_NUMBER%
 SET STAGE_BLD_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\builds\DSU\%JOB_NAME%\%GERRIT_CHANGE_NUMBER%\%GERRIT_PATCHSET_NUMBER%
 SET TELEMATICS_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\TEST_SW\%RELEASE_ID%
 IF "%RELEASE_ID%" == "otp-1.y" (
    SET GERRIT_PROJECT=ssh://uidg4627@buic-scm-dpk.automotive-wan.com:29418/p1/package/qualcomm/qcom-mdm9x15-modem-efs
 )
 IF "%RELEASE_ID%" == "otp-mdm9x28-2.y" (
    SET GERRIT_PROJECT=ssh://uidg4627@buic-scm-dpk.automotive-wan.com:29418/p1/package/qualcomm/qcom-mdm9x28-modem-efs
 )
 SET MODEM_PROC_DIR=%WORKSPACE%\modem_proc
 SET MCFG_CFG_DIR=%MODEM_PROC_DIR%\mcfg\configs\mcfg_sw
 SET MCFG_GEN_DIR=%MODEM_PROC_DIR%\mcfg\mcfg_gen
 SET EFS_SCRIPTS_DIR=%MCFG_GEN_DIR%\scripts\data\efs_files
 rem SET MCFG_GEN_SRC_DIR=%MCFG_GEN_DIR%\src
 rem SET OTP_VERSIONS=%WORKSPACE%\otp_versions.txt


 ECHO.
 ECHO =========================================================================
 ECHO                                DETAILS
 ECHO.
 ECHO STAGE_BLD_DIR          =  %STAGE_BLD_DIR%
 ECHO BUILD_FILES_URL        =  %BUILD_FILES_URL%
 ECHO MCFG_GEN_DIR           =  %MCFG_GEN_DIR%
 ECHO MCFG_GEN_SRC_DIR       =  %MCFG_GEN_SRC_DIR%
 ECHO MODEM_PROC_DIR         =  %MODEM_PROC_DIR%
 ECHO MCFG_CFG_DIR           =  %MCFG_CFG_DIR%
 ECHO OTP_VERSIONS           =  %OTP_VERSIONS%
 ECHO RELEASE_ID             =  %RELEASE_ID%
 ECHO STAGING_DIR            =  %STAGING_DIR%
 ECHO TELEMATICS_DIR         =  %TELEMATICS_DIR%
 ECHO GERRIT_REFSPEC         =  %GERRIT_REFSPEC%
 ECHO =========================================================================
 ECHO.

 ECHO.
 ECHO -------------------------------------------------------------------------
 ECHO                          KILL ALL EXCEL PROCESSES
 ECHO -------------------------------------------------------------------------
 TASKKILL /f /im excel.exe

 ECHO.
 ECHO -------------------------------------------------------------------------
 ECHO                          DELETE PREVIOUS MCFG_GEN_DIR
 ECHO -------------------------------------------------------------------------
 IF EXIST "%MCFG_GEN_DIR%" (
    DEL /f /s /q "%MCFG_GEN_DIR%"
    RMDIR /s /q "%MCFG_GEN_DIR%"
 )

 ECHO.
 ECHO -------------------------------------------------------------------------
 ECHO                          COPY STAGING
 ECHO -------------------------------------------------------------------------
 ROBOCOPY "%STAGING_DIR%" "%WORKSPACE%" /MIR /NP /NS /NDL /XD telematics-cm

 ECHO.
 ECHO -------------------------------------------------------------------------
 ECHO                          PREPARE ENVIRONMENT
 ECHO -------------------------------------------------------------------------

 IF EXIST "%MCFG_GEN_DIR%\generic" (
    RD /s /q "%MCFG_GEN_DIR%\generic"
 )

 IF NOT "x%JOB_NAME:LEGACY=%"=="x%JOB_NAME%" (
     RD /s /q "%EFS_SCRIPTS_DIR%"
 )

 RD /s /q "%MCFG_CFG_DIR%"

 IF EXIST "%MCFG_GEN_DIR%\MCFG_SW_Items_List_Macro.xlsm" DEL /Q /S "%MCFG_GEN_DIR%\MCFG_SW_Items_List_Macro.xlsm"

 CD "%MCFG_GEN_DIR%"
 SET HOME=%USERPROFILE%
 ECHO git init
 git init
 ECHO  git config remote.origin.url %GERRIT_PROJECT%
 git config remote.origin.url %GERRIT_PROJECT%
 git -c core.askpass=true fetch origin %GERRIT_REFSPEC%
 git checkout FETCH_HEAD

 CD "%WORKSPACE%"

 SET BUILDVERSION=504
 SET BUILDROOT=%WORKSPACE%
 SET /P BUILDID=<%MODEM_PROC_DIR%\BUILD_ID

 SET COMMAND=..\build\build_mcfgs.exe
 SET COMMAND=%COMMAND% --build_id=%BUILDID%
 SET COMMAND=%COMMAND% --configs=mcfg_sw:all
 SET COMMAND=%COMMAND% --force-regenerate
 SET COMMAND=%COMMAND% --force-rebuild
 SET COMMAND=%COMMAND% --build_ver=%BUILDVERSION%
 IF NOT "x%JOB_NAME:LEGACY=%"=="x%JOB_NAME%" (
     SET COMMAND=%COMMAND% --build_root=%BUILDROOT%\
 ) ELSE (
     SET COMMAND=%COMMAND% --source-dir=.
 )

 ECHO.
 ECHO =========================================================================
 ECHO                                DETAILS
 ECHO.
 ECHO BUILDID                =  %BUILDID%
 ECHO BUILDVERSION           =  %BUILDVERSION%
 ECHO BUILDROOT              =  %BUILDROOT%
 ECHO =========================================================================

 ECHO -------------------------------------------------------------------------
 ECHO                     GENERATING SOURCE AND MBN FILES
 ECHO -------------------------------------------------------------------------
 CD %MCFG_GEN_DIR%
 ECHO %COMMAND%
 %COMMAND%

 ECHO -------------------------------------------------------------------------
 ECHO                          RESULT MBN FILES
 ECHO -------------------------------------------------------------------------
 DIR "%MCFG_CFG_DIR%" /W

 ECHO -------------------------------------------------------------------------
 ECHO                         COPYING TO STAGE_BLD_DIR
 ECHO -------------------------------------------------------------------------
 IF EXIST "%STAGE_BLD_DIR%" RD /s /q "%STAGE_BLD_DIR%"
 MKDIR "%STAGE_BLD_DIR%"
 XCOPY "%MCFG_CFG_DIR%" "%STAGE_BLD_DIR%" /S /Y
