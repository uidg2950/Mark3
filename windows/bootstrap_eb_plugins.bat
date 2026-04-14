ECHO OFF
REM  ******************************************************************************
REM  *
REM  * (c) 2025 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *           bootstrap_eb_plugins.bat
REM  *
REM  * Description:
REM  *              Windows based OS has a limitation to interpret symlinks
REM  *              created in linux, a couple of symlinks found in 
REM  *              the WORKSPACE/EB_TRESOS/plugins 
REM  *                  *FlsIf_TS_TxDxM2I0R0*
REM  *                  *Rtc_TS_TxDxM1I0R0*
REM  *              were found to be empty, because they were hardcodded to the
REM  *              developer's local workspace 
REM  *              This bat script pretends to be used on WINDOWS workspaces 
REM  *              to properly link these dependencies. 
REM  *              Pre-req: MANDATORY TO BE RUN AS ADMIN
REM  ******************************************************************************

SET WORKSPACE=%1

REM =================================================
REM                 MAIN EXECUTION
REM =================================================
D:
cd %WORKSPACE%


REM Usage:
REM create_relative_symlink.bat "C:\project\plugins\link" "C:\project\package\company\plugins\file"

setlocal enabledelayedexpansion

REM Get parameters
SET "link_path=%~2"
SET "target_path=%~3"

if "%link_path%"=="" (
    echo ERROR: Link path not specified.
    goto :eof
)
if "%target_path%"=="" (
    echo ERROR: Target path not specified.
    goto :eof
)

echo Link path: %link_path%
echo Target path: %target_path%


REM Check if the link already exists and remove it 
if exist "%link_path%" (
    echo Checking existing link type...
    dir "%link_path%" | find "<SYMLINKD>" >nul
    if %errorlevel%==0 (
        echo Removing directory symlink: %link_path%
        del "%link_path%"
        @REM rmdir "%link_path%"
    ) else (
        echo Removing file or invalid symlink: %link_path%
        del "%link_path%"
    )
)

REM Create the symlink using relative path
echo Creating symlink...
mklink /D "%link_path%" "%target_path%"

endlocal
