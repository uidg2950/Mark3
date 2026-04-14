@ECHO OFF
REM  ******************************************************************************
REM  *
REM  * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
REM  *
REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
REM  * Any reproduction of this material without written consent from
REM  * Continental Automotive Systems, Inc. is strictly forbidden.
REM  *
REM  * Filename:
REM  *
REM  *
REM  * Description:
REM  *
REM  ******************************************************************************

REM Save the first argument
SET KLOCWORK_SERVER=%1
REM Use the rest of the arguments as the projects to sync
:loop
SHIFT
IF [%1]==[] GOTO afterloop
SET KLOCWORK_PROJECTS=%KLOCWORK_PROJECTS% %1
GOTO loop
:afterloop

REM Main execution
SET DPASS_URL=http://%KLOCWORK_SERVER%
SET KLOCWORK_VERSION=12.3
SET KLOCWORK_USER_BIN=\\zufs01p2.automotive-wan.com\cax_data\scc\klocwork\User\%KLOCWORK_VERSION%\bin
SET KLOCWORK_BMGR_BIN=\\zufs01p2.automotive-wan.com\cax_data\scc\klocwork\BuildManager\%KLOCWORK_VERSION%\bin

%KLOCWORK_BMGR_BIN%\kwxsync --url http://%KLOCWORK_SERVER% --full %KLOCWORK_PROJECTS%
