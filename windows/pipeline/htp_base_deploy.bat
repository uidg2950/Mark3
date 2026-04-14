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
 REM  *             htp_base_deploy.bat
 REM  *
 REM  * Description:
 REM  *             Copy the contents of the latest release build into the
 REM  *             Telematics share drive
 REM  *
 REM  * Revision History:
 REM  *
 REM  * CR#    Author           Date          Description of Change(s)
 REM  * -----  -------------    ----------    ---------------------------------
 REM  *        A.Quintero       11/20/2015    init version
 REM  * 3991   A.Quintero       02/23/2016    deploy any successful build
 REM  *        A.Quintero       02/23/2016    check for modem builds
 REM  *        A.Quintero       02/25/2016    copy timestamps along with folder
 REM  *************************************************************************

 REM COMMAND LINE ARGUMENTS
 SET BUILD_STATUS=%1
 SET PUSH_RESULTS=%2
 SET RELEASE_ID=%3
 SET BASELINE_NAME=%4
 SET BUILD_FILES_URL=%5

 SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639

 REM CHECK IF BUILD SHOULD BE STAGED
 IF %BUILD_STATUS% == failed (
     ECHO BUILD_STATUS is failed, not deploying
     EXIT 1
 ) ELSE (
     IF %PUSH_RESULTS% == true (
         ECHO OFFICIAL RELEASE
         SET INCREMENTAL=false
     ) ELSE (
         ECHO THIS MUST BE AN INCREMENTAL BUILD
         SET INCREMENTAL=true
     )
 )

 REM PARSE THE BUILD
 REM /u01/app/jenkins/workspace/HTP_BASE_BUILD --> HTP_BASE_BUILD
 FOR %%f in (%BUILD_FILES_URL:~0%) do (SET BUILD=%%~nxf)
 SET BUILD_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\builds\DSU\%BUILD%
 SET DOCUM_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\documents\%RELEASE_ID%\%BASELINE_NAME%
 SET TELEMATICS_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\TEST_SW\%RELEASE_ID%

 REM It's very important to check the baseline name because next steps can
 REM delete all the share drive structure
 IF [%BASELINE_NAME%]==[] (
    ECHO BASELINE_NAME CANNOT BE EMPTY
    EXIT 1
 ) ELSE (
    IF %BASELINE_NAME%=="" (
        ECHO BASELINE_NAME CANNOT BE EMPTY
        EXIT 1
    )
 )

 REM CHECK FOR OFFICIALNESS
 IF %INCREMENTAL% == true (
    IF NOT x%BASELINE_NAME:otp=%==x%BASELINE_NAME% (
        ECHO IT CONTAINS otp
        SET TELEMATICS_DIR=%TELEMATICS_DIR%\last_successful
    ) ELSE (
        ECHO MUST BE A MODEM BUILD
        SET TELEMATICS_DIR=%TELEMATICS_DIR%\last_successful_modem
    )
 ) ELSE (
    SET TELEMATICS_DIR=%TELEMATICS_DIR%\%BASELINE_NAME%-devel
 )

 ECHO.
 ECHO =========================================================================
 ECHO                                DETAILS
 ECHO.
 ECHO BASELINE_NAME          =  %BASELINE_NAME%
 ECHO BUILD                  =  %BUILD%
 ECHO BUILD_DIR              =  %BUILD_DIR%
 ECHO DOCUM_DIR              =  %DOCUM_DIR%
 ECHO BUILD_FILES_URL        =  %BUILD_FILES_URL%
 ECHO INCREMENTAL            =  %INCREMENTAL%
 ECHO RELEASE_ID             =  %RELEASE_ID%
 ECHO TELEMATICS_DIR         =  %TELEMATICS_DIR%
 ECHO =========================================================================
 ECHO.

 ECHO.
 ECHO -------------------------------------------------------------------------
 ECHO                          COPY NEW IMAGES
 ECHO -------------------------------------------------------------------------
 IF NOT EXIST "%TELEMATICS_DIR%" MKDIR "%TELEMATICS_DIR%"
 ROBOCOPY "%BUILD_DIR%" "%TELEMATICS_DIR%" /MIR /NP /DCOPY:T
 IF %ERRORLEVEL% LSS 8 SET ERRORLEVEL=0

 ECHO END