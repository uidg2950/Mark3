ECHO OFF
REM    build_platform.bat

SET WORKSPACE=%1
SET SUFFIX=%2

REM =================================================
REM                 MAIN EXECUTION
REM =================================================
D:
cd %WORKSPACE%\Vehicle_Micro

(echo 2) > %WORKSPACE%\opt.txt
(echo Q) >> %WORKSPACE%\opt.txt

%WORKSPACE%\Vehicle_Micro\shell%SUFFIX%.bat < %WORKSPACE%\opt.txt

del %WORKSPACE%\opt.txt