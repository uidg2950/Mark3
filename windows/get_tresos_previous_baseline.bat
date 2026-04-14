ECHO OFF
REM    get_tresos_previous_baseline.bat

set previous_baseline_log=previous_baseline.log

D:
cd %WORKSPACE%

echo bash -c "source telematics-cm/linux/common.lib && get_latest_remote_baseline generic conti-tvip-tresos 3.y buic-scm:p1/project/conti-tvip-tresos/manifest" > %previous_baseline_log%
bash -c "source telematics-cm/linux/common.lib && get_latest_remote_baseline generic conti-tvip-tresos 3.y buic-scm:p1/project/conti-tvip-tresos/manifest" > %previous_baseline_log%

type %previous_baseline_log%