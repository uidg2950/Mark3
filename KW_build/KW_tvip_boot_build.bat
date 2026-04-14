::################################################################################
::# Copyright (c) 2012-2015 Continental AG and subsidiaries
::#
::# Filename: Shell.bat
::# Filename: KW_tvip_build.bat
::#
::# created_by  : Andrew Nicolle
::# date_created: 20-Jul-2012
::#
::# description: PASS Project environment variable configuration script
::#
::# revision_history:
::#
::# Date       CQ#                Author     Description
::# ----       -----------        -----      -----------
::# 20-Jul-12  -                  anicolle    Imported from transmission BSP
::# 03-Dec-12  TCGAZ00214008      anicolle    Update license server
::# 17-Jun-13  -                  Rommel      Move  build tools into different location
::# 12-Nov-13  -                  adarji      Change to Windows EOL
::# 01-Jan-14  N/A                J. Walby    Move tools to relative folder from source code
::#                                           and update for ETP_Dpk synergy dB setup
::# 27-Mar-14  ETP_Dpk#143        J. Walby    Update tools path for boot move to User_Config
::# 06-Feb-15  TP_Dpk#250         A.Gutierrez Create stability line for TVIP
::# 07-Jul-15  TP_Dpk#1793        DKSarkar    update the Diab compiler license server
::# 09-Dec-15  TP_Dpk#3213        H. Chavez   Update Windriver license region configuration
::################################################################################


::################################################################################
::#File:       $Source: Shell.bat $
::#Version:    $Revision: 1.1 $ ($Date: 2010/04/20 14:19:27CEST $)
::#Template:   1.1
::#Copyright:  Conti Temic microelectronic GmbH
::################################################################################
::DESCRIPTION:      GNU MAKE Transmission Build Environment
::                  set the environment for GNU MAKE TR build system
::################################################################################

@ECHO OFF

::############## USER CHANGEABLE AREA ####################
:: location of the license file for Flexible License Manager
:: LM_LICENSE_FILE = port@host

::For Users from EU, uncomment:
::SET LM_LICENSE_FILE=30001@ls_rb_wrsd_eu_2.conti.de

::For Users from NAFTA, uncomment:
SET LM_LICENSE_FILE=30001@ls_ah_wrsd_na_2.conti.de

::For Users from Asia/Pacific, uncomment:
::SET LM_LICENSE_FILE=26500@ls_oz_wrsd_ap_1.conti.de

::Default, uncomment:
::SET LM_LICENSE_FILE=30001@ls_rb_wrsd_ww_1.conti.de

:: change color of the console
color f1


::############## END OF USER CHANGEABLE AREA ####################

::############################## do not modify below this line
::########### BUILD SYSTEM UNCHANGEABLE AREA ##################

ECHO ============= build.config ==============

FOR /F "eol=:" %%o IN (build.config) DO @ECHO %%o
FOR /F "eol=:" %%o IN (build.config) DO SET %%o

ECHO =========================================

:: necesary for GnuWin32 packages
SET TMP=%TEMP%
SET TMPDIR=%TEMP%
SET HOME=%HOMEDRIVE%%HOMEPATH%


:: path for Tools used by the build environment
:: relative to the current working directory $(WORK_DIR)= .\Realization
:: from Standard_Folder_Structure_TR
set TOOLS_PATH=..\..\..\..\Vehicle_Tools

:: relative path to the GNU MAKE utilities binaries files
set BUILD_ENV_PATH=%TOOLS_PATH%\GNU_Tools\bin

:: relative path to the Lint code checker from GimpelSW
set LINT_TOOLS=%TOOLS_PATH%\PC_lint\bin

:: adding tools path to the %PATH%
SET PATH=c:\windows\system32;%BUILD_ENV_PATH%;%LINT_TOOLS%
CLS

ECHO.
ECHO.

@ECHO OFF
:: Setting up the build tools
set MAKE_TOOL=%BUILD_ENV_PATH%\make.exe

ECHO Checking the existence of build tools ...
ECHO =========================================
IF EXIST "%MAKE_TOOL%" (
	ECHO Build tools exist!
) ELSE (
	ECHO Build Tools does not exist!
	ECHO Please install build tools in the tools folder!
	PAUSE
	GOTO end
)
ECHO =========================================

ECHO.
ECHO.

make clean
SET PASS_TARGET=PPC5604B
SET PASS_VARIANT=PASS_5607B
make all
SET MAKELEVEL=%ERRORLEVEL%
ECHO ERRORLEVEL IS : %MAKELEVEL%


:end
::########### END OF BUILD SYSTEM UNCHANGEABLE AREA ##################

::/***************************************************************************************************
::Change Log *****************************************************************************************
::***************************************************************************************************/
::/**-------------------------------------------------------------------------------------------------
::#$Log: Shell.bat  $
::#Revision 1.1 2010/04/20 14:19:27CEST Yang Yang-G16671 (g16671)
::#Initial revision
::#Member added to project t:/mks/archive/O/NU/BU/TR/Segm_NA/TR_eSYS_Platform/Engineering/Software/SBoot/Realization/Source/project.pj
::#Revision 1.4 2010/04/20 14:19:27CEST Daniel Opris (OprisD)
::#update scripts according to folder structure changes
::#tools are shared from Reuse/Tool location
::#Revision 1.3 2010/04/07 18:46:00CEST Yang Yang-G16671 (g16671)
::#use new shell.bat for GNUmake
::#Revision 1.2 2009/11/17 13:46:40CET Daniel Opris (OprisD)
::#Member moved from shell.bat in project t:/mks/archive/O/NU/Projects/FuA/PC_G/Antonov_TX6/Engineering/Software/Control/Basic/Realization/project.pj to shell.bat in project t:/mks/archive/O/NU/Projects/FuA/PC_G/Antonov_TX6/Engineering/Software/Control/Basic/Realization/Source/project.pj.
::#Revision 1.1 2009/11/17 13:46:40CET Daniel Opris (OprisD)
::#Initial revision
::#Member added to project t:/mks/archive/O/NU/Projects/FuA/PC_G/Antonov_TX6/Engineering/Software/Control/Basic/Realization/project.pj
::-------------------------------------------------------------------------------------------------*/
