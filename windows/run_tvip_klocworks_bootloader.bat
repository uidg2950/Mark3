 REM    run_klocworks_bootloader.bat
 REM    requires the following env. variables:
 REM        SYNERGY_PROJECT, synergy project name where code exist
 REM        KLOCWORK_SERVER
 REM        KLOCWORK_PROJECT
 REM        WORKSPACE, where execution is running or will be placing any temp files

 SET DPASS_URL=https://%KLOCWORK_SERVER%
 SET KLOCWORK_USER_BIN=\\zufs01p2.automotive-wan.com\cax_data\scc\klocwork\User\11.3\bin
 SET KLOCWORK_BMGR_BIN=\\zufs01p2.automotive-wan.com\cax_data\scc\klocwork\BuildManager\11.3\bin

 SET BUILD_SCRIPTS=D:\Jenkins_Builds\build_scripts

 IF %KLOCWORK_PROJECT% == TVIP_HTP_Bootloader ( SET SCRIPT=KW_tvip_boot_build.bat) ELSE (SET SCRIPT=KW_tvip_boot_rh850_build.bat)
 SET KW_BUILD_SCRIPT=%BUILD_SCRIPTS%\KW_build\%SCRIPT%

 @ECHO OFF
 ECHO ==========================================================================
 ECHO WORKSPACE=%WORKSPACE%
 ECHO SYNERGY_PROJECT=%SYNERGY_PROJECT%
 ECHO KLOCWORK_PROJECT=%KLOCWORK_PROJECT%
 ECHO KW_BUILD_SCRIPT=%KW_BUILD_SCRIPT%
 ECHO ==========================================================================
 @ECHO ON

 D:
 cd "%WORKSPACE%"
IF EXIST %USERPROFILE%\.klocwork\.preferences   RMDIR /S /Q %USERPROFILE%\.klocwork\.preference
IF EXIST %USERPROFILE%\.klocwork\plugins        RMDIR /S /Q %USERPROFILE%\.klocwork\plugins
IF EXIST %USERPROFILE%\.klocwork\synced         RMDIR /S /Q %USERPROFILE%\.klocwork\synced
 IF NOT EXIST "%WORKSPACE%\.kwps" %KLOCWORK_USER_BIN%\kwcheck create --url "https://%KLOCWORK_SERVER%/%KLOCWORK_PROJECT%"

 cd "%WORKSPACE%\%SYNERGY_PROJECT%"
 %KLOCWORK_USER_BIN%\kwinject -o "%WORKSPACE%\kwinject.out" "%KW_BUILD_SCRIPT%"
 %KLOCWORK_BMGR_BIN%\kwbuildproject --url "%DPASS_URL%/%KLOCWORK_PROJECT%" --tables-directory "%WORKSPACE%\kwtables" "%WORKSPACE%\kwinject.out" --incremental
 %KLOCWORK_BMGR_BIN%\kwadmin -verbose -url %DPASS_URL% load --name %BASELINE_NAME% %KLOCWORK_PROJECT% %WORKSPACE%\kwtables --force
