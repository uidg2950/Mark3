#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2022 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:   cm_packages/__init__.py
# *
# * Description:    Prints the information about the Continental Packages and
# *                 Opensource Packages used in Fermi Releases.
# *
# ******************************************************************************
"""
HEADER_CONTI_PKGS = """<tr>
            <th>Package</th>
            <th>Link</th>
            <th>Description</th>
            <th>Package Owners</th>
        </tr>
    """

ROW_TEMPLATE_CONTI_PKGS = """
    <tr>
        <td>{package}</td>
        <td>{link}</td>
        <td>{description}</td>
        <td>{owners}</td>
    </tr>
"""

HEADER_OSS_PKGS = """<tr>
            <th>Package</th>
            <th>Description</th>
            <th>Versions</th>
        </tr>
    """

ROW_TEMPLATE_OSS_PKGS = """
    <tr>
        <td>{package}</td>
        <td>{description}</td>
        <td>{versions}</td>
    </tr>
"""

LINE_ENDING = '\r\n'
