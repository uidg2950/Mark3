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
# * Filename:   heatmap/__init__.py
# *
# * Description:    Prints the information about the project heatmap
# *
# ******************************************************************************
"""
HEADER = """<tr>
            <th>Project</th>
            <th>Revision</th>
            <th>Release Count</th>
            <th>Count/Total</th>
        </tr>
    """

ROW_TEMPLATE = """
    <tr>
        <td>{project}</td>
        <td>{revision}</td>
        <td>{count}</td>
        <td>{ratio:.2f}</td>
    </tr>
"""

LINE_ENDING = '\r\n'
