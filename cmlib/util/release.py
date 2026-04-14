#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: release_patterns.py
# *
# *   Revision History: Holds the regex to categorize releases
# *
# *****************************************************************************
"""
# Used to discriminate release lines
# This matches
# variant = (-\w+)?                     # optional variant, e.g.: ipth || rb
# sub-release = (.\d+){0,2}             # from zero to two sub-levels of release, e.g.: .13, .30.2
# ^otp[variant]-1[sub-release]\.y
import re

stable_releases = ['otp-mdm9x28-2.y']

edison_releases = re.compile(r'^otp(-\w+)?-1(.\d+){0,2}\.y')

bell_releases = re.compile(r"""(
                            otp-mdm9x28(?:-[\w\.\d]+)*-2(.\d+){0,2}\.y
                        |   otp-framework-2.y)
""", flags=re.VERBOSE)

watson_releases = re.compile(r'otp-mdm9x50(?:-[\w\.\d]+)*-2(.\d+){0,2}\.y')

framework_releases = re.compile(r'otp-framework-2.y')

fermi_releases = re.compile(r"""
    otp-                    # Starts with otp
    (?:imx8|sa[45]15m)      # non-matching group imx8|sa415m|sa515m
    (?:-[\w\.\d]+)*         # non-matching group optional 'variant'
    -[23](?:.\d+)*          # starts with 2 or 3 followed by optional groups of digits and dots
    \.y                     # ends with .y
""", flags=re.VERBOSE)

fermi_tvip_releases = re.compile(r"""
    tvip_                    # Starts with tvip
    (?:microsar|tresos)      # followed by microsar or tresos
""", flags=re.VERBOSE)

deployment_releases = re.compile(r"""
    otp-                    # Starts with otp
    (?:mdm9x28|mdm9x50)     # non-matching group mdm9x28 or mdm9x50
    # (?:-[\w\.\d]+)*       # non-matching group optional 'variant'
    (?:-(aivc|sop)\d*)?     # variant (aivc and sop) supported
    -2(?:.\d+)*             # starts with 2 or 3 followed by optional groups of digits and dots
    \.y                     # ends with .y
""", flags=re.VERBOSE)

toolchain_releases = re.compile(r"""
    otp-                    # Starts with otp
    toolchain               # toolchain releases
    (?:-[\w\.\d+]+)         # non-matching group for chipset
    (?:-[\w\.\d]+)*         # non-matching group for 'variant'
    -\d+(?:.\d+)*           # starts with a number which represents the architecturish followed by v
    \.y                     # ends with .y
""", flags=re.VERBOSE)

sa415m_releases = re.compile(r"""
    otp-                    # Starts with otp
    (?:sa415m)              # non-matching group sa415m
    (?:-[\w\.\d]+)*         # non-matching group optional 'variant'
    -3(?:.\d+)*             # starts with 3 followed by optional groups of digits and dots
    \.y                     # ends with .y
""", flags=re.VERBOSE)

sa515m_releases = re.compile(r"""
    otp-                    # Starts with otp
    (?:sa515m)              # non-matching group sa515m
    (?:-[\w\.\d]+)*         # non-matching group optional 'variant'
    -3(?:.\d+)*             # starts with 3 followed by optional groups of digits and dots
    \.y                     # ends with .y
""", flags=re.VERBOSE)

imx8_releases = re.compile(r"""
    otp-                    # Starts with otp
    (?:imx8)                # non-matching group sa515m
    (?:-[\w\.\d]+)*         # non-matching group optional 'variant'
    -3(?:.\d+)*             # starts with 3 followed by optional groups of digits and dots
    \.y                     # ends with .y
""", flags=re.VERBOSE)

host_releases = re.compile(r"""
    otp-                    # Starts with otp
    (?:host)                # non-matching group host
    (?:-[\w\.\d]+)*         # non-matching group optional 'variant'
    -\d+(?:.\d+)*           # starts with digit followed by optional groups of digits and dots
    \.y                     # ends with .y
""", flags=re.VERBOSE)

stability_lines_releases = re.compile(r"""(
                            otp-mdm9x28(?:-[\w\.\d]+)*-2\.(50|64|69)\.[0-2]\.y
                        |   otp-mdm9x50-sop[1|2]?-2\.y)
""", flags=re.VERBOSE)
