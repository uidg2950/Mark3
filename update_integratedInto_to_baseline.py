#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     update_integratedInto_to_baseline.py
# *
# * Description:  This python file checks the tickets implemented in
# *               change-log.txt and updates their Free string C field
# *               with the current release.
# *
# * Pre_requisites: The change_log.txt for the corresponding release needs
# *                 to be created before the execution of this script and
# *                 the Integrated Into field of the ticket needs to be empty
# *                 or to contain the current release_id. Python version
# *                 required: 3.3-3.5
# *****************************************************************************
"""
import sys
import re
import os
from shutil import rmtree

from time import strptime

import cmlib.util.release
from cmlib.util.git import git_checkout, git_subject, git_fetch_tags, git_date
from cmlib.util.manifest import Repository
from cmlib.util.rn_utils import parse_change_log, date_from_change_log, prev_baseline_from_change_log
from cmlib.util import util
from cmlib.jira.query import Query
from cmlib.jira.util import jira_project, get_parents, move_ticket_to, get_item_from, get_ticket_list_name
from cmlib.jira.util import TICKET_FORMAT_PATTERN as jira_ticket_pattern
from cmlib.gerrit.query import fetch_merged_revs_by_ticket


def print_tickets(tickets):
    """

    @param tickets:
    @return:
    """
    aTicket = _empty = object()
    for aTicket in tickets:
        ticket_id = aTicket.get_display()
        ticket_synopsis = aTicket.get_summary()
        ticket_status = aTicket.get_status()
        ticket_fsc = ','.join(aTicket.get_free_string_c()) if aTicket.get_free_string_c() else ""
        ticket_type = aTicket.get_request_type()
        util.debug("{0}||{1}||{2}||Free string C: {3}||{4}".format(ticket_id, ticket_synopsis, ticket_status, ticket_fsc, ticket_type))
    if aTicket is _empty:
        print("No tickets to print")
# End print_tickets

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    # Command-line arguments
    otp_release_id = sys.argv[1]  # e.g. otp-1.y
    otp_baseline = sys.argv[2]  # e.g. otp-1.21.4.0

    # Reading optional parameter PREV_REL_DATE
    if len(sys.argv) > 3:
        PREV_REL_DATE = sys.argv[3]  # e.g. Wed Apr 24 06:43:29 UTC 2019
        try:
            previous_release_date = strptime(PREV_REL_DATE, "%a %b %d %H:%M:%S %Z %Y")
            date_selected = True
        except ValueError:
            util.warning("{} format unexpected. Ignoring it!".format(PREV_REL_DATE))
            date_selected = False
            PREV_REL_DATE = "-"
    else:
        PREV_REL_DATE = "-"
        date_selected = False

    # Fixed name resources
    otp_versions_file = "otp_versions.txt"
    git_change_log_file = "change-log.txt"
    modem_pkg_pattern = re.compile(r'qcom-mdm9x\d+.*-modem$', re.IGNORECASE)
    change_split_str = "<br/>\n "

    # Ticket categories
    tickets_to_update = []
    tickets_to_review = []  # tickets that may correspond to an older release or line
    updated_tickets = []  # tickets that were updated properly
    not_updated_tickets = []  # tickets that could not be updated
    tickets_ready = []  # tickets that already have the correct free_string_c
    not_in_db_tickets = []  # tickets not found in corresponding db
    tickets_invalid_type = []
    valid_tickets = []

    # Modem
    modem_release_id = util.get_modem_from_otp(otp_release_id)
    util.debug("modem_release_id: {}".format(modem_release_id))

    # Main execution
    util.header("GETTING SOFTWARE VERSIONS")
    MODEM_VERSION_NAME = "-"
    OTP_VERSION = "-"

    # Check for base document
    build_files_dir = os.path.join(DOCDIR, otp_release_id, otp_baseline)
    change_log_path = os.path.join(build_files_dir, git_change_log_file)
    if not os.path.exists(build_files_dir):
        raise FileNotFoundError('Build not found: {}'.format(build_files_dir))

    # In case of no changes, change log is empty and this execution should be skipped
    if os.path.getsize(change_log_path) == 0:
        util.header2("change-log file is empty")
        sys.exit(0)

    # Checking versions file
    versions_path = os.path.join(build_files_dir, otp_versions_file)
    with open(versions_path) as versions_handler:
        versions = versions_handler.read()

        for version_name in versions.splitlines():
            if "NAD_CAS_MODEM_STRING" in version_name:
                MODEM_VERSION_NAME = (version_name.split("="))[1]
                continue
            elif "OTP_VERSION" in version_name:
                OTP_VERSION = (version_name.split("="))[1]
                continue
            elif ("PREV_REL_DATE" in version_name) and (PREV_REL_DATE == "-"):
                PREV_REL_DATE = (version_name.split("="))[1]
                continue

    OTP_VERSION_NUMBER = (OTP_VERSION.split("-"))[1]
    if "mdm9x" in OTP_VERSION_NUMBER:
        OTP_VERSION_NUMBER += "-" + (OTP_VERSION.split("-"))[2]

    print(r"""MODEM_VERSION={modem}
    OTP_VERSION={otp}
    PREV_REL_DATE={rel}
    """.format(modem=MODEM_VERSION_NAME, otp=OTP_VERSION, rel=PREV_REL_DATE))

    if MODEM_VERSION_NAME == "-":
        util.warning("Modem version not found or invalid. Disabling modem!")
        modem_release_id = None

    # Reading change-log.txt file
    util.header2("Reading date from continental-corporation.com")
    current_date = date_from_change_log(change_log_path).strip()
    print("current_date:", current_date)
    current_release_date = strptime(current_date, "%a %b %d %H:%M:%S %Z %Y")
    # End: # Reading change-log.txt file

    if not date_selected:
        previous_release_date = strptime(PREV_REL_DATE, "%a %b %d %H:%M:%S %Y %z")
        util.header2("Reading previous baseline from continental-corporation.com")
        previous_baseline_raw = prev_baseline_from_change_log(change_log_path)
        previous_baseline = previous_baseline_raw.split(' ')[3]
        print("Previous_baseline: {}".format(previous_baseline))

        if otp_release_id in cmlib.util.release.stable_releases and '-devel-' not in previous_baseline:
            util.debug('Previous baseline {} comes from rc; getting source daily build...'.format(previous_baseline))

            util.header2("Getting information for otp manifest")
            otp_project = otp_release_id.split("-")[0]
            manifest_folder = 'manifest'
            manifest_name = 'p1/project/{0}/{1}'.format(otp_project, manifest_folder)
            otp_repo = Repository(manifest_folder, manifest_name)
            otp_repo.download_manifest()

            util.debug("Getting {} info.".format(previous_baseline))
            repo_dir = otp_repo.git_dir.split('/.git')[0]
            git_checkout(otp_repo.git_dir, previous_baseline, tree=repo_dir)

            previous_baseline_text = git_subject(otp_repo.git_dir)

            if previous_baseline_text.lower().startswith('promotion of'):
                previous_daily_baseline = previous_baseline_text.split(' ')[-1].strip()
                util.debug("{} generated from {}".format(previous_baseline, previous_daily_baseline))

                util.debug("Getting {} info.".format(previous_daily_baseline))
                git_fetch_tags(otp_repo.git_dir)
                git_checkout(otp_repo.git_dir, branch=None, tag=previous_daily_baseline, tree=repo_dir)

                previous_daily_text = git_subject(otp_repo.git_dir)

                if previous_daily_text.startswith(previous_daily_baseline):
                    util.debug("{} found; getting it's commit date".format(previous_daily_baseline))
                    PREV_REL_DATE = git_date(otp_repo.git_dir).strip()
                    previous_release_date = strptime(PREV_REL_DATE, "%a %b %d %H:%M:%S %Y %z")
                else:
                    util.debug("{} not found in {}: Using {} from {} instead".format(previous_daily_baseline, previous_daily_text, PREV_REL_DATE, previous_baseline))

            else:
                util.debug("Daily build not found in commit: {}".format(previous_baseline_text))
            util.debug("Using {} as previous date!".format(PREV_REL_DATE))

            util.debug("Removing {}".format(otp_repo.git_dir))
            try:
                rmtree(repo_dir)
            except:
                util.warning("There was an error trying to remove {}. Skipping!".format(repo_dir))

        else:
            util.debug('Previous baseline date :{}'.format(PREV_REL_DATE))
    else:
        util.debug('User defined date: {}'.format(PREV_REL_DATE))

    util.header("READING ALL INCLUDED CHANGES FROM continental-corporation.com")
    change_doc_list = parse_change_log(change_log_path, otp_baseline)

    conti_change_doc_list = []
    external_change_doc_list = []

    # Getting all the internal tickets from the change-log file
    for a_change in change_doc_list:
        # Processing change log parsed
        ticket_name = a_change[2]
        ticket_name = re.sub('[^a-zA-Z0-9#_,\s\-]+', '', ticket_name)
        ticket_name = re.split('[\s]+', ticket_name)
        # ticket_date = a_change[0] leaving as reference
        # ticket_head = a_change[3] leaving as reference
        ticket_pkg = a_change[4]
        ticket_auth = a_change[5]
        ticket_task = a_change[6]
        # ticket_notes = a_change[7] leaving as reference

        # TODO: change 'in' for a RegEx
        if "conti" in ticket_auth.lower() or ticket_name[-1]:  # author with conti email
            # Internal ticket
            if len(ticket_name) > 1:
                for a_ticket in ticket_name:
                    single_ticket = {}
                    single_ticket['ticket'] = a_ticket
                    single_ticket['pkg'] = ticket_pkg
                    single_ticket['task'] = ticket_task
                    conti_change_doc_list.append(single_ticket)
                    util.debug("Adding {0}".format(single_ticket))
            elif ticket_name:
                if ticket_name[-1]:
                    new_ticket = {}
                    new_ticket['ticket'] = ticket_name[-1]
                    new_ticket['pkg'] = ticket_pkg
                    new_ticket['task'] = ticket_task
                    conti_change_doc_list.append(new_ticket)
                    util.debug("Adding {0}".format(new_ticket))
                else:
                    print('Not including commit without id: ', ticket_task)
        else:
            external_change_doc_list.append(a_change)
    # End for a_change

    # Looking into Jira
    util.header('Jira stuff for {}'.format(jira_project))
    jira_querier = Query()

    util.header2("Tickets from change-log.txt")
    for a_ticket in conti_change_doc_list:
        pkg_name = a_ticket['pkg'].split('/')[-1]
        change_id = a_ticket['task'].split(change_split_str)[-1]
        change_id = change_id.split(":")[-1].strip()
        prospect = {'ticket': a_ticket['ticket'], 'pkg': a_ticket['pkg'], 'change_id': change_id}

        util.header3("Analyzing {} for {} package and {} change-id".format(a_ticket['ticket'], pkg_name, change_id))
        if prospect not in valid_tickets:
            # ticket may not been processed yet
            if jira_ticket_pattern.match(a_ticket['ticket']):
                baselines = [{otp_release_id: otp_baseline}]
                if modem_release_id and modem_pkg_pattern.match(pkg_name):
                    # To be processed for both otp and modem
                    baselines.append({modem_release_id: MODEM_VERSION_NAME})

                for aBaseline in baselines:
                    for release, baseline in aBaseline.items():
                        util.debug("Analyzing {} for {}/{}".format(a_ticket['ticket'], release, baseline))
                        util.debug("Verifying if analyzed before")
                        ticket_analyzed, old_ticket_type = get_ticket_list_name(a_ticket['ticket'], tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review)
                        if ticket_analyzed:
                            util.debug("{} analyzed as {}".format(a_ticket['ticket'], old_ticket_type))
                        else:
                            util.debug("{} not found in analyzed tickets.".format(a_ticket['ticket']))

                        if old_ticket_type != "invalid":
                            if ticket_analyzed:
                                myresult = jira_querier.analyze_integrated_into(ticket_analyzed, release, baseline, aNew=False)
                            else:
                                myresult = jira_querier.analyze_integrated_into(a_ticket['ticket'], release, baseline)

                            if myresult['tickets_invalid_type']:
                                if old_ticket_type == "":
                                    tickets_invalid_type.append(myresult['tickets_invalid_type'])
                                else:
                                    util.warning("Unexpected {} previously {} now {}".format(a_ticket['ticket'], old_ticket_type, "invalid"))
                            elif myresult['tickets_to_update']:
                                to_update = myresult['tickets_to_update']
                                if old_ticket_type == "ready":
                                    tickets_ready, tickets_to_update = move_ticket_to(to_update, tickets_ready, tickets_to_update)
                                    util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline))
                                elif old_ticket_type == "to_review":
                                    tickets_to_review, tickets_to_update = move_ticket_to(to_update, tickets_to_review, tickets_to_update)
                                    util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline))
                                elif old_ticket_type == "to_update":
                                    for n, aTicket in enumerate(tickets_to_update):
                                        if to_update.get_display() == aTicket.get_display():
                                            int_into = to_update.get_free_string_c()
                                            tickets_to_update[n].set_free_string_c(int_into)
                                    util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline))
                                elif old_ticket_type == "":
                                    tickets_to_update.append(to_update)
                                    util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline))
                                else:
                                    util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                            elif myresult['tickets_ready']:
                                ready = myresult['tickets_ready']
                                if old_ticket_type == "":
                                    tickets_ready.append(ready)
                                    util.debug("Ticket {} ready for {}".format(ready.get_display(), baseline))
                                elif old_ticket_type in ["ready", "to_review", "to_update"]:
                                    util.debug("Ticket {} ready for {}".format(ready.get_display(), baseline))
                                else:
                                    util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                            elif myresult['tickets_to_review']:
                                to_review = myresult['tickets_to_review']
                                util.debug("Verifying {}-{}-{}".format(a_ticket['ticket'], a_ticket['pkg'], change_id))
                                gerrit_reviews = fetch_merged_revs_by_ticket(a_ticket['ticket'])
                                if gerrit_reviews:
                                    util.debug("Reviews for {}".format(a_ticket['ticket']))
                                    to_be_updated = False
                                    for aReview in gerrit_reviews:
                                        # util.debug("Review: {}".format(aReview))
                                        util.debug("Review number: {}".format(aReview._number))
                                        util.debug("Review package: {}".format(aReview.project))
                                        if hasattr(aReview, 'submitted'):
                                            util.debug("Review submitted: {}".format(aReview.submitted))
                                        elif hasattr(aReview, 'updated'):
                                            util.debug("Review updated: {}".format(aReview.updated))
                                        else:
                                            util.warning("No merge date information available!")
                                        util.debug("Review change-id: {}".format(aReview.change_id))
                                        if aReview.project == a_ticket['pkg']:
                                            util.debug("Verifying |{}| vs |{}|".format(aReview.change_id, change_id))
                                            if aReview.change_id.startswith(change_id):
                                                # Date from gerrit does not specify timezone, adding it.
                                                if hasattr(aReview, 'submitted'):
                                                    review_date = "{} +0000".format(aReview.submitted[:26])
                                                elif hasattr(aReview, 'updated'):
                                                    review_date = "{} +0000".format(aReview.updated[:26])
                                                else:
                                                    util.debug("No review date time available, setting default date")
                                                    review_date = "1970-01-01 00:00:00.00000 -0600"
                                                util.debug("Verifying submitted date {} between {} and {}".format(review_date, PREV_REL_DATE, current_date))
                                                submitted_date = strptime(review_date, "%Y-%m-%d %H:%M:%S.%f %z")
                                                if previous_release_date < submitted_date < current_release_date:
                                                    util.debug("Ticket merged within release; can be updated")
                                                    # Appending new baseline
                                                    integrated_into = to_review.get_free_string_c()
                                                    if baseline not in integrated_into:
                                                        integrated_into.append(baseline)

                                                    to_review.set_free_string_c(integrated_into)
                                                    to_be_updated = True
                                                else:
                                                    util.debug("Skipping as commit out of date")
                                            else:
                                                util.debug("Skipping review as change-id does not match!")
                                        else:
                                            util.debug("Skipping review as pkg does not match")
                                    if to_be_updated:
                                        if old_ticket_type == "ready":
                                            tickets_ready, tickets_to_update = move_ticket_to(to_review, tickets_ready, tickets_to_update)
                                            util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline))
                                        elif old_ticket_type == "to_review":
                                            tickets_to_review, tickets_to_update = move_ticket_to(to_review, tickets_to_review, tickets_to_update)
                                            util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline))
                                        elif old_ticket_type == "to_update":
                                            for n, aTicket in enumerate(tickets_to_update):
                                                if to_review.get_display() == aTicket.get_display():
                                                    int_into = to_review.get_free_string_c()
                                                    if baseline not in int_into:
                                                        int_into.append(baseline)
                                                    tickets_to_update[n].set_free_string_c(int_into)
                                                    util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline))
                                        elif old_ticket_type == "":
                                            tickets_to_update.append(to_review)
                                            util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline))
                                        else:
                                            util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                                    else:
                                        # Ticket neeeds to be reviewed
                                        if old_ticket_type == "":
                                            tickets_to_review.append(to_review)
                                            util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline))
                                        elif old_ticket_type in ["to_review", "to_update"]:
                                            util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline))
                                        elif old_ticket_type == "ready":
                                            tickets_ready, tickets_to_review = move_ticket_to(to_review, tickets_ready, tickets_to_review)
                                            util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline))
                                        else:
                                            util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                                else:
                                    util.debug("No reviews found for {}".format(a_ticket['ticket']))
                                    if old_ticket_type == "":
                                        tickets_to_review.append(to_review)
                                    elif old_ticket_type in ["to_review", "to_update"]:
                                        util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline))
                                    elif old_ticket_type == "ready":
                                        tickets_ready, tickets_to_review = move_ticket_to(to_review, tickets_ready, tickets_to_review)
                                        util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline))
                                    else:
                                        util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                            elif myresult['not_in_db']:
                                not_in_db_tickets.append(myresult['not_in_db'])
                            if myresult['valid_tickets']:
                                valid_tickets.append(prospect)
                    # End for release, baseline
                # End for aBaseline
            else:
                util.debug("{} is not a Jira ticket.".format(a_ticket['ticket']))
                not_in_db_tickets.append(a_ticket['ticket'])
        else:
            util.debug("{} already analyzed for {}".format(a_ticket['ticket'], a_ticket['pkg']))

    util.header2("Base tickets:")
    print_tickets(tickets_to_update + tickets_ready)

    util.header2("Looking for Parents")
    look_for_parents = tickets_to_update + tickets_ready
    for aTicket in look_for_parents:
        aTicket_integrated = aTicket.get_free_string_c()
        if otp_baseline in aTicket_integrated:
            valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets = get_parents([aTicket], valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets, otp_release_id, otp_baseline, jira_querier)
        if modem_release_id and MODEM_VERSION_NAME in aTicket_integrated:
            valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets = get_parents([aTicket], valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets, modem_release_id, MODEM_VERSION_NAME, jira_querier)
    # End Looking for Parents

    util.header2("Looking for Parents of obtained Parents")
    base_ids = [x.get_display() for x in look_for_parents]
    sons_plus_parents_ids = [y.get_display() for y in tickets_to_update + tickets_ready]
    obtained_parents = []
    for parent in sons_plus_parents_ids:
        if parent not in base_ids:
            parent_ticket = get_item_from(parent, tickets_to_update + tickets_ready)
            obtained_parents.append(parent_ticket)

    util.header3("Obtained parents")
    print_tickets(obtained_parents)
    for aTicket in obtained_parents:
        aTicket_integrated = aTicket.get_free_string_c()
        if otp_baseline in aTicket_integrated:
            valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets = get_parents([aTicket], valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets, otp_release_id, otp_baseline, jira_querier)
        if modem_release_id and MODEM_VERSION_NAME in aTicket_integrated:
            valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets = get_parents([aTicket], valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets, modem_release_id, MODEM_VERSION_NAME, jira_querier)
    # End Looking for Parents of obtained Parents

    util.header2("Updating Jira tickets - Labels")
    # print_tickets(tickets_to_update)
    change = False
    for change in tickets_to_update[:]:
        theTicket = change.get_display()
        new_fsc = change.get_free_string_c()
        new_fsc_str = ''.join(new_fsc)
        util.debug("{0} is a Jira Ticket to be updated with: {1}".format(theTicket, new_fsc_str))
        tk_labels = jira_querier.get_ticket_labels(theTicket)
        tk_labels.append(new_fsc_str)
        if jira_querier.update_ticket_labels(theTicket, fsc=tk_labels):
            updated_tickets.append(change)
            util.debug("{0} Labels updated successfully".format(theTicket))
        else:
            not_updated_tickets.append(change)
            util.debug("{0} Labels could not be updated".format(theTicket))

        tickets_to_update.remove(change)
    if not change:
        print("No tickets to update")
    # end Jira updating tickets

    util.header("S U M M A R Y")

    util.header2("Tickets updated")
    print_tickets(updated_tickets)

    util.header2("Tickets NOT updated")
    print_tickets(not_updated_tickets)

    util.header2("Tickets already correct")
    print_tickets(tickets_ready)

    util.header2("Tickets that need to be reviewed")
    print_tickets(tickets_to_review)

    util.header2("Tickets with invalid types")
    print_tickets(tickets_invalid_type)

    util.header2("Tickets not found")
    not_in_db = set(not_in_db_tickets)
    for aTicket in not_in_db:
        util.debug(aTicket)


if __name__ == '__main__':
    main()
