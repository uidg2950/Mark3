ECHO OFF
REM    metrics.bat

SET WORKSPACE=%1
SET SUFFIX=%2

SET METRICS_LOG=%WORKSPACE%\Metrics.log
D:

ECHO -------------------------------------------------------
ECHO BOOTLOADER METRICS
ECHO -------------------------------------------------------

CD %WORKSPACE%\Vehicle_Micro\User_Config\Boot_Example\Example
ECHO BOOT BUILD METRICS > %METRICS_LOG%_boot

ECHO RUNNING MEMORY SIZE USAGE
ECHO -------------------------------------------------------
CALL %WORKSPACE%\Vehicle_Micro\User_Config\Boot_Example\Example\bsizes.bat >> %METRICS_LOG%_boot
ECHO Warnings: >> %METRICS_LOG%_boot
findstr /s/i "warning" *.elo >> %METRICS_LOG%_boot
findstr /s/i "warning" *.err >> %METRICS_LOG%_boot

TYPE %METRICS_LOG%_boot

ECHO -------------------------------------------------------
ECHO VEHICLE_MICRO METRICS
ECHO -------------------------------------------------------
CD %WORKSPACE%\Vehicle_Micro
ECHO BUILD METRICS > %METRICS_LOG%

ECHO RUNNING MEMORY SIZE USAGE
ECHO -------------------------------------------------------
ECHO %WORKSPACE%\Vehicle_Micro\sizes.bat
CALL %WORKSPACE%\Vehicle_Micro\sizes.bat

ECHO RUNNING MAPPING SIZE USAGE
ECHO -------------------------------------------------------
ECHO %WORKSPACE%\Vehicle_Micro\file_sizes%SUFFIX%.bat
CALL %WORKSPACE%\Vehicle_Micro\file_sizes%SUFFIX%.bat >> %METRICS_LOG%

CD %WORKSPACE%\Vehicle_Micro\..
ECHO Warnings: >> %METRICS_LOG%
findstr /s/i "warning" *.elo >> %METRICS_LOG%
findstr /s/i "warning" *.err >> %METRICS_LOG%
TYPE %METRICS_LOG%