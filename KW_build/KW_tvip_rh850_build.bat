::################################################################################
::# (c) 2012-2013 Temic Automotive of North America, Inc.,
::#          a subsidiary of Continental Automotive, Inc.
::#          All Rights Reserved.
::#
::# Filename: KW_tvip_rh850_build.bat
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
::# 20-Jul-12  -                  anicolle   Imported from transmission BSP
::# 03-Dec-12  TCGAZ00214008      anicolle   Update license server
::# 17-Jun-13  -                  Rommel     Move  build tools into different location
::# 12-Nov-13  -                  adarji     Change to Windows EOL
::# 09-Dec-13  N/A                J. Walby   Move tools to relative folder from source code
::# 16-Dec-13  N/A                J. Walby   Update for ETP_Dpk synergy dB setup
::# 21-May-14  N/A                A.Gutierrez   Imported for bootloader from VuC KW build process
::# 05-Dec-14  N/A                A.Gutierrez   Updated to read build.config
::# 21-Dec-15  TP_Dpk#3213        A. Quintero    Update Windriver license region configuration
::################################################################################


::################################################################################
::#File:       $Source: Shell.bat $
::#Version:    $Revision: 1.5 $ ($Date: 2010/09/23 21:37:52CEST $)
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

FOR /F "eol=:" %%o IN (build_RH850.config) DO @ECHO %%o
FOR /F "eol=:" %%o IN (build_RH850.config) DO SET %%o

ECHO =========================================

:: necesary for GnuWin32 packages
SET TMP=%TEMP%
SET TMPDIR=%TEMP%
SET HOME=%HOMEDRIVE%%HOMEPATH%

:: path for Tools used by the build environment
:: relative to the current working directory $(WORK_DIR)= .\Realization
:: from Standard_Folder_Structure_TR
set TOOLS_PATH=..\Vehicle_Tools

:: Relative path to the Bullseye compiler interceptor
:: Note: Bullseye uses BULLSEYE_PATH internally
set BULLSEYE_LOCATION=%TOOLS_PATH%\BullseyeCoverage\bin

:: relative path to the GNU MAKE utilities binaries files
set BUILD_ENV_PATH=%TOOLS_PATH%\GNU_Tools\bin

:: relative path to the Diab compiler binaries files
set DIAB_PATH=%TOOLS_PATH%\WindRiver\diab\5.9.4.2\win32\bin

:: relative path to the Lint code checker from GimpelSW
set LINT_TOOLS=%TOOLS_PATH%\PC_lint\bin

:: adding tools path to the %PATH%
:: Order is very important here. In order for Bullseye to work, the path
:: to Bullseye must be ahead of the path to the compiler, but we use GCC
:: to build dependencies and don't want Bullseye to intercept GCC, since
:: it will slow the build process, so GCC path is before Bullseye path.
:: LINT_TOOLS doesn't matter because Subaru DCM does not use LINT.

:: Although the previous explanation works for the build, klocwork requires
:: the usual compiler to be used, so the DIAB_PATH as to declared before the
:: BULLSEYE_LOCATION
SET PATH=c:\windows\system32;%BUILD_ENV_PATH%;%DIAB_PATH%;%BULLSEYE_LOCATION%;

SET COVFILE=Bullseye.cov
CLS

ECHO.
ECHO.

@ECHO OFF
:: Setting up the build tools
set MAKE_TOOL=%BUILD_ENV_PATH%\make.exe
set BUILD_ARCH_PATH=tools
set BUILD_ARCH=%BUILD_ARCH_PATH%\tools.exe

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

CALL make -f makefile_RH850 clean
SET MAKELEVEL=%ERRORLEVEL%
ECHO ERRORLEVEL IS : %MAKELEVEL%

SET PASS_TARGET=RH850
make -f makefile_RH850 all
SET MAKELEVEL=%ERRORLEVEL%
ECHO ERRORLEVEL IS : %MAKELEVEL%
:: Prevent the possibly corrupted output file from getting used in case of error
del target\Basic.out

call combine_RH850.bat
SET MAKELEVEL=%ERRORLEVEL%
ECHO ERRORLEVEL IS : %MAKELEVEL%

:end
::########### END OF BUILD SYSTEM UNCHANGEABLE AREA ##################

::/***************************************************************************************************
::Change Log *****************************************************************************************
::***************************************************************************************************/
::/**-------------------------------------------------------------------------------------------------
::#$Log: Shell.bat  $
::#Revision 1.5 2010/09/23 21:37:52CEST Yang, Yang (g16671)
::#integrate CP58840:1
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
