#!/usr/bin/python
'''
# *****************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     get_baseline_evidence.py
# *
# * Description:  This python file generates gets information for
# *               the baselines provided related to the specified
# *               CAS_TARGET_HW and creates an individual evidence file
# *               per baseline found.
# *
# *****************************************************************************
'''

import os
import sys
import urllib
import urllib.request

from cmlib.util import util, sanitize, shared_drive
from cmlib.util.manifest import Repository
from cmlib.util.git import get_branches, get_latest_commit

def verify_url(href):
    '''
    :param href: URL to be verified
    The purpose of this is to check if the specified url exists.
    '''
    try:
        urllib.request.urlopen(href)
        print("{} exists!".format(href))
    except urllib.error.HTTPError as httperr:
        if str(httperr.code) == "404":
            util.debug("Error {}".format(httperr.code))
            print("{} not available".format(href))
        elif str(httperr.code) == "401":
            #URL exists but access unauthorized
            print("{} exists!".format(href))
        else:
            util.debug("Error: {}:{}".format(httperr.code, httperr.reason))
            print("{} to be verified.".format(href))
    except urllib.error.URLError as urlerr:
        util.debug("Error: {}".format(urlerr.reason))
        util.debug("{} to be verified.".format(href))
    except ValueError as valerr:
        util.debug("Error: {}".format(str(valerr)))
        util.debug("{} to be verified.".format(href))
    except TypeError as typeerr:
        util.debug("Error: {}".format(str(typeerr)))
        util.debug("{} to be verified.".format(href))
#end verify_url

try:
    BUIDIR = os.environ['BUIDIR']
    SRCDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

PROJECT = 'otp'
REMOTE_BRANCH_PREFIX = 'origin/'
GERRIT_HOST = util.gerrit_host
GERRIT_PORT = util.gerrit_https_port
RELEASE_LINK = 'https://{host}:{port}/gitweb?p={rel_name}.git;a=commit;h={commit}'
EVIDENCE_TEXT = '''
{baseline} binaries can be downloaded from:
{RELEASE_LINK}
'''
SAVE_DIR = os.path.join(DOCDIR, r'baseline_reports')
SAVE_DIR = sanitize.sanitizePath(SAVE_DIR)

def main():
    """

    :return:
    """
    # Command-line arguments
    cas_target_hw = sys.argv[1]
    otp_baselines = sys.argv[2]

    release_name = 'p1/project/{}/release-{}'.format(PROJECT, cas_target_hw)

    util.header("Downloading release folder")
    otp_repo = Repository('release-{}'.format(cas_target_hw), release_name)

    otp_repo.download_manifest()

    otp_baselines = otp_baselines.split(',')
    #REPO_DIR = otp_repo.git_dir.split('/.git')[0]
    util.debug("Getting remote branches")
    branches = get_branches(otp_repo.git_dir, remote=True)
    baselines = [x[2] for x in branches]

    util.header("Scanning baselines!")
    for baseline in otp_baselines:
        remote_baseline = "{}{}".format(REMOTE_BRANCH_PREFIX, baseline)
        util.header2("Checking {}".format(baseline))
        if remote_baseline in baselines:
            util.debug("{} found! getting information!".format(baseline))
            baseline_latest_commit = get_latest_commit(release_name, baseline)
            util.debug("Baseline commit: {}".format(baseline_latest_commit))
            baseline_link = RELEASE_LINK.format(host=GERRIT_HOST, port=GERRIT_PORT, \
                rel_name=release_name, commit=baseline_latest_commit)
            verify_url(baseline_link)
            baseline_evidence_text = EVIDENCE_TEXT.format(baseline=baseline, \
                RELEASE_LINK=baseline_link)
            print('*' * util.width2)
            print(baseline_evidence_text)
            print('*' * util.width2)
            baseline_filename = "{}_download.txt".format(baseline)
            if not os.path.exists(SAVE_DIR):
                print("Creating directory {0}".format(SAVE_DIR))
                os.mkdir(SAVE_DIR)
            baseline_file = os.path.join(SAVE_DIR, baseline_filename)
            with open(baseline_file, 'w') as mybaselinefile:
                mybaselinefile.write(baseline_evidence_text)
            publish_location = os.path.realpath(baseline_file)
            util.debug("baseline evidence generated: " + publish_location)
            publish_location = publish_location.replace('/', '\\')
            publish_location = publish_location.replace(r'\u01\app', \
                r'\\{}'.format(shared_drive))
            print("Document saved to: {0}".format(publish_location))

        else:
            util.debug("{} not found! Skipping!".format(baseline))
        #end if remote_baseline
    #End for baseline
#End main

if __name__ == '__main__':
    main()
