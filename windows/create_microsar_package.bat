ECHO OFF
REM  ******************************************************************************
REM  *
REM  * (c) 2019 - 2025 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *           create_microsar_package.bat
REM  *
REM  * Description:
REM  *
REM  ******************************************************************************

SET WORKSPACE=%1
SET RELEASE_ID=%2
SET BASELINE_NAME=%3
SET CI_JOB=%4
SET SAVE_PACKAGE_TO=%5
SET PROJECT_LOCAL_PATH=%6
SET MEMORY_TYPE=%7

SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639
SET TELEMATICS_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM

D:
FOR /F "DELIMS=/ TOKENS=1,2" %%i IN ("%RELEASE_ID%") DO (SET RELEASE_ID=%%i)
REM TRAILING SLASH IS DUE TO ROBOCOPY
SET STAGE_BLD_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\builds\%HOSTNAME%\%JOB_NAME%
SET STAGE_DOC_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\documents\%RELEASE_ID%\%BASELINE_NAME%
SET TELEMATICS_TVIP_DIR=%TELEMATICS_DIR%\TEST_SW\TVIP
SET PACKAGE_TOOL=C:\Program Files\7-Zip\7z.exe

IF "%MEMORY_TYPE%" == "default" (
    :: default workflow ("conti-tvip-microsar" repo located in the root of %WORKSPACE%)
    SET BUILD_FILE=%BASELINE_NAME%.7z
    SET PROJECT_SRC=%WORKSPACE%\_macronix\%BASELINE_NAME%
) ELSE (
    :: workflow for any other %MEMORY_TYPE% value ("conti-tvip-microsar" repo synced into it's own sub-folder)
    SET BUILD_FILE=%BASELINE_NAME%_%MEMORY_TYPE%.7z
    SET PROJECT_SRC=%WORKSPACE%\_%MEMORY_TYPE%\%BASELINE_NAME%
)

ECHO ===============================================
ECHO BASELINE_NAME       = %BASELINE_NAME%
ECHO BUILD_FILE          = %BUILD_FILE%
ECHO RELEASE_ID          = %RELEASE_ID%
ECHO SAVE_PACKAGE_TO     = %SAVE_PACKAGE_TO%
ECHO STAGE_BLD_DIR       = %STAGE_BLD_DIR%
ECHO STAGE_DOC_DIR       = %STAGE_DOC_DIR%
ECHO WORKSPACE           = %WORKSPACE%
ECHO PROJECT_LOCAL_PATH  = %PROJECT_LOCAL_PATH%
ECHO PROJECT_SRC         = %PROJECT_SRC%
ECHO MEMORY_TYPE         = %MEMORY_TYPE:default=default (macronix)%
ECHO CI_JOB              = %CI_JOB%
ECHO ===============================================

cd %WORKSPACE%
IF NOT EXIST "%PROJECT_SRC%\TVIP\tvip_microsar\StartApplication" MKDIR "%PROJECT_SRC%\TVIP\tvip_microsar\StartApplication"

ECHO **********************************
ECHO         CREATE .7z FILE
ECHO **********************************
XCOPY "%PROJECT_LOCAL_PATH%\TVIP\tvip_microsar\StartApplication" "%PROJECT_SRC%\TVIP\tvip_microsar\StartApplication" /i /s /r /y
"%PACKAGE_TOOL%" a -r "%BUILD_FILE%" "%PROJECT_SRC%" -x!.git

IF "%CI_JOB%" == "true" (
    ECHO ***********************************
    ECHO         COPY TO STAGE_DOC_DIR
    ECHO ***********************************
    IF NOT EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME% MKDIR %SAVE_PACKAGE_TO%\%BASELINE_NAME%
    IF EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE% DEL %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE%
    ROBOCOPY %WORKSPACE% %SAVE_PACKAGE_TO%\%BASELINE_NAME% %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0
    IF ERRORLEVEL 3 ECHO ERROR FOUND ON PACKAGE PROCESS
) ELSE (
    ECHO ***********************************
    ECHO          COPY TO SHAREPOINT
    ECHO ***********************************
    :: 2> nul  Hides the The local device name is already in use
    ECHO.
    ECHO SKIPPING THIS UNTIL NEW SHAREPOINT WRITING IS SOLVED
    ECHO.
    REM IF NOT EXIST Z:\ (net use Z: "https://cws3.conti.de/content/11000788/" 2> nul)
    REM IF NOT EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME% MKDIR %SAVE_PACKAGE_TO%\%BASELINE_NAME%
    REM IF EXIST %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE% DEL %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BUILD_FILE%
    REM ROBOCOPY %WORKSPACE% %SAVE_PACKAGE_TO%\%BASELINE_NAME% %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0
    REM IF ERRORLEVEL 3 ECHO ERROR FOUND ON PACKAGE PROCESS

    ECHO ***********************************
    ECHO COPY IMAGES TO TELEMATICS PLATFORM
    ECHO ***********************************
    IF NOT EXIST %TELEMATICS_TVIP_DIR%\%RELEASE_ID%\%BASELINE_NAME% MKDIR %TELEMATICS_TVIP_DIR%\%RELEASE_ID%\%BASELINE_NAME%
    ROBOCOPY %WORKSPACE% %TELEMATICS_TVIP_DIR%\%RELEASE_ID%\%BASELINE_NAME% %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0
    IF ERRORLEVEL 3 ECHO ERROR FOUND ON PACKAGE PROCESS

    ECHO ***********************************
    ECHO         COPY TO STAGE_DOC_DIR
    ECHO ***********************************
    IF NOT EXIST "%STAGE_DOC_DIR%" MKDIR "%STAGE_DOC_DIR%"
    ROBOCOPY "%WORKSPACE%" "%STAGE_DOC_DIR%" %BUILD_FILE%* /NP & IF %ERRORLEVEL% LEQ 3 SET ERRORLEVEL=0
    IF ERRORLEVEL 3 ECHO ERROR FOUND ON PACKAGE PROCESS
)
