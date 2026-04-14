#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     gerrit_reviews_report.py
# *
# * Description: This python file fetches information of the reviews in
# *              gerrit server, based on the parameters passed by the user,
# *              and saves a csv file with the obtained results.
# *
# *****************************************************************************
import sys
import os
import time
import csv
import datetime
import urllib
import json

from cmlib.util import util, shared_drive
from cmlib.util import sanitize
from cmlib.gerrit.structures import review
from cmlib.gerrit.query import fetch_reviews, EXPIRED_AGE
from cmlib.gerrit.notification import GerritNotification
from cmlib.documents.gerrit_mail import GerritDocument

# Prepare environment
try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

# Command line arguments
status = sys.argv[1]
#examples: all|open|closed|merged|abandoned
project = sys.argv[2]
#examples: all|p1/project/common/telematics-cm
branch = sys.argv[3]
#examples: all|jenkins_working

# Sanitize inputs
if status.lower() == 'all':
    status_parameter = ""
else:
    status_parameter = "status:"+status

if project.lower() == 'all':
    project_parameter = "project:{}".format(urllib.parse.quote_plus("^p1/.*"))
    gerrit_repos_file = util.find_path(util.cmlib_dir, 'gerrit_repos.json')
    gerrit_repos_file = os.path.realpath(gerrit_repos_file)
    util.debug("Opening configuration from {}".format(gerrit_repos_file))
    excluded_repos = dict()
    with open(gerrit_repos_file) as gerrit_repos:
        excluded_repos = json.loads(gerrit_repos.read())

    filter_projects = excluded_repos["repos_excluded"]
else:
    project_parameter = "project:"+project
    filter_projects = None

if branch.lower() == 'all':
    branch_parameter = ""
else:
    branch_parameter = "branch:"+branch

# Constants

# Review defaults
save_dir = os.path.join(docdir, r'gerrit_reports')
save_dir = sanitize.sanitizePath(save_dir)


reviews = []
csv_contents = []
owners_emails = []
owners_information = []
owners = []

# Get Reviews from gerrit
start = 0
moreChanges = True
util.header("Starting fetch of reviews...")
while moreChanges:
    gerrit_reviews = fetch_reviews(status_parameter, project_parameter, \
                                   branch_parameter, start, EXPIRED_AGE)
    if gerrit_reviews:
        for i, aReview in enumerate(gerrit_reviews, start):
            #Not including last record as is not a review
            #getting review records
            util.header2("Processing {n} review...".format(n=i))
            theReview = review(aReview)
            theReview.index = i
            valid_project = True
            if filter_projects:
                theProject = theReview.review.project
                util.debug("Project: {}".format(theProject))
                for aProject in filter_projects:
                    if theProject.startswith(aProject):
                        util.debug("{} to be filtered as it starts with {}!".format(theProject, aProject))
                        valid_project = False
                        break
            if valid_project:
                owner = theReview.review_owner_id
                if owner not in owners:
                    owners_information.append(aReview.owner)
                    owners.append(owner)

                    try:
                        if aReview.owner.email:
                            email = aReview.owner.email
                        else:
                            email = "-"
                    except AttributeError:
                        util.debug("Attribute email not defined for {}. Setting to -".format(owner))
                        email = "-"

                    try:
                        if aReview.owner.name:
                            name = aReview.owner.name
                        else:
                            name = "Unknown"
                    except AttributeError:
                        util.debug("Attribute name not defined for {}. Setting to -".format(owner))
                        name = "Unknown"

                    theReview.set_owner_name(name)
                    theReview.set_owner_email(email)
                    util.debug("Name: {}, eMail: {}".format(name, email))
                else:
                    for anOwner in owners_information:
                        if anOwner._account_id == owner:
                            email = anOwner.email if anOwner.email else "-"
                            name = anOwner.name if anOwner.name else "Unknown"
                            theReview.set_owner_name(name)
                            theReview.set_owner_email(email)
                            util.debug("Name: {}, Email: {}".format(name, email))
                            break
                reviews.append(theReview)
                if (email not in owners_emails) and (not email == "-"):
                   owners_emails.append(email)
                util.debug("Review added for: {0}".format(email))
            else: #if valid_project
                util.debug("Skipping review for filtered project!")
    else:
        raise BaseException("ERROR: Reviews could not be decoded/obtained")

    #Checking if there are more reviews to fetch
    control_info = theReview
    util.header2("Verifying if there are more Reviews to fetch...")
    util.debug("Checking review: {}".format(control_info.review._number))
    moreChanges = control_info.get_more_changes()
    util.debug("moreChanges = " + str(moreChanges))
    start = theReview.index + 1
# end while moreChanges

# Export CSV
util.header("Creating reviews report...")
util.header2("Preparing header")
csv_contents.append(["Review Number","Review Url","Subject","Project","Branch","Status","Created On","Last Updated On","Owner Name","Owner Email"]) 
util.header2("Preparing Body")
for aReview in reviews:
   csv_contents.append(aReview.get_review())
   util.debug("Adding: " + aReview.get_review_str())
#End for

util.header2("Exporting to CSV")
project_escaped_slash = project.replace('/','-')
csv_filename_prefix = 'gerrit_report_project_{0}_status_{1}_branch_{2}_{3}.csv'.format(project_escaped_slash,status,branch,'{}')
timestamp = time.strftime('%Y%m%d%H%M%S')
if not os.path.exists(save_dir):
    print("Creating directory {0}".format(save_dir))
    os.mkdir(save_dir)
csv_file = os.path.join(save_dir,csv_filename_prefix.format(timestamp))
with open(csv_file, 'w') as mycsvfile:
    thedatawriter = csv.writer(mycsvfile)
    for row in csv_contents:
        thedatawriter.writerow(row)
publish_location = os.path.realpath(csv_file)
util.debug("csv_file generated: " + publish_location)
publish_location = publish_location.replace('/', '\\')  # TODO: add validation [if 'http' in publish_location]
publish_location = publish_location.replace(r'\u01\app\jenkins', r'\\{}'.format(shared_drive))
print("Document saved to: {0}".format(publish_location))

util.header('GENERATE REPORT(S)')

owners_emails = sorted(owners_emails)
attachment_path = os.path.realpath(csv_file)
subject = "{} Gerrit Report".format(datetime.datetime.now().strftime("%B"))
util.debug("Subject: {}".format(subject))

gerrit_doc = GerritDocument(subject)
title = subject.replace(" ","_")
filename_path = gerrit_doc.save_template(docdir,title)

util.header2("Generating Email")
build_user = util.email_defaults['build_user']
build_user_email = util.email_defaults['build_user_email']
notification = GerritNotification(build_user, build_user_email, owners_emails, filename_path, subject, attachment_path)

print(notification)
notification.send()

