#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:   change_merged/__init__.py
# *
# * Description:    Tracks changes in Confluence by a Gerrit hook
# *
# ******************************************************************************
"""
PAGE_TEMPLATE = """<div style="width: 100.0%;padding-top: 10.0px;">
                {style}
                <h2>{title}</h2>
                <p>
                    <strong>Status: <span style="color: rgb(255,0,0);">{total_issues}</span> issues open</strong>
                </p>
                <br />
                <table>
                    <thead>
                      <tr>
                        <th>Module</th>
                        <th>Owners</th>
                        <th>Issues</th>
                        <th>Issue IDs</th>
                      </tr>
                    </thead>
                    <tbody>
                        {td_rows}
                    </tbody>
                </table>
            </div>"""

ROW_TEMPLATE = """
            <tr>
                <td><b>{name}</b></td>
                <td>{owners}</td>
                <td>{count}</td>
                <td>{issue_ids}</td>
            </tr>
            """

RIGHT_SPAN_TEMPLATE = '<span style="float: right;">{}: <strong style="color: rgb(0,0,255);">{}</strong></span>'
