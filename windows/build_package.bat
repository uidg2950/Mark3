REM    build_package.bat
REM    requires the following env. variables:
REM        SYNERGY_PROJECT, synergy project name where code exist
REM        WORKSPACE, where execution is running or will be placing any temp files      

D:
cd %WORKSPACE%\%SYNERGY_PROJECT%\tools\Doxygen
create_icd.bat