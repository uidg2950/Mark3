@ECHO OFF
REM    run_klocworks_bootloader.bat
SET WORKSPACE=%1
SET BASELINE_NAME=%2
SET KLOCWORK_PROJECT=%3
SET KLOCWORK_SERVER=%4

SET DPASS_URL=https://%KLOCWORK_SERVER%
SET KLOCWORK_VERSION=21.4
SET SCC_VERSION=SCCWin10
SET KLOCWORK_USER=C:\klocwork\User\%KLOCWORK_VERSION%
SET KLOCWORK_BMGR=C:\klocwork\BuildManager\%KLOCWORK_VERSION%
SET REMOTE_KLOCWORK=\\zufs01p2.automotive-wan.com\cax_data\%SCC_VERSION%\klocwork
SET REMOTE_KLOCWORK_USER=%REMOTE_KLOCWORK%\User\%KLOCWORK_VERSION%
SET REMOTE_KLOCWORK_BMGR=%REMOTE_KLOCWORK%\BuildManager\%KLOCWORK_VERSION%


SET BUILD_SCRIPTS=%WORKSPACE%\telematics-cm

IF %KLOCWORK_PROJECT% == TVIP_HTP_Bootloader ( SET SCRIPT=KW_tvip_boot_build.bat) ELSE (SET SCRIPT=KW_tvip_boot_rh850_build.bat)
SET KW_BUILD_SCRIPT=%BUILD_SCRIPTS%\KW_build\%SCRIPT%

REM Prepare local tools
IF NOT EXIST "%KLOCWORK_USER%" MKDIR "%KLOCWORK_USER%"
IF NOT EXIST "%KLOCWORK_BMGR%" MKDIR "%KLOCWORK_BMGR%"
ROBOCOPY "%REMOTE_KLOCWORK_USER%" "%KLOCWORK_USER%" /MIR /NP
ROBOCOPY "%REMOTE_KLOCWORK_BMGR%" "%KLOCWORK_BMGR%" /MIR /NP

ECHO ==========================================================================
ECHO BASELINE_NAME=%BASELINE_NAME%
ECHO KLOCWORK_PROJECT=%KLOCWORK_PROJECT%
ECHO KLOCWORK_SERVER=%KLOCWORK_SERVER%
ECHO KW_BUILD_SCRIPT=%KW_BUILD_SCRIPT%
ECHO WORKSPACE=%WORKSPACE%
ECHO ==========================================================================

:: Check if the build is already in the server
%KLOCWORK_BMGR%\bin\kwadmin --url %DPASS_URL% list-builds %KLOCWORK_PROJECT%  | findstr %BASELINE_NAME%
IF %ERRORLEVEL% EQU 0 ( ECHO WARNING: %BASELINE_NAME% IS ALREADY PRESENT IN %KLOCWORK_SERVER% & EXIT 0 )

ECHO REMOVE PREVIOUS KW EXECUTIONS
IF EXIST %USERPROFILE%\.klocwork\.preferences   RMDIR /S /Q %USERPROFILE%\.klocwork\.preference
REM IF EXIST %USERPROFILE%\.klocwork\plugins        RMDIR /S /Q %USERPROFILE%\.klocwork\plugins
REM IF EXIST %USERPROFILE%\.klocwork\synced         RMDIR /S /Q %USERPROFILE%\.klocwork\synced
IF EXIST "%WORKSPACE%\kwtables" RD /s /q "%WORKSPACE%\kwtables"
IF EXIST "%WORKSPACE%\.kwps" RD /s /q "%WORKSPACE%\.kwps"
IF EXIST "%WORKSPACE%\.kwlp" RD /s /q "%WORKSPACE%\.kwlp"
IF EXIST "%WORKSPACE%\kwinject.out" DEL /s /q "%WORKSPACE%\kwinject.out"

D:
cd "%WORKSPACE%"
IF NOT EXIST "%WORKSPACE%\.kwps" %KLOCWORK_USER%\bin\kwcheck create --url "https://%KLOCWORK_SERVER%/%KLOCWORK_PROJECT%"

cd "%WORKSPACE%\Vehicle_Micro\User_Config\Boot_Example\Example"
%KLOCWORK_USER%\bin\kwinject -o "%WORKSPACE%\kwinject.out" "%KW_BUILD_SCRIPT%"
%KLOCWORK_BMGR%\bin\kwbuildproject --url "%DPASS_URL%/%KLOCWORK_PROJECT%" --tables-directory "%WORKSPACE%\kwtables" "%WORKSPACE%\kwinject.out" --incremental
%KLOCWORK_BMGR%\bin\kwadmin -verbose --url %DPASS_URL% load --name %BASELINE_NAME% %KLOCWORK_PROJECT% %WORKSPACE%\kwtables --force
