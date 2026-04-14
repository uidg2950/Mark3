#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *           artifact_storage.py
# *
# * Description:
# *          This script is intended to download a file from an url
# *           and store it to a local drive.
# *
# * Revision History:
# *
# * CQ#    Author           Date          Description of Change(s)
# * -----  -------------    ----------    -------------------------------------
# *        A. Quintero      02/12/2015    init version
# *        A. Quintero      02/12/2015    now storing warnings!
# *        A. Quintero      12/11/2015    now storing build configuration!
# *****************************************************************************
"""

import sys
import os.path
from urllib import request
from urllib import error

from cmlib.jenkins.query import JenkinsAPI
from cmlib.util import util

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    # command line arguments
    release = sys.argv[1]  # e.g: Vehicle_Micro/1.0
    baseline_name = sys.argv[2]  # e.g: BOLERO_PLATFORM_V01.06.09_MERGE04
    build_log_url = sys.argv[3]  # e.g: http://zud1080g:8080/job/PLATFORM_APPS_BUILD_TEST/101/
    what_to_save = sys.argv[4]  # log || warnings

    release = release.split('/')[0]
    what_to_save = what_to_save.split(",")
    the_dictionary = {'log': {'extension': '_build.log', 'url': 'consoleText'},
                      'warning': {'extension': '_warnings.log', 'url': 'parsed_console/logwarningLinks.html'}}

    for what in what_to_save:
        filename = "{0}{1}".format(baseline_name, the_dictionary[what]['extension'])  # pattern

        if build_log_url[-1] == "/":
            artifact_url = build_log_url + the_dictionary[what]['url']
        else:
            artifact_url = build_log_url + "/" + the_dictionary[what]['url']

        util.header("SAVING {0} LOG".format(what))
        print("FETCH ARTIFACT [{0}] FROM: {1}".format(what, artifact_url))
        # RELEASE FOLDER
        release_dir = os.path.join(docdir, release)
        util.createdir(release_dir)
        baseline_dir = os.path.join(release_dir, baseline_name)
        util.createdir(baseline_dir)
        filename_path = os.path.join(baseline_dir, filename)
        try:
            print("SAVING ARTIFACT [{0}] TO: {1}".format(what, filename_path))
            with JenkinsAPI(initialize=False) as jenkins_query:
                # Output goes nowhere, we only need the opener object to reuse
                # the cookies.
                jenkins_query.get_plain_file(artifact_url)
                request.urlretrieve(artifact_url, os.path.realpath(filename_path))
        except error.HTTPError:
            print("Unable to fetch {}".format(artifact_url))


if __name__ == '__main__':
    main()
