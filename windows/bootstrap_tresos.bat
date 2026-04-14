ECHO OFF
REM  ******************************************************************************
REM  *
REM  * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *           bootstrap_tresos.bat
REM  *
REM  * Description:
REM  *              Clean the work area for a tresos build
REM  ******************************************************************************

SET WORKSPACE=%1

REM =================================================
REM                 MAIN EXECUTION
REM =================================================
D:
cd %WORKSPACE%

IF EXIST *.properties del /Q *.properties
IF EXIST *.txt del /Q *.txt
IF EXIST *.log del /Q *.log
IF EXIST *.7z del /Q *.7z
IF EXIST *.xml del /Q *.xml
IF EXIST untracked_files del /Q untracked_files
IF EXIST *JENKINS* for /f %%i in ('dir /a:d /b *JENKINS*') do rd /s /q %%i
IF EXIST .build rd /s /q .build


