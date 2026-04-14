# *****************************************************************************
# *
# *   (c) 2019-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: KlocworkPatternExclusion_otp-sa415m-sop3-3.y
# *
# *   Description: List of patterns to be excluded from analysis and reports
# *
# *****************************************************************************
**/conftest*
**/CMakeTmp/**
**/release/fs/devel/**
**/release-toolchain/**
# [conti-flash-scrub]
**/flash_scrub_config.cpp
# [conti-health-monitor]
**/ActionPlugin.cpp
**/ActionThread.cpp
**/HealthMonitorCfg.cpp
**/HealthMonitorMain.cpp
**/HealthMonitorService.cpp
**/MonitoringPlugin.cpp
**/ProcCpuMemMonitoring.cpp
**/RamMonitoring.cpp
**/RebootNode.cpp
**/LogProcStats.cpp
**/OutputSet.cpp
**/OutputBase.cpp
**/OutputBinaryFile.cpp
**/OutputTextFile.cpp
**/PeriodicTrigger.cpp
**/DeserializeBinaryLogProcStats.cpp
**/FsSpaceMonitoring.cpp
# [conti-v2x-apps]
**/Apps_data.c
# [ignore] # Reflect ignore path pattern in KW modules
**/opensource/**
**/test-applications/**
**/test/**
**/tests/**
**/tst/**
**generated**
**CMakeCXXCompilerId.cpp
**CMakeCCompilerId.c
**/conti-tools/**
**/conti-apitester/**
**/tpnp_**
**opensource/linux/**
