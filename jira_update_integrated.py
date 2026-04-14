#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     jira_update_integrated.py
# *
# * Description:  This python file checks the tickets implemented in
# *               change-log.txt and updates their Free string C field
# *               with the current release.
# *
# * Pre_requisites: The change_log.txt for the corresponding release needs
# *                 to be created before the execution of this script and
# *                 the free_string_c field of the ticket needs to be empty
# *                 or to contain the current release_id. Python version
# *                 required: 3.3-3.5
# *****************************************************************************
import os
import sys
import re

from time import strptime

from cmlib.util.rn_utils import parse_change_log, date_from_change_log, prev_baseline_from_change_log
from cmlib.util import util
from cmlib.jira.query import Query
from cmlib.jira.util import jira_project, get_parents, move_ticket_to, get_item_from, get_ticket_list_name
from cmlib.jira.util import TICKET_FORMAT_PATTERN as jira_ticket_pattern
from cmlib.gerrit.query import fetch_merged_revs_by_ticket

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def print_tickets(tickets):
    ticket = _empty = object()
    for ticket in tickets:
        ticket_id = ticket.get_display()
        ticket_synopsis = ticket.get_summary()
        ticket_status = ticket.get_status()
        ticket_fsc = ','.join(ticket.get_free_string_c()) if ticket.get_free_string_c() else ""
        ticket_type = ticket.get_request_type()
        util.debug("{0}||{1}||{2}||Free string C: {3}||{4}".format(ticket_id, ticket_synopsis, ticket_status, ticket_fsc, ticket_type))
    if ticket is _empty:
        print("No tickets to print")

# End print_tickets

def process_date(aDate):
    try:
        print("Processing {}".format(aDate))
        vector_date_pattern = re.compile(r'\d{4}-\d{2}-\d{2} \d{1,2}:\d{2}:\d{2}')
        if " CDTM " in aDate:
            #Mexican Daylight Timezone
            aDate = aDate.replace(" CDTM ", " -0500 ")
            print("New date:{}".format(aDate))
            processed_date = strptime(aDate, "%a %b %d %H:%M:%S %z %Y")
        elif " EDT " in aDate:
            #Eastern Daylight Timezone
            aDate = aDate.replace(" EDT ", " -0400 ")
            print("New date:{}".format(aDate))
            processed_date = strptime(aDate, "%a %b %d %H:%M:%S %z %Y")
        elif " EST " in aDate:
            #Eastern Standard Timezone
            aDate = aDate.replace(" EST ", " -0500 ")
            print("New date:{}".format(aDate))
            processed_date = strptime(aDate, "%a %b %d %H:%M:%S %z %Y")
        elif " CSTM " in aDate:
            #Mexican Standard Timezone$
            aDate = aDate.replace(" CSTM ", " -0600 ")
            print("New date:{}".format(aDate))
            processed_date = strptime(aDate, "%a %b %d %H:%M:%S %z %Y")
        elif " WEDT " in aDate:
            #Western European Daylight Timezone
            aDate = aDate.replace(" WEDT ", " +0100 ")
            print("New date:{}".format(aDate))
            processed_date = strptime(aDate, "%a %b %d %H:%M:%S %z %Y")
        elif " WET " in aDate:
            #Western European Timezone
            aDate = aDate.replace(" WET ", " +0000 ")
            print("New date:{}".format(aDate))
            processed_date = strptime(aDate, "%a %b %d %H:%M:%S %z %Y")
        elif vector_date_pattern.match(aDate):
            #Vector change-log date format
            processed_date = strptime(aDate, "%Y-%m-%d %H:%M:%S")
        else:
            processed_date = strptime(aDate, "%a %b %d %H:%M:%S %Z %Y")
    except ValueError as ve:
        print("Error, format date: {}".format(ve))
        processed_date = 0

    return processed_date
#End process_date

# Global variables
conti_change_list = []
external_change_doc_list = []
not_in_db_tickets = []  # tickets not found in corresponding db
not_updated_tickets = []  # tickets that could not be updated
tickets_invalid_type = []
tickets_ready = []  # tickets that already have the correct free_string_c
tickets_to_review = []  # tickets that may correspond to an older release or line
tickets_to_update = []
updated_tickets = []  # tickets that were updated properly
valid_tickets = []
# End global variables

# Command-line arguments
release_id = sys.argv[1]
baseline_name = sys.argv[2]

