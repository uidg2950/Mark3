 REM    run_klocworks.bat
 REM    requires the following env. variables:
 REM        SYNERGY_PROJECT, synergy project name where code exist
 REM        KLOCWORK_SERVER
 REM        KLOCWORK_PROJECT
 REM        WORKSPACE, where execution is running or will be placing any temp files


 SET BASELINE=%BASELINE_NAME%
 SET SERVER=%KLOCWORK_SERVER%
 SET PROJECT=%KLOCWORK_PROJECT%

 SET DPASS_URL=http://%KLOCWORK_SERVER%
 SET KLOCWORK_USER_BIN=\\zufs01p2.automotive-wan.com\cax_data\scc\klocwork\User\11.3\bin
 SET KLOCWORK_BMGR_BIN=\\zufs01p2.automotive-wan.com\cax_data\scc\klocwork\BuildManager\11.3\bin
 SET NAD_WORKSPACE=%WORKSPACE%\NAD_APP_Framework\Open_AT\Workspace\NAD_APP_Framework_devapp\[Target]_ARM_EABI_GCC_Debug_PLF_FULL

 IF NOT EXIST %NAD_WORKSPACE% MKDIR %NAD_WORKSPACE%
 SET WORKSPACE=%NAD_WORKSPACE%
  D:

 copy "KW_Build\NAD_APP_Framework_KW_build.bat" "%WORKSPACE%\NAD_APP_Framework_KW_build.bat"

 cd %WORKSPACE%
 IF NOT EXIST "%WORKSPACE%\.kwps" %KLOCWORK_USER_BIN%\kwcheck create --url http://%KW_SERVER%/%PROJECT%
 %KLOCWORK_USER_BIN%\kwinject -o %WORKSPACE%\kwinject.out NAD_APP_Framework_KW_build.bat
 %KLOCWORK_BMGR_BIN%\kwbuildproject --url %DPASS_URL%/%PROJECT% --tables-directory %WORKSPACE%\kwtables %WORKSPACE%\kwinject.out --incremental
 %KLOCWORK_BMGR_BIN%\kwadmin -verbose -url %DPASS_URL% load --name %BASELINE% %PROJECT% %WORKSPACE%\kwtables --force
