 ECHO OFF
 REM  *************************************************************************
 REM  *
 REM  * (c) 2016 - 2025 Continental Automotive Systems, Inc., all rights reserved
 REM  *
 REM  * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETA
 REM  * Any reproduction of this material without written consent from
 REM  * Continental Automotive Systems, Inc. is strictly forbidden.
 REM  *
 REM  * Filename:
 REM  *             htp_efs_sync.bat
 REM  *
 REM  * Description:
 REM  *             Copy the contents of the latest release build into the
 REM  *             Telematics share drive
 REM  *************************************************************************

 SETLOCAL ENABLEDELAYEDEXPANSION
 SET RELEASE[0]=High\EFS
 SET RELEASE[1]=BELL_9x28\EFS
 SET RELEASE[2]=WATSON\EFS
 SET RELEASE[3]=FERMI\EFS_sa415m
 SET DEST_DIR[0]=EFS
 SET DEST_DIR[1]=EFS_mdm9x28
 SET DEST_DIR[2]=EFS_mdm9x50
 SET DEST_DIR[3]=EFS_sa415m
 SET DFS_SERVER=dpfs02p001.automotive-wan.com\didt6639

 REM THE FOR LOOP OBEYS FORMAT (START, STEP, END)
 FOR /l %%n in (0,1,3) do (

    REM PARSE THE BUILD
    SET EFS_DIR=Z:\Project Documents\Releases\Public\!RELEASE[%%n]!
    SET TELEMATICS_DIR=\\%DFS_SERVER%\TELEMATICS_PLATFORM\TEST_SW\!DEST_DIR[%%n]!

     ECHO.
     ECHO =========================================================================
     ECHO                                DETAILS
     ECHO.
     ECHO EFS_DIR                =  !EFS_DIR!
     ECHO TELEMATICS_DIR         =  !TELEMATICS_DIR!
     ECHO =========================================================================
     ECHO.

     IF NOT EXIST "!EFS_DIR!" (
        ECHO !EFS_DIR! DO NOT EXIST
        EXIT 1
     )

     IF NOT EXIST "!TELEMATICS_DIR!" (
        ECHO !TELEMATICS_DIR! DO TELEMATICS_DIR EXIST
        EXIT 1
     )

     ECHO.
     ECHO -------------------------------------------------------------------------
     ECHO                          COPY NEW IMAGES
     ECHO -------------------------------------------------------------------------
     IF NOT EXIST "!TELEMATICS_DIR!" MKDIR "!TELEMATICS_DIR!"
     ROBOCOPY "!EFS_DIR!" "!TELEMATICS_DIR!" /MIR /NP /DCOPY:T
     IF %ERRORLEVEL% LSS 8 SET ERRORLEVEL=0


     ECHO [%DATE% %TIME%] This is a ROBOCOPY of !EFS_DIR! > !TELEMATICS_DIR!\README.md
 )
 ECHO END
