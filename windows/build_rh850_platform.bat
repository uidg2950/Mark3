REM    build_platform.bat
REM    requires the following env. variables:
REM        SYNERGY_PROJECT, synergy project name where code exist
REM        BUILD_OPTION, number of option to use
REM        WORKSPACE, where execution is running or will be placing any temp files 


D:
cd %WORKSPACE%\%SYNERGY_PROJECT%

(echo %BUILD_OPTION%) > %WORKSPACE%\opt.txt
(echo Q) >> %WORKSPACE%\opt.txt

%WORKSPACE%\%SYNERGY_PROJECT%\shell_RH850.bat < %WORKSPACE%\opt.txt

del %WORKSPACE%\opt.txt
