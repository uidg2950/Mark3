REM    build_rh850_boot.bat
REM    requires the following env. variables:
REM        SYNERGY_PROJECT, synergy project name where code exist
REM        WORKSPACE, where execution is running or will be placing any temp files      

D:
cd %WORKSPACE%\%SYNERGY_PROJECT%\User_Config\Boot_Example\Example

(echo 2) > %WORKSPACE%\opt.txt
(echo Q) >> %WORKSPACE%\opt.txt

%WORKSPACE%\%SYNERGY_PROJECT%\User_Config\Boot_Example\Example\Shell_RH850.bat < %WORKSPACE%\opt.txt

del %WORKSPACE%\opt.txt