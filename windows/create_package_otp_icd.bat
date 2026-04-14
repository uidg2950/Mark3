 REM    create_package_icd.bat
 REM    requires the following env. variables:
 REM        SYNERGY_PROJECT, synergy project name where code exist
 REM        WORKSPACE, where execution is running or will be placing any temp files
 REM        RELEASE,
 REM        BASELINE_NAME, name of the baseline after which the package will be named
 REM        SAVE_PACKAGE_TO, target directory where the package will be stored

 D:
 REM --------------------------------------------------------------------------------------------------

 SET SHARED_DRIVE=dpfs02p001.automotive-wan.com\didt6639

 cd %WORKSPACE%
 FOR /F "DELIMS=/ TOKENS=1,2" %%i IN ("%RELEASE%") DO (SET RELEASE=%%i)
 SET STAGE_DIR=\\%SHARED_DRIVE%\TELEMATICS_PLATFORM\Jenkins\documents\%RELEASE%\%BASELINE_NAME%\


 xcopy %WORKSPACE%\%SYNERGY_PROJECT%\..\Vehicle_tools\Doxygen\OTP_ICD\OTP_ICD.chm %WORKSPACE%\%BASELINE_NAME%\ /i /s /r /y
 "C:\Program Files\7-Zip\7z.exe" a -r %BASELINE_NAME%_ICD.7z %WORKSPACE%\%BASELINE_NAME%\OTP_ICD.chm

 if not exist "%SAVE_PACKAGE_TO%\%BASELINE_NAME%" mkdir "%SAVE_PACKAGE_TO%\%BASELINE_NAME%"
 copy /Y %WORKSPACE%\%BASELINE_NAME%_ICD.7z "%SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BASELINE_NAME%_ICD.7z"

 IF NOT EXIST "%STAGE_DIR%" MKDIR "%STAGE_DIR%"
 copy /Y %WORKSPACE%\%BASELINE_NAME%_ICD.7z "%STAGE_DIR%\%BASELINE_NAME%_ICD.7z"

 REM --------------------------------------------------------------------------------------------------