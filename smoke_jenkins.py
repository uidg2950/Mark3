#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: smoke_jenkins.py
# *
# * Description: Smoke test to communicate with jenkins
# *
# *****************************************************************************
"""
import sys
import codecs
import urllib

from cmlib.util import util
from cmlib.jenkins.query import JenkinsAPI

# Command-line arguments
artifact_url = sys.argv[1]

util.header2('Testing Jenkins connection')
with JenkinsAPI() as jenkins_query:
    # Output goes nowhere, we only need the opener object to reuse
    # the cookies.
    jenkins_query.get_plain_file(artifact_url)
    output = urllib.request.urlopen(artifact_url).read()

for line in codecs.decode(output, 'utf-8', 'ignore').splitlines():
    print(line)
