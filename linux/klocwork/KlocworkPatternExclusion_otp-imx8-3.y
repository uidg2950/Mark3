# *****************************************************************************
# *
# *   (c) 2019-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: KlocworkPatternExclusion_otp-imx8-3.y
# *
# *   Description: List of patterns to be excluded from analysis and reports
# *
# *****************************************************************************
**/conftest*
**/CMakeTmp/**
**/release/fs/devel/**
**/release-toolchain/**
**/test/**
**/tst/**
*generated*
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
