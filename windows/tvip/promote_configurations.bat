@ECHO OFF
REM ***************************************************************************
REM *
REM * (c) 2017 Continental Automotive Systems, Inc., all rights reserved
REM *
REM * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
REM * Any reproduction of this material without written consent from
REM * Continental Automotive Systems, Inc. is strictly forbidden.
REM *
REM * Filename:
REM *           promote_configurations.bat
REM *
REM * Description:
REM *      This script takes an arbitrary number of configurations as
REM *      parameters to then rebase the changes to origin/master
REM *
REM ***************************************************************************

git remote update
for %%c in (%*) do (
    git checkout origin/%%c
    git rebase -v origin/master
    IF %ERRORLEVEL% NEQ 0 (
        git rebase --abort
        ECHO ERROR: UNABLE TO REBASE %%c
    ) ELSE (
        git push origin :%%c
        git push origin HEAD:refs/heads/%%c
    )
)
git checkout origin/master