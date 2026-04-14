#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     gerrit_efs_validator.py
# *
# * Description:
# *
# *****************************************************************************
import os
import sys
import glob

from cmlib.review.util import HEADLINE
from cmlib.util import util
from cmlib.util.util import execute_cmd, jenkins_host

review_type = sys.argv[1]
revision = sys.argv[2]
gerrit_change_number = sys.argv[3]
gerrit_patchset_number = sys.argv[4]
gerrit_branch = sys.argv[5]
build_log = sys.argv[6]
init_log = sys.argv[7]
gerrit_refspec_number = sys.argv[8]
release_id = sys.argv[9]

if release_id == "otp-1.y":
    chipset = "mdm9x15"
    if "LEGACY" in init_log:
        build_job = "HTP_MODEM_1Y_EFS_LEGACY_BUILD"
    else:
        build_job = "HTP_MODEM_1Y_EFS_BUILD"

elif release_id == "otp-mdm9x28-2.y":
    chipset = "mdm9x28"
    build_job = "HTP_MODEM_MDM9X28_2Y_EFS_BUILD"

build_token = build_job.replace("_", "-")
gerrit_host = util.gerrit_url
link_branch = r"{}/gitweb?p=p1%2Fpackage%2Fqualcomm%2Fqcom-{}-modem-efs-bin.git;a=shortlog;h=refs%2Fheads%2F{}".format(gerrit_host, chipset, gerrit_branch)


try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

# Review defaults
verified = 0
code_review = 0
gerrit_server = 'buic-scm'
previous_job = build_log.split('/')[-3]

util.header(HEADLINE)
message = '{head}'.format(head=HEADLINE)

image_url = '/'.join([util.publish_url, 'builds', 'DSU', previous_job])
image_url = '/'.join([image_url, str(gerrit_change_number), str(gerrit_patchset_number)])
image_path = '/'.join([buidir, 'DSU', previous_job])
image_path = '/'.join([image_path, str(gerrit_change_number), str(gerrit_patchset_number)])

if review_type == 'change-merged':
    trigger_url = 'http://{}:8080/job/Telematics/job/{}/buildWithParameters?token={}'.format(jenkins_host, build_job, build_token)
    trigger_url = '&'.join([trigger_url, "GERRIT_REFSPEC="+str(gerrit_refspec_number)])
    trigger_url = '&'.join([trigger_url, "GERRIT_CHANGE_NUMBER="+str(gerrit_change_number)])
    trigger_url = '&'.join([trigger_url, "GERRIT_PATCHSET_NUMBER="+str(gerrit_patchset_number)])
    trigger_url = '&'.join([trigger_url, "GERRIT_PATCHSET_REVISION="+str(revision)])
    message += ' \n\n Automated verification:'
    message += ' \n\n * Merged image: {}'.format(link_branch)
    message += ' \n Build a new image :'
    message += '  \n   {}'.format(trigger_url)

elif review_type == 'patchset-created':
    retrigger_url = "{}gerrit-trigger-retrigger-this".format(init_log)

    message += ' \n\n * Build Log: {}{type}'.format(build_log, type='consoleFull')
    message += ' \n\n * Trigger another build: {}'.format(retrigger_url)

    verified = util.MINUS_ONE
    verdict = 'FAILED'
    for path, dirs, files in os.walk(image_path):
        for f in files:
            if f.endswith('.mbn'):
                verified = util.PLUS_ONE
                verdict = 'PASSED'

    if verdict == 'PASSED':
        message += ' \n\n * Image: {}'.format(image_url)

    message += ' \n\n\n * SysInt verdict: {}'.format(verdict)
else:

    verdict = 'FAILED'
    for path, dirs, files in os.walk(image_path):
        for f in files:
            if f.endswith('.mbn'):
                verified = util.PLUS_ONE
                verdict = 'PASSED'

    if verdict == 'PASSED':
        message += ' \n\n * Image: {}'.format(image_url)

    message += ' \n\n\n * SysInt verdict: {}'.format(verdict)

review_cmd = r'''ssh {server} gerrit review -m '"{message}"' --code-review {review} --verified {verified} {patch}'''.format(server=gerrit_server, message=message, review=code_review, verified=verified, patch=revision)
output = execute_cmd(review_cmd)
