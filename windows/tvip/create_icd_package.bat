@ECHO OFF
REM  ******************************************************************************
REM  *
REM  * (c) 2016 - 2025 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *           create_icd_package.bat
REM  *
REM  * Description:
REM  *
REM  ******************************************************************************
SET WORKSPACE=%1
SET RELEASE_ID=%2
SET BASELINE_NAME=%3
SET SAVE_PACKAGE_TO=%4

SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639

D:
CD %WORKSPACE%
FOR /F "DELIMS=/ TOKENS=1,2" %%i IN ("%RELEASE_ID%") DO (SET RELEASE_ID=%%i)
SET STAGE_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\Documents\%RELEASE_ID%\%BASELINE_NAME%\

XCOPY %WORKSPACE%\Vehicle_Tools\Doxygen\OTP_ICD\OTP_ICD.chm %WORKSPACE%\%BASELINE_NAME%\ /i /s /r /y /F
"C:\Program Files\7-Zip\7z.exe" a -r %BASELINE_NAME%_ICD.7z %WORKSPACE%\%BASELINE_NAME%\OTP_ICD.chm

::IF NOT EXIST "%SAVE_PACKAGE_TO%\%BASELINE_NAME%" MKDIR %SAVE_PACKAGE_TO%\%BASELINE_NAME%
::ECHO F | XCOPY "%WORKSPACE%\%BASELINE_NAME%_ICD.7Z" %SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BASELINE_NAME%_ICD.7Z /I /S /R /Y /F

IF NOT EXIST "%STAGE_DIR%" MKDIR "%STAGE_DIR%"
ECHO F | XCOPY "%WORKSPACE%\%BASELINE_NAME%_ICD.7z" "%STAGE_DIR%" /F /Y

REM --------------------------------------------------------------------------------------------------