REM    create_package_icd.bat
REM    requires the following env. variables:
REM        SYNERGY_PROJECT, synergy project name where code exist
REM        WORKSPACE, where execution is running or will be placing any temp files
REM        RELEASE,
REM        BASELINE_NAME, name of the baseline after which the package will be named
REM        SAVE_PACKAGE_TO, target directory where the package will be stored

D:
REM --------------------------------------------------------------------------------------------------

cd %WORKSPACE%
FOR /F "DELIMS=/ TOKENS=1,2" %%i IN ("%RELEASE%") DO (SET RELEASE=%%i)
SET STAGE_DIR=\\dpfs02p001.automotive-wan.com\didt6639\TELEMATICS_PLATFORM\Jenkins\Documents\%RELEASE%\%BASELINE_NAME%\

XCOPY %WORKSPACE%\%SYNERGY_PROJECT%\tools\Doxygen\ETP_ICD\ETP_ICD.chm %WORKSPACE%\%BASELINE_NAME%\ /i /s /r /y
"C:\Program Files\7-Zip\7z.exe" a -r %BASELINE_NAME%_ICD.7z %WORKSPACE%\%BASELINE_NAME%\ETP_ICD.chm

:: 2> nul  Hides the The local device name is already in use
IF NOT EXIST Z:\ (net use Z: "https://cws3.conti.de/content/11000788/" 2> nul)

IF NOT EXIST "%SAVE_PACKAGE_TO%\%BASELINE_NAME%" MKDIR "%SAVE_PACKAGE_TO%\%BASELINE_NAME%"
copy /Y %WORKSPACE%\%BASELINE_NAME%_ICD.7z "%SAVE_PACKAGE_TO%\%BASELINE_NAME%\%BASELINE_NAME%_ICD.7z"

IF NOT EXIST "%STAGE_DIR%" MKDIR "%STAGE_DIR%"
copy /Y %WORKSPACE%\%BASELINE_NAME%_ICD.7z "%STAGE_DIR%\%BASELINE_NAME%_ICD.7z"

REM --------------------------------------------------------------------------------------------------