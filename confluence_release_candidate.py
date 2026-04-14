#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_release_candidate.py
# *
# * Description:
# *
# ******************************************************************************
"""
import os
import sys

from cmlib.confluence.util import write_confluence
from cmlib.util import util
from cmlib.util.util import publish_url

# Prepare environment
try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    # Command line arguments
    release_id = sys.argv[1]

    # Global variables

    # Main execution
    html_content_template = """<p>
      <ac:image>
        <ri:url ri:value="{publish_url}/scripts/release_candidates/{release}_latest.png"/>
      </ac:image>
    </p>
    """
    html_content = html_content_template.format(release=release_id, publish_url=publish_url)

    #
    # Confluence connection
    #
    util.header2('Writing to confluence')
    confluence_page = 'Qualcomm Baseline Information ({})'.format(release_id)
    write_confluence(confluence_page, html_content)


if __name__ == '__main__':
    main()