# Fixed name resources
git_change_log_file = "change-log.txt"
change_split_str = "<br/>\n "

## Main execution
# Check for base document
build_files_dir = os.path.join(docdir, release_id, baseline_name)
change_log_path = os.path.join(build_files_dir, git_change_log_file)
if not os.path.exists(build_files_dir):
    raise FileNotFoundError('Build not found: {}'.format(build_files_dir))

# Reading change-log.txt file
util.header("Reading date from continental-corporation.com")
current_date = date_from_change_log(change_log_path).strip()

current_release_date = process_date(current_date)

util.header("Reading Previous TVIP Release from continental-corporation.com")
previous_baseline_raw = prev_baseline_from_change_log(change_log_path).strip()
print("-{}-".format(previous_baseline_raw))
previous_baseline_name = previous_baseline_raw.split()[3] #Change log since previous_baseline till current_baseline
print("Previous baseline: {}".format(previous_baseline_name))

util.debug("Getting {} date!".format(previous_baseline_name))
if "VUC" in previous_baseline_name and not previous_baseline_name.endswith("_rh850"):
    #Suffix _rh850 needed for TVIP_VUC_V01 baselines
    previous_baseline_name = "{}_rh850".format(previous_baseline_name)
prev_build_files_dir = os.path.join(docdir, release_id, previous_baseline_name)
if not os.path.exists(prev_build_files_dir):
    util.warning("Change log path for {} not found!".format(prev_build_files_dir))
    #leaving previous date as the current date
    previous_date = current_date
    previous_release_date = current_release_date
else:
    prev_change_log_path = os.path.join(prev_build_files_dir, git_change_log_file)
    previous_date = "{}".format(date_from_change_log(prev_change_log_path).strip())

    previous_release_date = process_date(previous_date)

util.header("READING ALL INCLUDED CHANGES FROM continental-corporation.com")
change_doc_list = parse_change_log(change_log_path, baseline_name)

# Getting all the internal tickets from the change-log file
for change_doc in change_doc_list:
    # Processing change log parsed
    ticket_name = change_doc[2]
    ticket_name = re.sub('[^a-zA-Z0-9#_,\s\-]+', '', ticket_name)
    ticket_name = re.split('[\s]+', ticket_name)
    # ticket_date = change_doc[0] leaving as reference
    # ticket_head = change_doc[3] leaving as reference
    ticket_pkg  = change_doc[4]
    ticket_auth = change_doc[5]
    ticket_task = change_doc[6]
    # ticket_notes = change_doc[7] leaving as reference

    # TODO: change 'in' for a RegEx
    if "conti" in ticket_auth.lower() or ticket_name[-1]:  # author with conti email
        # Internal ticket
        if len(ticket_name) > 1:
            for a_ticket in ticket_name:
                single_ticket = {}
                single_ticket['ticket'] = a_ticket
                single_ticket['pkg'] = ticket_pkg
                single_ticket['task'] = ticket_task
                conti_change_list.append(single_ticket)
                util.debug("Adding {0}".format(single_ticket))
        elif ticket_name:
            if ticket_name[-1]:
                new_ticket = {}
                new_ticket['ticket'] = ticket_name[-1]
                new_ticket['pkg'] = ticket_pkg
                new_ticket['task'] = ticket_task
                conti_change_list.append(new_ticket)
                util.debug("Adding {0}".format(ticket_name[-1]))
            else:
                print('Not including commit without id: ', change_doc[6])
    else:
        external_change_doc_list.append(change_doc)
# End for change_doc

# Looking into Jira
util.header('Jira stuff for {}'.format(jira_project))
jira_query = Query()

