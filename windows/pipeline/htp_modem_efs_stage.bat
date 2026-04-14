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

 SET PATH=%PATH%;C:\cygwin64\bin

 REM COMMAND LINE ARGUMENTS
 SET RELEASE_ID=%1
 SET BUILD_FILES_URL=%2
 SET BASELINE_NAME=%3

 SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639

 REM PARSE THE BUILD
 REM /u01/app/jenkins/workspace/HTP_BASE_BUILD --> HTP_BASE_BUILD
 FOR %%f in (%BUILD_FILES_URL:~0%) do (SET BUILD=%%~nxf)
 SET BUILD_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\builds\DSU\%BUILD%
 SET DOCUM_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\documents\%RELEASE_ID%\%BASELINE_NAME%
 SET TELEMATICS_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\TEST_SW\%RELEASE_ID%
 SET OTP_VERSIONS=%LAST_SUCCESSFUL_MODEM%\otp_versions.txt

 REM It's very important to check the baseline name because next steps can
 REM delete all the share drive structure
 IF [%BASELINE_NAME%]==[] (
    SET BASELINE_NAME=last_successful_modem
 ) ELSE (
    SET BASELINE_NAME=%BASELINE_NAME%-devel
 )

 SET LAST_SUCCESSFUL_MODEM=%TELEMATICS_DIR%\%BASELINE_NAME%

 ECHO.
 ECHO =========================================================================
 ECHO                                DETAILS
 ECHO.
 ECHO BASELINE_NAME          =  %BASELINE_NAME%
 ECHO BUILD                  =  %BUILD%
 ECHO BUILD_DIR              =  %BUILD_DIR%
 ECHO DOCUM_DIR              =  %DOCUM_DIR%
 ECHO BUILD_FILES_URL        =  %BUILD_FILES_URL%
 ECHO RELEASE_ID             =  %RELEASE_ID%
 ECHO TELEMATICS_DIR         =  %TELEMATICS_DIR%
 ECHO LAST_SUCCESSFUL_MODEM  =  %LAST_SUCCESSFUL_MODEM%
 ECHO OTP_VERSIONS           =  %OTP_VERSIONS%
 ECHO =========================================================================
 ECHO.

 ECHO.
 ECHO -------------------------------------------------------------------------
 ECHO                          COPY NEW IMAGES
 ECHO -------------------------------------------------------------------------
 IF NOT EXIST "%LAST_SUCCESSFUL_MODEM%" (
    ECHO IMAGES DO NOT EXISTS
    EXIT 1
 )

 TYPE %OTP_VERSIONS%
 ROBOCOPY "%LAST_SUCCESSFUL_MODEM%" "%WORKSPACE%" modem_proc.tar.gz otp_versions.txt /NP

 ECHO.
 ECHO -------------------------------------------------------------------------
 ECHO                          EXTRACT FILES
 ECHO -------------------------------------------------------------------------
 ECHO tar -zxvf modem_proc.tar.gz
 tar -zxvf  modem_proc.tar.gz

