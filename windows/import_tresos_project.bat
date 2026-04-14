ECHO OFF
REM    import_tresos_project.bat

SET WORKSPACE=%1
SET TRESOS_BASE=%WORKSPACE%\EB_tresos
SET PROJECT_ROOT=%WORKSPACE%\package\conti\conti-tvip-eb\tvip_eb
SET TRESOS_WORKSPACE=%TRESOS_BASE%\workspace


REM =================================================
REM                 MAIN EXECUTION
REM =================================================
D:
REM pushd %TRESOS_BASE%\bin\
IF EXIST %TRESOS_WORKSPACE% GOTO :NoImportNeeded
pushd %WORKSPACE%

	ECHO .\EB_tresos\bin\tresos_cmd.bat -clean -configuration .\EB_tresos\configuration -data .\package\conti\conti-tvip-eb importProject %PROJECT_ROOT%
	.\EB_tresos\bin\tresos_cmd.bat -clean -configuration .\EB_tresos\configuration -data .\package\conti\conti-tvip-eb importProject %PROJECT_ROOT%
	IF %ERRORLEVEL% NEQ 0 GOTO :ImportFailed

popd

:NoImportNeeded
    ECHO "No need to import Project"

EXIT 0

:ImportFailed
    ECHO "ImportProject failed. Error generated"
	popd
	EXIT 1