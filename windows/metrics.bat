REM    metrics.bat
REM    requires the following env. variables:
REM        SYNERGY_PROJECT, synergy project name where code exist
REM        WORKSPACE, where execution is running or will be placing any temp files 


set METRICS_LOG=%WORKSPACE%\Metrics.log
D:

REM --------------------------------------------------------------------------------------------------

cd %WORKSPACE%\%SYNERGY_PROJECT%\User_Config\Boot_Example\Example
echo .
echo .
echo ............................................. 
echo BOOT BUILD METRICS > %METRICS_LOG%_boot

echo RUNNING MEMMORY SIZE USAGE:
call %WORKSPACE%\%SYNERGY_PROJECT%\User_Config\Boot_Example\Example\bsizes.bat >> %METRICS_LOG%_boot

echo Warnings: >> %METRICS_LOG%_boot
findstr /s/i "warning" *.elo >> %METRICS_LOG%_boot
findstr /s/i "warning" *.err >> %METRICS_LOG%_boot

type %METRICS_LOG%_boot

REM --------------------------------------------------------------------------------------------------

cd %WORKSPACE%\%SYNERGY_PROJECT%\
echo BUILD METRICS > %METRICS_LOG%

echo RUNNING MEMMORY SIZE USAGE:
echo call %WORKSPACE%\%SYNERGY_PROJECT%\sizes.bat
call %WORKSPACE%\%SYNERGY_PROJECT%\sizes.bat

echo RUNNING MAPPRING SIZE USAGE:
echo call %WORKSPACE%\%SYNERGY_PROJECT%\file_sizes.bat >> %METRICS_LOG%
call %WORKSPACE%\%SYNERGY_PROJECT%\file_sizes.bat >> %METRICS_LOG%

cd %WORKSPACE%\%SYNERGY_PROJECT%\..\
echo Warnings: >> %METRICS_LOG%
findstr /s/i "warning" *.elo >> %METRICS_LOG%
findstr /s/i "warning" *.err >> %METRICS_LOG%

echo type %METRICS_LOG%
type %METRICS_LOG%