#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2024 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: ticket_lables_updater
# *
# * Description: Updating labels field
# *
# * Pre_requisites: ticket-list.csv file should be available
# *****************************************************************************
"""
# Imports
import sys
import os
from cmlib.util import util
from cmlib.jira.query import Query

# Command-line arguments
workspace = sys.argv[1]
old_version = sys.argv[2]
new_version = sys.argv[3]
label = sys.argv[4]
fix_version = sys.argv[5]

# Script Variables
jira_querier = Query()
ticket_list=[]
nbi=new_version.split('-')[-1]
obi=old_version.split('-')[-1]
csv_filename=obi+'_to_'+nbi+'_'+'ticket-list.csv'
change_log_csv = os.path.join(workspace,csv_filename)

# Header
util.header("Updating Labels Field")

# New Label to be used
util.header2("Labeling tickets -> {}".format(label))

# Check if file exist
try:
	f = open(change_log_csv)
except FileNotFoundError:
	sys.exit("Error: {} not found".format(change_log_csv))
finally:
    f.close()

# Reading tickets from ticket-list.csv file
util.header2("Reading ticket list file: {}".format(change_log_csv))
with open (change_log_csv,"r") as csv:
    next(csv)                     # skip first line of file
    for line in csv:
        ticket_id = line.split("|")[4].strip()
        # Special cases
        if ticket_id == "-" or ticket_id == "":
            continue
        # checking if it isn't a "Merge <Ticket-ID>" message instead of ticket ID
        # checking if this is already part of the list
        if "Merge" not in ticket_id and ticket_id not in ticket_list:
            ticket_list.append(ticket_id)
csv.close()

util.header2("Tickets to be labeled: {}".format(ticket_list))

# Updating tickets "labels" field
for ticket in ticket_list:
    # Gathering ticket information
    tk_info = jira_querier.get_ticket_info(ticket)         #ticket information (fields)
    tk_labels = jira_querier.get_ticket_labels(ticket)
    util.header2("Ticket ID: {}".format(ticket))
    print("Ticket Summary: {}".format(tk_info.summary))
    print("Ticket Label(s): {}".format(tk_labels))

    # Adding new label
    tk_labels.append(label)

    # Updating ticket labels field
    jira_querier.update_ticket_labels(ticket, fsc=tk_labels)

    # Updating ticket Fix Version field
    fix_version = new_version if fix_version == "-" else fix_version
    if jira_querier.update_fix_version(ticket, fix_version):
        util.debug("{0} Fix version updated successfully".format(ticket))
    else:
        util.debug("{0} Fix version could not be updated".format(ticket))

# Finish execution
util.header3("End of Execution - Tickets Updated")