util.header2("Tickets from change-log.txt")
for conti_change in conti_change_list:
    pkg_name = conti_change['pkg'].split('/')[-1]
    change_id = conti_change['task'].split(change_split_str)[-1]
    change_id = change_id.split(":")[-1].strip()
    prospect = { 'ticket': conti_change['ticket'], 'pkg': conti_change['pkg'], 'change_id': change_id}

    util.header3("Analyzing {} for {} package and {} change-id".format(conti_change['ticket'],pkg_name, change_id))
    if prospect not in valid_tickets and jira_ticket_pattern.match(conti_change['ticket']):
        # ticket may not been processed yet
        util.debug("Verifying if analyzed before")
        ticket_analyzed, old_ticket_type = get_ticket_list_name(conti_change['ticket'],tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review)
        if ticket_analyzed:
            util.debug("{} analyzed as {}".format(conti_change['ticket'], old_ticket_type))
        else:
            util.debug("{} not found in analyzed tickets.".format(conti_change['ticket']))

        if old_ticket_type != "invalid":
            if ticket_analyzed:
                myresult = jira_query.analyze_integrated_into(ticket_analyzed, release_id, baseline_name, aNew = False)
            else:
                myresult = jira_query.analyze_integrated_into(conti_change['ticket'], release_id, baseline_name)
            if myresult['tickets_invalid_type']:
                if old_ticket_type == "":
                    tickets_invalid_type.append(myresult['tickets_invalid_type'])
                    util.debug(tickets_invalid_type)
                else:
                    util.warning("Unexpected {} previously {} now {}".format(conti_change['ticket'], old_ticket_type, "invalid"))
            elif myresult['tickets_to_update']:
                to_update = myresult['tickets_to_update']
                if old_ticket_type == "ready":
                    tickets_ready, tickets_to_update = move_ticket_to(to_update, tickets_ready, tickets_to_update)
                    util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline_name))
                elif old_ticket_type == "to_review":
                   tickets_to_review, tickets_to_update = move_ticket_to(to_update, tickets_to_review, tickets_to_update)
                   util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline_name))
                elif old_ticket_type == "to_update":
                    for n, aTicket in enumerate(tickets_to_update):
                        if to_update.get_display() == aTicket.get_display():
                            intInto = to_update.get_free_string_c()
                            tickets_to_update[n].set_free_string_c(intInto)
                    util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline_name))
                elif old_ticket_type == "":
                    tickets_to_update.append(to_update)
                    util.debug("Ticket {} to be updated for {}".format(to_update.get_display(), baseline_name))
                else:
                    util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
            elif myresult['tickets_ready']:
                ready = myresult['tickets_ready']
                if old_ticket_type == "":
                    tickets_ready.append(ready)
                    util.debug("Ticket {} ready for {}".format(ready.get_display(), baseline_name))
                elif old_ticket_type in [ "ready", "to_review", "to_update"]:
                    util.debug("Ticket {} ready for {}".format(ready.get_display(), baseline_name))
                else:
                    util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
            elif myresult['tickets_to_review']:
                to_review = myresult['tickets_to_review']
                util.debug("Verifying {}-{}-{}".format(conti_change['ticket'], pkg_name, change_id))
                gerrit_reviews = fetch_merged_revs_by_ticket(conti_change['ticket'])
                if gerrit_reviews:
                    util.debug("Reviews for {}".format(conti_change['ticket']))
                    to_be_updated = False
                    for aReview in gerrit_reviews:
                        util.debug("Review number: {}".format(aReview._number))
                        util.debug("Review package: {}".format(aReview.project))
                        if hasattr(aReview, 'submitted'):
                            util.debug("Review submitted: {}".format(aReview.submitted))
                        elif hasattr(aReview, 'updated'):
                            util.debug("Review updated: {}".format(aReview.updated))
                        else:
                            util.warning("No merge date information available")
                        util.debug("Review change-id: {}".format(aReview.change_id))
                        if aReview.project.split('/')[-1] == conti_change['pkg'].split('/')[-1]:
                            util.debug("Verifying |{}| vs |{}|".format(aReview.change_id, change_id))
                            if aReview.change_id.startswith(change_id):
                                if hasattr(aReview, 'submitted'):
                                    #Date from gerrit does not specify timezone, adding it.
                                    review_date = "{} +0000".format(aReview.submitted[:26])
                                elif hasattr(aReview, 'updated'):
                                    #Date from gerrit does not specify timezone, adding it.
                                    review_date = "{} +0000".format(aReview.updated[:26])
                                else:
                                    util.debug("No review date time available, setting default date")
                                    review_date = "1970-01-01 00:00:00.00000 -0600"
                                util.debug("Verifying submitted date {} between {} and {}".format(review_date, previous_date, current_date))
                                submitted_date = strptime(review_date, "%Y-%m-%d %H:%M:%S.%f %z")
                                if previous_release_date < submitted_date < current_release_date:
                                    util.debug("Ticket merged within release; can be updated")
                                    # Appending new baseline
                                    integrated_into = to_review.get_free_string_c()
                                    if baseline_name not in integrated_into:
                                        integrated_into.append(baseline_name)
                                    to_review.set_free_string_c(integrated_into)
                                    to_be_updated = True
                                else:
                                    util.debug("Skipping as commit out of date!")
                            else:
                                util.debug("Skipping review as change-id does not match!")
                        else:
                            util.debug("Skipping review as pkg does not match")
                    # End for aReview
                    if to_be_updated:
                        if old_ticket_type == "ready":
                            tickets_ready, tickets_to_update = move_ticket_to(to_review, tickets_ready, tickets_to_update)
                            util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline_name))
                        elif old_ticket_type == "to_review":
                            tickets_to_review, tickets_to_update = move_ticket_to(to_review, tickets_to_review, tickets_to_update)
                            util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline_name))
                        elif old_ticket_type == "to_update":
                            for n, aTicket in enumerate(tickets_to_update):
                                if to_review.get_display() == aTicket.get_display():
                                    intInto = to_review.get_free_string_c()
                                    if baseline_name not in intInto:
                                        intInto.append(baseline_name)
                                    tickets_to_update[n].set_free_string_c(intInto)
                                    util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline_name))
                        elif old_ticket_type == "":
                            tickets_to_update.append(to_review)
                            util.debug("Ticket {} to be updated for {}".format(to_review.get_display(), baseline_name))
                        else:
                            util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                    else:
                        #Ticket neeeds to be reviewed
                        if old_ticket_type == "":
                            tickets_to_review.append(to_review)
                            util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline_name))
                        elif old_ticket_type in ["to_review", "to_update"]:
                            util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline_name))
                        elif old_ticket_type == "ready":
                            tickets_ready, tickets_to_review = move_ticket_to(to_review, tickets_ready, tickets_to_review)
                            util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline_name))
                        else:
                            util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                    # End if to_be_updated
                else:
                    util.debug("No reviews found for {}".format(a_ticket['ticket']))
                    if old_ticket_type == "":
                        tickets_to_review.append(to_review)
                    elif old_ticket_type in ["to_review", "to_update"]:
                        util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline_name))
                    elif old_ticket_type == "ready":
                        tickets_ready, tickets_to_review = move_ticket_to(to_review, tickets_ready, tickets_to_review)
                        util.debug("Ticket {} to be reviewed for {}".format(to_review.get_display(), baseline_name))
                    else:
                        util.warning("Unexpected ticket_type {}!".format(old_ticket_type))
                # End if gerrit_reviews
            elif myresult['not_in_db']:
                not_in_db_tickets.append(myresult['not_in_db'])
            if myresult['valid_tickets']:
                valid_tickets.append(prospect)
        else:
            util.debug("{} type is invalid. Skipping!".format(conti_change['ticket']))
    else:
        print("{} is not in Jira or already processed for {} {}".format(conti_change['ticket'], conti_change['pkg'], change_id))

