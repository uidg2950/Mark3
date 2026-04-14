REM  ******************************************************************************
REM  *
REM  * (c) 2013 - 2025 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *           create_package_nad.bat
REM  *
REM  * Description:
REM  *
REM  *  requires the following env. variables:
REM  *      BUILD_DIR, where execution is running or will be placing any temp files
REM  *      RELEASE,
REM  *      BASELINE_NAME, name of the baseline after which the package will be named
REM  *      SAVE_PACKAGE_TO, target directory where the package will be stored
REM  *      WORKSPACE, target directory where the package will be stored
REM  *
REM  * Revision History:
REM  *
REM  * CQ#    Author           Date          Description of Change(s)
REM  * -----  -------------    ----------    --------------------------------------
REM  *        A. Quintero      05/11/2015    init version
REM  *        A. Quintero      07/07/2015    Validation when copying image
REM  ******************************************************************************

ECHO BASELINE_NAME: %BASELINE_NAME%

D:
FOR /F "DELIMS=/ TOKENS=1,2" %%i IN ("%RELEASE%") DO (SET RELEASE=%%i)
SET STAGE_DIR=\\dpfs02p001.automotive-wan.com\didt6639\TELEMATICS_PLATFORM\Jenkins\documents\%RELEASE%\%BASELINE_NAME%\

cd %BUILD_DIR%

REM **********************************
REM         CREATE .7z FILE
REM **********************************
IF EXIST "%BUILD_DIR%\NAD_APP_Framework\Open_AT\Workspace\NAD_APP_Framework_refapp\[Target]_ARM_EABI_GCC_Debug\NAD_App_Framework_refapp.dwl" MOVE "%BUILD_DIR%\NAD_APP_Framework\Open_AT\Workspace\NAD_APP_Framework_refapp\[Target]_ARM_EABI_GCC_Debug\NAD_App_Framework_refapp.dwl" "%BUILD_DIR%\NAD_APP_Framework\Open_AT\Workspace\NAD_APP_Framework_refapp\[Target]_ARM_EABI_GCC_Debug\%BASELINE_NAME%.dwl"
XCOPY "%BUILD_DIR%\NAD_APP_Framework\Open_AT\Workspace\NAD_APP_Framework_refapp\[Target]_ARM_EABI_GCC_Debug" "%WORKSPACE%\%BASELINE_NAME%\[Target]_ARM_EABI_GCC_Debug" /i /s /r /y
cd %WORKSPACE%
"C:\Program Files\7-Zip\7z.exe" a -r "%BASELINE_NAME%.7z" "%WORKSPACE%\%BASELINE_NAME%"


REM ***********************************
REM          COPY TO SHAREPOINT
REM ***********************************
IF DEFINED SAVE_PACKAGE_TO (
    ECHO SKIPPING THIS UNTIL NEW SHAREPOINT WRITING IS SOLVED
    :: IF NOT EXIST "%SAVE_PACKAGE_TO%\%BASELINE_NAME%" MKDIR "%SAVE_PACKAGE_TO%\%BASELINE_NAME%"
    :: IF EXIST "%SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BASELINE_NAME%.7z" DEL "%SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BASELINE_NAME%.7z"
    :: XCOPY "%BASELINE_NAME%.7z" "%SAVE_PACKAGE_TO%\%BASELINE_NAME%" /y
) ELSE (
    ECHO "SAVE_PACKAGE_TO variable not defined, not copying to SP"
)

REM ***********************************
REM          COPY TO STAGE_DIR
REM ***********************************
IF NOT EXIST "%STAGE_DIR%" MKDIR "%STAGE_DIR%"
XCOPY "%BASELINE_NAME%.7z" "%STAGE_DIR%" /y