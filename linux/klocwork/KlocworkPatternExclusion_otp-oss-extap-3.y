# *****************************************************************************
# *
# *   (c) 2019 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: KlocworkPatternExclusion_otp-1.y
# *
# *   Description: List of patterns to be excluded from analysis and reports
# *
# *****************************************************************************
**/conftest*
# [zli]
**/ztest*
# [openssl]
**/crypto/x509v3/v3err.c
**/ssl/methods.c
# plugin.c is a temporal file created by configure.ac to test the dl capabilities
**/package/opensource/glib/plugin.c
# [CMake]
**/CMakeTmp/**
# Toolchain repositories
**/release-host/**
**/release-toolchain/**
