ECHO OFF
REM  ******************************************************************************
REM  *
REM  * (c) 2016 - 2025 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *           create_package.bat
REM  *
REM  * Description:
REM  *
REM  ******************************************************************************

SET WORKSPACE=%1
SET RELEASE_ID=%2
SET BASELINE_NAME=%3
SET CI_JOB=%4
SET SAVE_PACKAGE_TO=%5
SET SUFFIX=%6

SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639
SET TELEMATICS_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM

D:
SET METRICS_LOG=%WORKSPACE%\Metrics.log
FOR /F "DELIMS=/ TOKENS=1,2" %%i IN ("%RELEASE_ID%") DO (SET RELEASE_ID=%%i)
REM TRAILING SLASH IS DUE TO ROBOCOPY
SET STAGE_BLD_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\builds\%HOSTNAME%\%JOB_NAME%
SET STAGE_DOC_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\documents\%RELEASE_ID%\%BASELINE_NAME%
SET BUILD_FILE=%BASELINE_NAME%.7z
SET TELEMATICS_TVIP_DIR=%TELEMATICS_DIR%\TEST_SW\TVIP

REM IMAGES DO HAVE DIFFERENT NAMES DEPENDING OF THE SUFFIX
IF [%SUFFIX%]==[] (SET IMAGE_NAME=VuC_full_image.s19) ELSE (SET IMAGE_NAME=RH850_BSP_Image.s19)

ECHO ===============================================
ECHO BASELINE_NAME       = %BASELINE_NAME%
ECHO BUILD_FILE          = %BUILD_FILE%
ECHO IMAGE_NAME          = %IMAGE_NAME%
ECHO METRICS_LOG         = %METRICS_LOG%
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
XCOPY "%WORKSPACE%\Vehicle_Micro\User_Config\Boot_Example\Example\target" "%WORKSPACE%\%BASELINE_NAME%\Boot_Example\Example\target" /i /s /r /y
XCOPY "%WORKSPACE%\Vehicle_Micro\target" "%WORKSPACE%\%BASELINE_NAME%\target" /i /s /r /y
COPY /Y "%WORKSPACE%\Vehicle_Micro\build%SUFFIX%.config" "%WORKSPACE%\%BASELINE_NAME%\%BASELINE_NAME%_build%SUFFIX%.config"
COPY /Y "%WORKSPACE%\Vehicle_Micro\%IMAGE_NAME%" "%WORKSPACE%\%BASELINE_NAME%\%BASELINE_NAME%.s19"
"C:\Program Files\7-Zip\7z.exe" a -r "%BUILD_FILE%" "%WORKSPACE%\%BASELINE_NAME%"

ECHO **********************************
ECHO         Stage Binaries
ECHO **********************************
IF NOT EXIST "%STAGE_BLD_DIR%" MKDIR "%STAGE_BLD_DIR%"
ROBOCOPY "%WORKSPACE%\%BASELINE_NAME%" "%STAGE_BLD_DIR%" /MIR /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0

IF "%CI_JOB%" == "true" (
    ECHO ***********************************
    ECHO         COPY TO STAGE_DOC_DIR
    ECHO ***********************************
    IF NOT EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME% MKDIR %SAVE_PACKAGE_TO%\%BASELINE_NAME%
    IF EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE% DEL %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE%
    ROBOCOPY %WORKSPACE% %SAVE_PACKAGE_TO%\%BASELINE_NAME% %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0
) ELSE (
    ECHO ***********************************
    ECHO          COPY TO SHAREPOINT
    ECHO ***********************************
    REM 2> nul  Hides the The local device name is already in use
    ECHO.
    ECHO SKIPPING THIS UNTIL NEW SHAREPOINT WRITING IS SOLVED
    ECHO.
    REM IF NOT EXIST Z:\ (net use Z: "https://cws3.conti.de/content/11000788/" 2> nul)
    REM IF NOT EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME% MKDIR %SAVE_PACKAGE_TO%\%BASELINE_NAME%
    REM IF EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE% DEL %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE%
    REM ROBOCOPY %WORKSPACE% %SAVE_PACKAGE_TO%\%BASELINE_NAME% %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0

    ECHO ***********************************
    ECHO COPY IMAGES TO TELEMATICS PLATFORM
    ECHO ***********************************
    ROBOCOPY %WORKSPACE% %TELEMATICS_TVIP_DIR%\%BASELINE_NAME% %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0

    ECHO ***********************************
    ECHO         COPY TO STAGE_DOC_DIR
    ECHO ***********************************
    IF NOT EXIST "%STAGE_DOC_DIR%" MKDIR "%STAGE_DOC_DIR%"
    ROBOCOPY "%WORKSPACE%" "%STAGE_DOC_DIR%" %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0
)
