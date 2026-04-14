ECHO OFF
REM    build_boot.bat

SET WORKSPACE=%1
SET SUFFIX=%2

REM =================================================
REM                 MAIN EXECUTION
REM =================================================
D:
cd %WORKSPACE%\Vehicle_Micro\User_Config\Boot_Example\Example

(echo 2) > %WORKSPACE%\opt.txt
(echo Q) >> %WORKSPACE%\opt.txt

%WORKSPACE%\Vehicle_Micro\User_Config\Boot_Example\Example\shell%SUFFIX%.bat < %WORKSPACE%\opt.txt

del %WORKSPACE%\opt.txt