#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2024 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     rn_rrr_update.py
# *
# * Description:  This python script updates the release notes stored at
# *               sharedrive to add the RRR veredict and the list of known
# *               issues (Currently only working with FERMI release notes)
# *
# *               Be sure to replace the timestamp sufix of the file to be
# *               updated with either "RN" or "RN_EB", according to the variant
# *
# *               e.g.: "TP_FERMI_LE2.1_AP_5_G_V00.01.18.31_CW36.2_RN.mht"
# *
# *****************************************************************************

import sys
import os
from cmlib.confluence.util import get_page_title
from cmlib.jira.query import Query
from cmlib.documents.release_notes_combined_tp import get_rrr_issue_list_text, tp_rn_doc, \
    rrr_verdict_template, rrr_known_issues_template
from cmlib.util import util
from cmlib.util.rn_utils import gen_anchord
from cmlib.util.sanitize import sanitizeString, sanitizePath

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

if len(sys.argv) < 4:
    raise BaseException("ERROR: Not enough parameters")

otp_release_id = sys.argv[1]        # e.g. otp-sa515m-le-2-1-3.y
otp_baseline = sys.argv[2]          # e.g. otp-sa515m-le-2-1-3.1.18.31
rrr_page_url = sys.argv[3]          # Make sure to include Page's ID with the link
version_variant = sys.argv[4]       # e.g. vector / eb

SHAREDRIVE_FOLDER = "TP_HIGH"

# Document insertion points
RRR_VERDICT_INSERTION = '<!-- CM_INSERT_POINT_RRR_VERDICT -->'
RRR_ISSUES_INSERTION = '<!-- CM_INSERT_POINT_RRR_ISSUES -->'

rn_dir = ""
rel_baseline = ""
verdict_string = ""
rrr_blockers_list = []

jira_variant = {
    "otp-sa515m-le-2-1-3.y":"Fermi_AP_5G",
    "otp-sa415m-3.y":"Fermi_AP_4.5G"
}

util.header("GETTING RRR VERDICT...")
rrr_page_id = rrr_page_url.split('pageId=')[-1]

try:
    int(rrr_page_id)
except:
    raise BaseException("URL or Page ID not valid: {}".format(rrr_page_id))

rrr_page_title = get_page_title(rrr_page_id)

if not rrr_page_title:
    raise BaseException('Page Title not found')

rel_baseline = sanitizeString(rrr_page_title.split(" ")[0])
verdict_string = sanitizeString(rrr_page_title.split("-")[-1].title())

util.debug('Baseline Tag = {}'.format(rel_baseline))
util.debug('RRR Verdict = {}'.format(verdict_string))

util.header("CHECKING IF RELEASE NOTES EXIST")
baseline_dir = os.path.join(docdir, SHAREDRIVE_FOLDER, rel_baseline)
baseline_dir = sanitizePath(baseline_dir)

if not os.path.exists(baseline_dir):
    raise BaseException('Directory not found: {}'.format(baseline_dir))

util.debug("Directory found: {}".format(baseline_dir))

if version_variant == 'eb':
    variant_sufix = 'RN_EB'
else:
    variant_sufix = 'RN'

rn_dir = os.path.join(baseline_dir, r"{0}_{1}.mht".format(rel_baseline, variant_sufix))
rn_dir = sanitizePath(rn_dir)

if not os.path.exists(rn_dir):
    raise BaseException('Release Notes not found: {}'.format(rn_dir))

util.debug("Release Notes found: {}".format(rn_dir))

util.header2("LOADING RELEASE NOTES")
HTP_rn = tp_rn_doc(rn_dir, otp_release_id)

util.header2("UPDATING RELEASE NOTES")
util.debug("Inserting Verdict: {}".format(verdict_string))
rrr_page_anchord = gen_anchord(rrr_page_url.replace("=", "=3D"), rrr_page_title)
rrr_verdict_text = rrr_verdict_template.format(rrr_verdict=verdict_string,
                                               rrr_page_anchord=rrr_page_anchord)
HTP_rn.insert_text(rrr_verdict_text, RRR_VERDICT_INSERTION)

if (verdict_string == "Engineering Build"):
    util.header2("GETTING RRR ISSUES")
    util.debug("Jira Query")
    jira_querier = Query()

    if not jira_querier.client:
        util.debug("Connection to Jira could not be established")
    else:
        rrr_blocker_tickets = jira_querier.get_rrr_blockers(jira_variant[otp_release_id])
        if not rrr_blocker_tickets:
            util.debug("No tickets found")
        else:
            for blocker_ticket in rrr_blocker_tickets:
                rrr_blockers_list.append(sanitizeString(blocker_ticket.get_display()))

            rrr_blockers_list_text = get_rrr_issue_list_text(rrr_blockers_list)
            rrr_issues_text = rrr_known_issues_template.format(issues=rrr_blockers_list_text)
            util.header3("Inserting list of Blockers...")
            HTP_rn.insert_text(rrr_issues_text, RRR_ISSUES_INSERTION)

util.header2("RELEASE NOTES UPDATED")

util.header("SAVING DOCUMENT")
save_to = os.path.join(baseline_dir, r"{0}_{1}_updated.mht".format(rel_baseline, variant_sufix))
HTP_rn.save_template(save_to)
