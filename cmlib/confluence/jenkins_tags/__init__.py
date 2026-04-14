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
# * Filename:   jenkins_tags/__init__.py
# *
# * Description:    Prints the information about the jenkins tags present in the nodes
# *
# ******************************************************************************
"""
HEADER = """<tr>
            <th>Label</th>
            <th>Count</th>
            <th>Nodes</th>
        </tr>
    """

ROW_TEMPLATE = """
    <tr>
        <td><a href="{jenkins}/label/{label}/">{label}</a></td>
        <td>{count}</td>
        <td>{nodes}</td>
    </tr>
"""

LABEL_TAG = '''<span>
    <ac:structured-macro ac:macro-id="84d8b39a-e77e-4fc2-b1f8-2bc9c3bd9f08" ac:name="status" ac:schema-version="1">
    <ac:parameter ac:name="colour">{color}</ac:parameter>
    <ac:parameter ac:name="title">{title}</ac:parameter>
    </ac:structured-macro>
</span>'''

LINE_ENDING = '\r\n'
