"""
# ******************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:   telux_version/__init__.py
# *
# * Description:    Tracks changes in Confluence by a Gerrit hook
# *
# ******************************************************************************
"""
HEADER = """<tr>
            <th>Telux Version</th>
            <th>Baseline</th>
        </tr>
    """

ROW_TEMPLATE = """
    <tr>
        <td><b>{telux}</b></td>
        <td>{baseline}</td>
    </tr>
"""
