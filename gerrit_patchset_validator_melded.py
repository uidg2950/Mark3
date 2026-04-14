#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2018 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     gerrit_patchset_validator_melded.py
# *
# * Description: Generates a melded report from individual child-job's reports
# *              (.review files) and determines the final verdict calculated
# *              from individual results (.properties files).
# *
# *****************************************************************************
import os
import sys

from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.review import ReviewInput
from cmlib.util import util
import os.path

# Prepare environment
try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

# Command line arguments
change_id = sys.argv[1] # From git/Gerrit
revision = sys.argv[2]  # From git/Gerrit
variants = sys.argv[3]  # CSV of expected variants/launched jobs (ex. TVIP_VUC_RH850_CI,TVIP_VUC_RH850_GDCM_F1K_CI)

# Sanitize inputs
variants = variants.split(",")

# Default Values
message = '\n'
verified = util.PLUS_ONE

# Environment entries
job_name = util.get_job_name()

try:
    build_log = os.environ['BUILD_URL']
    build_retrigger_url = "{}gerrit-trigger-retrigger-this".format(build_log)
except KeyError:
    build_log = ''
    build_retrigger_url = ''
    util.warning('BUILD_URL not found in the environment')

# Report all available info from generated reports even if marked as failed
util.header2('Create melded report from parallel executions')
for variant in variants:
    review_file = '{}.review'.format(variant)
    message += '\n\n# Variant [{}] : '.format(variant)
    data = ''
    if not os.path.isfile(review_file):
        util.warning('{} not found in workspace'.format(review_file), error=True)
        message += '\n\tError: Unable to get resume for this variant. Refer to build logs.\n'
    else:
        with open(review_file, 'r') as review_file:
            data = review_file.read()
        if data:
            message += data
        else:
            util.warning('Unable to get resume for variant {}'.format(variant), erro=True)
            message += '\n\tError: Empty resume found for this variant. Refer to build logs.\n'

message += ' \n\n * Trigger another execution (ALL VARIANTS): {}'.format(build_retrigger_url)
print(message)

util.header2('Determine melded verdict from artifacts of launched jobs')
for variant in variants:
    properties_file = '{}.properties'.format(variant)
    if not os.path.isfile(properties_file):
        util.warning('{} not found in workspace'.format(properties_file))
        verified = util.MINUS_ONE
    else:
        properties = util.load_properties(properties_file)
        if properties and 'JOB_RESULTS' in properties:
            job_result = properties['JOB_RESULTS'].lower()
            print('{variant} : {job_result}'.format(variant=variant, job_result=job_result))
            if job_result != 'success':
                verified = util.MINUS_ONE
        else:
            verified = util.MINUS_ONE

print('verified : {}'.format(verified))

util.header2("Promote final verdict to master job")
verdict = 'success' if verified == util.PLUS_ONE else 'failed'
properties_text='JOB_RESULTS=' + verdict + '\n'
properties_filename = '{}.properties'.format(job_name)
util.text_to_file(properties_filename, properties_text, 'w+')

# Query against buic-scm
util.header2('Wrap metadata to send melded report and set Gerrit review')
gerrit_command = GerritCommand()
gerrit_changes = gerrit_command.query_changes(change_id=change_id, flags=['ALL_REVISIONS'])

gerrit_review = gerrit_changes[0]           # If not direct match use the newest one
for gerrit_change in gerrit_changes:        # If multiple revision are present
    if revision in gerrit_change.revisions: # choose the one which matches the revision
        gerrit_review = gerrit_change

review_branch = gerrit_review.branch
review_package = gerrit_review.project

labels = {"Verified": verified}
review_input = ReviewInput(message, labels)
review_info = gerrit_command.set_review(change_id, review_package, review_branch, revision, review_input)
print("Verdict: ", review_info)
