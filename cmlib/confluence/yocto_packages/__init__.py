#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:   yocto_packages/__init__.py
# *
# * Description:    Tracks the packages installed by the vanilla builds
# *
# ******************************************************************************
"""
HEADER = """<tr>
            <th>Packages</th>
            <th>Version</th>
        </tr>
    """

ROW_TEMPLATE = """
    <tr>
        <td>{name}</td>
        <td>{version}</td>
    </tr>
"""
