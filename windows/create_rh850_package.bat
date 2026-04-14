REM  ******************************************************************************
REM  *
REM  * (c) 2016 - 2025 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *           create_rh850_package.bat
REM  *
REM  * Description:
REM  *
REM  *  requires the following env. variables:
REM  *      SYNERGY_PROJECT, synergy project name where code exist
REM  *      WORKSPACE, where execution is running or will be placing any temp files
REM  *      RELEASE,
REM  *      BASELINE_NAME, name of the baseline after which the package will be named
REM  *      SAVE_PACKAGE_TO, target directory where the package will be stored
REM  *
REM  ******************************************************************************

SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639

D:
SET METRICS_LOG=%WORKSPACE%\Metrics.log
FOR /F "DELIMS=/ TOKENS=1,2" %%i IN ("%RELEASE%") DO (SET RELEASE=%%i)
REM TRAILING SLASH IS DUE TO ROBOCOPY
SET STAGE_BLD_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\builds\%HOSTNAME%\%JOB_NAME%
SET STAGE_DOC_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\documents\%RELEASE%\%BASELINE_NAME%\
SET BUILD_CONFIGURATION=Z:\Project Documents\Quality Assurance\KPI\TP_TVIP_vuc_build_config_set.csv
SET BUILD_FILE=%BASELINE_NAME%.7z

ECHO ===============================================
ECHO BASELINE_NAME       = %BASELINE_NAME%
ECHO BUILD_CONFIGURATION = %BUILD_CONFIGURATION%
ECHO BUILD_FILE          = %BUILD_FILE%
ECHO METRICS_LOG         = %METRICS_LOG%
ECHO RELEASE_ID          = %RELEASE_ID%
ECHO RELEASE_ID          = %RELEASE_ID%
ECHO SAVE_PACKAGE_TO     = %SAVE_PACKAGE_TO%
ECHO STAGE_BLD_DIR       = %STAGE_BLD_DIR%
ECHO STAGE_DOC_DIR       = %STAGE_DOC_DIR%
ECHO SUFFIX              = %SUFFIX%
ECHO WORKSPACE           = %WORKSPACE%
ECHO ===============================================

cd %WORKSPACE%
IF NOT EXIST "%BASELINE_NAME%\Boot_Example\Example" MKDIR "%BASELINE_NAME%\Boot_Example\Example"

ECHO **********************************
ECHO         CREATE .7z FILE
ECHO **********************************
 XCOPY "%WORKSPACE%\%SYNERGY_PROJECT%\User_Config\Boot_Example\Example\target" "%WORKSPACE%\%BASELINE_NAME%\Boot_Example\Example\target" /i /s /r /y
 XCOPY "%WORKSPACE%\%SYNERGY_PROJECT%\target" "%WORKSPACE%\%BASELINE_NAME%\target" /i /s /r /y
 COPY /Y "%WORKSPACE%\%SYNERGY_PROJECT%\build_RH850.config" "%WORKSPACE%\%BASELINE_NAME%\%BASELINE_NAME%_build_RH850.config"
 COPY /Y "%WORKSPACE%\%SYNERGY_PROJECT%\RH850_BSP_Image.s19" "%WORKSPACE%\%BASELINE_NAME%\%BASELINE_NAME%.s19"
 COPY /Y "%BUILD_CONFIGURATION%" "%WORKSPACE%\%BASELINE_NAME%"
 "C:\Program Files\7-Zip\7z.exe" a -r "%BUILD_FILE%" "%WORKSPACE%\%BASELINE_NAME%"

ECHO **********************************
ECHO         Stage Binaries
ECHO **********************************
IF NOT EXIST "%STAGE_BLD_DIR%" MKDIR "%STAGE_BLD_DIR%"
ROBOCOPY "%WORKSPACE%\%BASELINE_NAME%" "%STAGE_BLD_DIR%" /MIR /NP

ECHO ***********************************
ECHO          COPY TO SHAREPOINT
ECHO ***********************************
IF DEFINED SAVE_PACKAGE_TO (
    ECHO SKIPPING THIS UNTIL NEW SHAREPOINT WRITING IS SOLVED
    :: IF NOT EXIST "%SAVE_PACKAGE_TO%\%BASELINE_NAME%" MKDIR "%SAVE_PACKAGE_TO%\%BASELINE_NAME%"
    :: IF EXIST "%SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE%" DEL "%SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BASELINE_NAME%.7z"
    :: XCOPY "%BUILD_FILE%" "%SAVE_PACKAGE_TO%\%BASELINE_NAME%" /y
) ELSE (
    ECHO "SAVE_PACKAGE_TO variable not defined, not copying to SP"
)

ECHO ***********************************
ECHO         COPY TO STAGE_DOC_DIR
ECHO ***********************************
IF NOT EXIST "%STAGE_DOC_DIR%" MKDIR "%STAGE_DOC_DIR%"
XCOPY "%BUILD_FILE%" "%STAGE_DOC_DIR%" /y