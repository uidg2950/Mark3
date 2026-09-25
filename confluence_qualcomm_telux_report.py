#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *           confluence_qualcomm_telux_report.py
# *
# * Description:
# *           Query MongoDB collections and report it into confluence
# *
# *****************************************************************************
"""
from pymongo import MongoClient

from cmlib.confluence.telux_version import HEADER, ROW_TEMPLATE
from cmlib.confluence.util import write_confluence
from cmlib.util.util import header2, html_template, confluence_css_style
from cmlib.util.util import mongo_server


def main():
    """ Entry Point

    :return:
    """
    # Get information from project manifest
    client = MongoClient(mongo_server)
    data_base = client['baselines_report']

    lines = ""
    telux_versions = dict()
    for release_id in data_base.list_collection_names():
        collection = data_base[release_id]

        for baseline in collection.find().sort("TIMESTAMP"):
            telux_version = baseline.get('TELUX_VERSION')
            if telux_version and telux_version not in ["UNKOWN", "UNKNOWN"]:
                otp_baseline = baseline.get('OTP_VERSION')

                if telux_version not in telux_versions:
                    telux_versions.update({telux_version: set()})

                # Append the baseline using it
                telux_versions[telux_version].add(otp_baseline)

    for telux_version, baselines in sorted(telux_versions.items(), reverse=True):
        baselines_str = ' '.join('<div>{}</div>'.format(b) for b in baselines)
        my_args = {
            'telux': telux_version,
            'baseline': baselines_str,
        }
        lines += ROW_TEMPLATE.format(**my_args)

    header2('Writing to confluence')
    confluence_page = 'Telux Versions'
    html_content = html_template.format(header=HEADER, rows=lines, style=confluence_css_style)
    write_confluence(confluence_page, html_content, parent_page='Baselines')


if __name__ == '__main__':
    main()