util.header2("Base tickets:")
look_for_parents = tickets_to_update + tickets_ready
print_tickets(look_for_parents)

util.header2("Looking for Parents")
valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets = get_parents(look_for_parents, valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets, release_id, baseline_name, jira_query)
# End Looking for Owners and Parents

util.header2("Looking for Parents of obtained Parents")
base_ids = [ x.get_display() for x in look_for_parents ]
sons_plus_parents_ids = [ y.get_display() for y in tickets_to_update + tickets_ready ]
obtained_parents = []
for parent in sons_plus_parents_ids:
    if parent not in base_ids:
        parent_ticket = get_item_from(parent, tickets_to_update + tickets_ready)
        obtained_parents.append(parent_ticket)

util.header3("Obtained parents")
print_tickets(obtained_parents)

if obtained_parents:
    valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets = get_parents(obtained_parents , valid_tickets, tickets_invalid_type, tickets_to_update, tickets_ready, tickets_to_review, not_in_db_tickets, release_id, baseline_name, jira_query)
# End Looking for Owners and Parents
else:
    util.debug("No obtained parents found!")

util.header2("Updating Jira tickets")
# print_tickets(tickets_to_update)
change = False
for change in tickets_to_update[:]:
    theTicket = change.get_display()
    new_free_string_c = change.get_free_string_c()
    util.debug("{0} is a Jira Ticket to be updated with: {1}".format(theTicket, str(new_free_string_c)))
    if jira_query.update_Integrated_into(theTicket, fsc=new_free_string_c):
        updated_tickets.append(change)
        util.debug("{0} updated successfully".format(theTicket))
    else:
        not_updated_tickets.append(change)
        util.debug("{0} could not be updated".format(theTicket))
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
