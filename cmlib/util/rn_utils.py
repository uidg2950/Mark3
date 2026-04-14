#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2016-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:     util/rn_utils.py
# *
# *   Description: Release Notes Utils
# *
# *****************************************************************************
"""
import codecs
import os
import re
import time
import glob
import urllib
import ssl
from xml.etree import ElementTree

from cmlib.util import util
from cmlib.synergy.structures import synergy_baseline, synergy_change
from cmlib.jira.structures import jira_ticket
from cmlib.jira.util import readTicket
from cmlib.util import sanitize
from cmlib.repo.util import LEGACY_TICKET_PATTERN, TICKET_PATTERN, get_ticket_list
from cmlib.documents.release_notes_combined_tp import generate_anchord
from cmlib.documents.release_notes_combined_tp import parse_collaborator_url
from cmlib.documents.release_notes_combined_tp import parse_gerrit_url
from cmlib.documents.release_notes_combined_tp import parse_collaborator_review
from cmlib.documents.release_notes_combined_tp import parse_review
from cmlib.documents.release_notes_combined_tp import generate_platform_component_row
from cmlib.gerrit.query import fetch_merged_revs_by_ticket
from cmlib.util.util import commit_delimiter_pattern

#Gerrit release areas
release_projects = {
    "sa415m":"release-sa415m-lfs",
    "sa515m":"release-sa515m-lfs",
    "imx8":"release-imx8-xl-gm-lfs",
    "mdm9x28":"release-mdm9x28",
    "mdm9x50":"release-mdm9x50"
}

def get_gerrit_release_area(baseline):
    """
    Function to generate the gerrit release area link of a baseline

    @param baseline: string
    @return: string
    """
    release_project=release_projects[baseline.split('-')[1]]
    gerrit_release_href = '{base}/gitweb?p=3Dp1/project/otp/{release_project}.git;\
        h=3Drefs/heads/{baseline}'
    gerrit_release_href = gerrit_release_href.format(base=util.gerrit_url,
                                                     release_project=release_project,
                                                     baseline=baseline)
    release_area_url = generate_anchord(gerrit_release_href, gerrit_release_href)
    return release_area_url

def no_merge(baseline_obj: synergy_baseline):
    baseline_name = baseline_obj.get_name()
    if len(baseline_name.split('_')[-1]) != 3:  # e.g: _M01
        return baseline_obj


def parse_build_configuration(a_release: str) -> dict:
    config_dict = dict()
    a_release = sanitize.sanitizeString(a_release.split('/')[0])
    build_configuration_file = r"config/build/{0}/vehicle_micro.xml".format(a_release)
    print("Opening configuration from {0}".format(build_configuration_file))

    tree = ElementTree.parse(build_configuration_file)
    for build_element in tree.getroot():
        flags_dict = dict()
        build_id = build_element.attrib['id']
        print("Parsing build configuration of [{}:{}]".format(a_release, build_id))
        for index, flag in enumerate(build_element):
            flag_name = flag.tag
            flag_value = flag.attrib['build']
            flag_description = flag.attrib['description']

            flags_dict[index] = {'name': flag_name, 'value': flag_value, 'description': flag_description}
            print("{2:2}) {0:23} = {1:>3}".format(flag_name, flag_value, index))
        config_dict[build_id] = flags_dict
    return config_dict


def get_change_log(change_log):
    """

    :param change_log:  path to the change-log.txt
    :return:
    """
    encoding = 'cp1252' if os.name == 'nt' else 'utf-8'
    change_log = os.path.realpath(change_log)
    change_log_text = None

    print('Trying {}'.format(change_log))
    if os.path.exists(change_log):
        try:
            with codecs.open(change_log, "r", encoding, 'ignore') as change_log_file:
                change_log_text = change_log_file.read()
        except BaseException as exception:
            print("Problems detected while reading change_log")
            raise exception
    else:
        print("Change log file is not available at {}".format(change_log))

    return change_log_text


def prev_baseline_from_change_log(change_log):
    log_div = '=' * 80
    change_doc_list = []

    change_log_text = get_change_log(change_log)
    change_list = change_log_text.split(log_div)
    change_list_header = change_list.pop(0)
    prev_baseline_raw = re.split(r'\s{9,}', change_list_header)[0]
    print(prev_baseline_raw)

    return prev_baseline_raw


def parse_change_log(change_log_path, baseline: str):
    """ Given a change log in git format return a list of tokenized entries

    @param change_log_path: NFS location to retrieve the change log contents
    @param baseline: Target baseline to be tagged in the returned structure
    @return:
    """
    # Of course there was a case where the separator ={80} was present in the commit message
    log_div_pattern = re.compile('^={80}', re.MULTILINE)
    change_doc_list = []

    change_log_text = get_change_log(change_log_path)

    if not change_log_text:
        return change_doc_list

    changes_per_project = log_div_pattern.split(change_log_text)
    change_list_header = changes_per_project.pop(0)
    baseline_list_header = re.split(r'\s{9,}', change_list_header)[0]
    print(baseline_list_header)

    for changes_per_package in changes_per_project:
        commit_list = [c for c in changes_per_package.splitlines() if c]
        package = commit_list.pop(0)
        package = sanitize.sanitizeString(package)
        package = re.sub(r'Repo:\s+', '', package)

        # Clean padding lines and convert do iterable
        # change-logs are auto-generated so no left strip is required
        commit_list = [_.rstrip() for _ in commit_list if _.rstrip()]
        commit_indices = [index for index, line in enumerate(commit_list) if commit_delimiter_pattern.match(line)]
        commit_indices = iter(commit_indices)

        start = end = 0
        commit_blocks = []
        while True:
            try:
                start = start if start else next(commit_indices)
                end = next(commit_indices)
            except StopIteration:
                end = -1
                break
            commit_blocks.append(commit_list[start:end])
            start = end
        commit_blocks.append(commit_list[start:])

        match = re.search(r'\((Added|Removed)\)', package)
        if match:
            desc = 'Package ' + re.sub(r'[\(\)]', '', match.group(0))
            task_no = 'NA'
            date = format_date()
            author = '- <John.Doe@continental-corporation.com>'
        else:
            date = None
            desc = author = task_no = ''

        for commit_block in commit_blocks:
            if not commit_block:
                continue
            # Reset the data for every iteration
            desc = desc if match else ''
            cr_id = cr_head = ''
            author_saved = False    # Save the first occurrence
            task_saved = False      # Save the first occurrence
            date_saved = False      # Save the first occurrence
            for line in commit_block:
                line = line.lstrip()  # Align commit text to the left
                if commit_delimiter_pattern.match(line):
                    task_no = line[:15]
                elif re.match(r'^Change-Id:\s+', line) and not task_saved:
                    task_no += '<br/>\n ' + line[:22]   # Shorten the Change-Id
                    task_saved = True
                elif re.match(r'^Author:\s+.*<[^>]+>', line) and not author_saved:
                    author = format_author(line)
                    author_saved = True
                elif re.match(r'^Date:\s+\w{3}', line) and not date_saved:
                    date = format_date(line)
                    date_saved = True
                elif TICKET_PATTERN.match(line) or LEGACY_TICKET_PATTERN.match(line):
                    ticket_list = get_ticket_list(line)
                    cr_id = ' '.join(ticket_list) + ' ' + cr_id if ticket_list else cr_id
                    if TICKET_PATTERN.match(line):
                        cr_head = line.split(':', 1)[-1]
                        cr_head = cr_head.strip()

                        # FIXME: prepend the headline to the description.
                        #  This is a  backwards compatibility problem with the ticket id format
                        desc = cr_head + desc + '\n<br/>\n'
                else:
                    desc += line + '\n<br/>\n'
                    cr_head = line if cr_head == '' else cr_head
                    cr_head = cr_head.strip()

            change_list = [date, baseline, cr_id.strip(), cr_head, package, author, task_no, desc]
            change_doc_list.append(change_list)

    return change_doc_list


def date_from_change_log(change_log):
    """

    :param change_log: path to the change_log.txt file
    :return:
    """
    log_div = '=' * 80

    change_log_text = get_change_log(change_log)
    change_list_header = change_log_text.split(log_div).pop(0)
    # e.g.: change_list_header = 'Change log since otp-mdm9x28-2.37.2.0 Wed Sep 5 01:48:49 UTC 2018'
    #       change_list_header = 'Change log since TVIP_VUC_V01.36.04 till TVIP_VUC_V01.37.00                      2018-08-15 08:27:31'
    if re.search(r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+$', change_list_header):
        # time format for TVIP change-log
        date_list_header = re.split('\s+', change_list_header)[-3:]
    elif re.search(r'\w{3}\s+\w{3}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\w{3,4}\s+\d{4}\s*$', change_list_header):
        date_list_header = re.split('\s+', change_list_header)[-7:]
    else:
        unidentified_text = change_list_header.split('Change log since ')[-1]
        print("Warning! Date format not identified: {}".format(unidentified_text))
        date_list_header = unidentified_text.split()

    # We could match groups with the next regex:
    #  ([-\d]+|\w{3} \w{3} \d+) (\d{1,2}:)+\d{1,2}( \w+ \d+)?
    date_list_header = ' '.join(date_list_header)

    # Sanitize output
    date_list_header = sanitize.sanitizeString(date_list_header)

    return date_list_header


def format_author(line):
    line = re.sub(r'\s+', ' ', line)
    author = re.sub(r'Author:', '', line)
    author = re.sub(r'<', '[', author)
    author = re.sub(r'>', ']', author)
    author = author.strip()
    # author in two lines
    author = '<br />'.join(author.split('['))[:-1]

    return author


def parse_date_from_commit(date_list):
    locale_month = date_list[2]
    decimal_day_of_the_month = date_list[3]
    year_with_century = date_list[5]
    time_stamp = date_list[4]
    return '{0}-{1}-{2} {3}'.format(locale_month, decimal_day_of_the_month, year_with_century, time_stamp)


def format_date(line=None):
    if not line:
        line = 'Date:   Thu Jan 01 00:00:00 1970 -0600'

    date_list = (re.sub(r'\s+', ' ', line)).split(' ')
    if len(date_list) >= 7:
        date = parse_date_from_commit(date_list)
    else:
        date = re.sub('Date:', '', line)

    try:
        return time.strptime(date, '%b-%d-%Y %H:%M:%S')
    except ValueError:
        # If the date is in incorrect format, replace it by default date
        return format_date()


def filter_db(change):
    if type(change) == synergy_change and change.get_db() in util.filtered_db:
        print('Filtering unwanted ', change.get_display())
    else:
        return change


def sort_free_string_c(change):
    '''

    :return:
    '''
    free_string_c = change.get_free_string_c() if type(change) == synergy_change else ','.join(sorted(change.get_free_string_c(), reverse=True))

    if '*' in free_string_c or '+' in free_string_c:
        #Removing * and + from string
        value = re.sub('\+', '', free_string_c)
        value = re.sub('\*', '', value)
    elif '?' in free_string_c:
        value = 'Unplanned'
    else:
        value = free_string_c

    return value


def filter_free_string_c(change):
    '''

    :return:
    '''
    free_string_c = change.get_free_string_c() if type(change) == synergy_change else ','.join(change.get_free_string_c())

    if '?' in free_string_c:
        print('Skipping change: {}'.format(change))
    else:
        return change


def get_major_version(release):
    '''
    Receives a release label
    e.g. otp-1.24.0.0

    :return major value
    e.g. 24
    '''
    return int(release.split('.')[1])


def filter_ft_planned_for_release(change: synergy_change, release_label):
    '''

    :return:
    '''
    major_release = get_major_version(release_label)
    major_ft_planned_for_release = get_major_version(change.get_ft_planned_for_release())
    if major_ft_planned_for_release >= major_release:
        print('Skipping change: {}'.format(change))
    else:
        return change


def filter_programEpic_fix_versions(ticket: jira_ticket, release_label):
    '''

    :return:
    '''
    major_release = get_major_version(release_label)
    prefix_release = release_label.split('.')[0]
    fixVersions = ticket.get_fix_versions()
    matchedVersion = ""
    for aVersion in fixVersions:
        # print("Comparing {} vs {}".format(prefix_release,aVersion))
        if prefix_release in str(aVersion):
            matchedVersion = str(aVersion)
    if matchedVersion == "":
        print('Not Skipping not matched change: {}'.format(ticket))
        return ticket
    else:
        fixVersion_major = get_major_version(matchedVersion)
        if fixVersion_major >= major_release:
            print('Skipping ticket: {}'.format(ticket))
        else:
            return ticket


def get_baselines(build_base_dir, major):
    '''

    :return:
    '''
    # Check for base document
    print("looking for {}.[0-99].[0-99] in {}".format(major, build_base_dir))
    build_dirs = []
    for dir in glob.glob(os.path.join(build_base_dir, "{}.[0-99].[0-99]".format(major))):
        util.debug("Dir to be included: {}".format(dir))
        build_dirs.append(os.path.split(dir)[-1])

    build_dirs = sorted(build_dirs)
    return build_dirs


def gen_anchord(href, title=None):
    ssl._create_default_https_context = ssl._create_unverified_context
    my_anchord = generate_anchord(href, title)
    if href.startswith("http"):
        href = href.replace("=3D", "=")
        util.debug("Checking if {} exists".format(href))
        try:
            urllib.request.urlopen(href)
            print("{} exists!".format(href))
        except urllib.error.HTTPError as e:
            if str(e.code) == "404":
                util.debug("Error {}".format(e.code))
                print("{} not available".format(href))
                my_anchord = "{} (not available)".format(my_anchord)
            elif str(e.code) == "401":
                print("{} available".format(href))
                my_anchord = "{} (to be verified)".format(my_anchord)
            else:
                util.debug("Error: {}".format(e.code))
                print("{} to be verified.".format(href))
                my_anchord = "{} (to be verified)".format(my_anchord)
        except urllib.error.URLError as e:
            util.debug("Error: {}".format(e.reason))
            util.debug("{} to be verified.".format(href))
            my_anchord = "{} (to be verified)".format(my_anchord)
        except ValueError as e:
            util.debug("Error: {}".format(str(e)))
            util.debug("{} to be verified.".format(href))
            my_anchord = "{} (to be verified)".format(my_anchord)
        except:
            util.debug("Unexpected error ocurred. To be verified.")
            my_anchord = "{} (to be verified)".format(my_anchord)

    return my_anchord
# End gen_anchord


def get_subtasks(descendent, all_included_subtasks, subtasks, ticket_revs, ticket_bsln):
    for task in all_included_subtasks:
        if task.get_display() == descendent:
            util.debug("{} subtask found!".format(descendent))
            if descendent not in subtasks:
                subtasks = subtasks + descendent if subtasks == '' else subtasks + ',' + descendent
            else:
                util.debug("{} already in {}".format(descendent, subtasks))
            if ticket_revs == util.VOID:
                ticket_revs = task.get_review_link()
            elif task.get_review_link() not in ticket_revs:
                util.debug("Adding {} to {}".format(task.get_review_link(), ticket_revs))
                ticket_revs = ticket_revs + ' ' + task.get_review_link()
            else:
                util.debug("{} already in {}".format(task.get_review_link(), ticket_revs))
            if ticket_bsln == '':
                ticket_bsln = ','.join(sorted(task.get_free_string_c(), reverse=True))
            else:
                for baseline in task.get_free_string_c():
                    if baseline.strip() not in ticket_bsln:
                        util.debug("Adding {} to {}".format(baseline, ticket_bsln))
                        ticket_bsln = ticket_bsln + ', ' + baseline
                    else:
                        util.debug("{} already in {}".format(baseline, ticket_bsln))
            break

    return subtasks, ticket_revs, ticket_bsln
# End get_subtasks


def get_descendants(jira_tckt, jira_querier, ticket_id, ticket_bsln, ticket_revs, included_subtask_ids, all_included_subtasks, included_story_ids, included_enablerstory_ids, all_included_stories, all_included_enablerstories, included_defect_ids, all_included_defects):

    descendants = jira_querier.get_descendants(jira_tckt)
    if descendants:
        subtasks = ''
        original_baseline = ticket_bsln
        # removing indirect baselines
        ticket_bsln = ','.join([x.strip() for x in ticket_bsln.split(',') if not x.startswith('+')])
        for descendant in descendants:
            desc_found = False
            if descendant in included_subtask_ids:
                util.debug("{} found in tasks. Grabbing task information".format(descendant))
                subtasks, ticket_revs, ticket_bsln = get_subtasks(descendant, all_included_subtasks, subtasks, ticket_revs, ticket_bsln)
                desc_found = True
            elif descendant in included_story_ids:
                util.debug("{} found in stories. Grabbing story information".format(descendant))
                subtasks, ticket_revs, ticket_bsln = get_subtasks(descendant, all_included_stories, subtasks, ticket_revs, ticket_bsln)
                desc_found = True
            elif descendant in included_enablerstory_ids:
                util.debug("{} found in enablerstories. Grabbing EnablerStory information".format(descendant))
                subtasks, ticket_revs, ticket_bsln = get_subtasks(descendant, all_included_enablerstories, subtasks, ticket_revs, ticket_bsln)
                desc_found = True
            elif descendant in included_defect_ids:
                util.debug("{} found in Defects. Grabbing Defect information".format(descendant))
                subtasks, ticket_revs, ticket_bsln = get_subtasks(descendant, all_included_defects, subtasks, ticket_revs, ticket_bsln)
                desc_found = True
            else:
                #util.debug("{} not in included tasks nor stories nor enablerstories nor defects. Ignored".format(descendant))
                util.debug("{} not in included tasks nor stories nor enablerstories nor defects. Looking for its descendants".format(descendant))
                descendant_ticket = jira_querier.get_ticket_raw(descendant)
                if descendant_ticket:
                    a_ticket = descendant_ticket.key
                    if descendant_ticket.fields.issuetype.name.lower() not in ['subtask', 'story', 'defect']:
                        util.debug("{} Is a {}. Looking into its descendants".format(a_ticket, descendant_ticket.fields.issuetype.name))
                        temp_change = jira_ticket()
                        ticket_project, ticket_number = a_ticket.split('-')
                        temp_change.set_project(ticket_project)
                        temp_change.set_number(ticket_number)
                        temp_change = readTicket(temp_change, descendant_ticket.fields, jira_querier)
                        grandDescs = jira_querier.get_descendants(temp_change)
                        if grandDescs:
                            for grandDesc in grandDescs:
                                if grandDesc in included_subtask_ids:
                                    util.debug("{} found in tasks. Grabbing task information".format(grandDesc))
                                    subtasks, ticket_revs, ticket_bsln = get_subtasks(grandDesc, all_included_subtasks, subtasks, ticket_revs, ticket_bsln)
                                    desc_found = True
                                else:
                                    util.debug("{} not in included tasks.".format(grandDesc))
                        else:
                            util.debug("{} does not have descendants".format(a_ticket))
                    else:
                        util.debug("{} Is a {}. Ignoring its descendants".format(a_ticket, descendant_ticket.fields.issuetype.name))
                else:
                    util.debug("Descendent not found in Jira")
            if desc_found:
                util.debug("Subtasks updated: {}".format(subtasks))
                util.debug("Reviews updated: {}".format(ticket_revs))
                util.debug("Baselines updated: {}".format(ticket_bsln))
        if subtasks != '':
            ticket_id = ticket_id + " ({})".format(subtasks)
            util.debug("New ticket_id: {}".format(ticket_id))
        ticket_bsln = original_baseline if ticket_bsln == '' else ticket_bsln
        util.debug("New baseline: {}".format(ticket_bsln))
        util.debug("New ticket_revs: {}".format(ticket_revs))
    else:
        util.debug("{} does not have descendants".format(ticket_id))
    return ticket_id, ticket_bsln, ticket_revs
# End get_descendants


def fix_baseline_in_list(baseline, baseline_list):
    """
    Replaces +<baseline> entries in baseline_list by <baseline>
    e.g.:
    adding an already correct baseline
    >>> fix_baseline_in_list("otp-mdm9x28-2.39.3.0",['otp-mdm9x28-2.39.3.0', 'otp-host-1.86.0'])
    DEBUG:  otp-mdm9x28-2.39.3.0 already covered
    ['otp-mdm9x28-2.39.3.0', 'otp-host-1.86.0']

    correcting a baseline
    >>> fix_baseline_in_list("otp-mdm9x28-2.39.3.0",['+otp-mdm9x28-2.39.3.0', 'otp-host-1.86.0'])
    DEBUG:  Fixing +otp-mdm9x28-2.39.3.0!
    ['otp-mdm9x28-2.39.3.0', 'otp-host-1.86.0']

    adding a baseline not included in baseline list
    >>> fix_baseline_in_list("otp-mdm9x28-2.39.3.0",['otp-host-1.86.0'])
    DEBUG:  Adding *otp-mdm9x28-2.39.3.0!
    ['otp-host-1.86.0', '*otp-mdm9x28-2.39.3.0']

    :param baseline:str
    :param baseline_list:list
    """
    if baseline in baseline_list:
        util.debug("{} already covered".format(baseline))
    elif "+{}".format(baseline) in baseline_list:
        util.debug("Fixing +{}!".format(baseline))
        baseline_list = util.replace_element_in_list("+{}".format(baseline), baseline, baseline_list)
    else:
        #The ticket does not include baseline but ticket in change_log
        util.debug("Adding *{}!".format(baseline))
        baseline_list.append("*{}".format(baseline))

    return baseline_list


def fetch_review_links(a_ticket):
    """
    Fetches gerrit reviews related to a_ticket, example
    >>> fetch_review_links('TP-35030') #doctest: +ELLIPSIS
    GET: ...
    'https://buic-scm-dpk.automotive-wan.com:8443/#/c/731316/'

    :param a_ticket:str
    :return: string with a list of web links to gerrit reviews
             for that ticket
    """
    if type(a_ticket) not in [str]:
        raise TypeError("Ticket must be a string")

    review_template = util.gerrit_review_template
    review_link = ""
    # fetching reviews related to a_ticket from gerrit
    gerrit_reviews = fetch_merged_revs_by_ticket(a_ticket)
    if gerrit_reviews:
        for aReview in gerrit_reviews:
            if not review_link:
                review_link = review_template.format(aReview._number)
            else:
                review_link = review_link + " " + review_template.format(aReview._number)
    return review_link


def update_ticket_baselines_reviews(ticket_id, baselines, review_link, aList):
    """
    Update a ticket within a list with the given baselines and review_links
    :param ticket_id:str e.g. TP-31944
    :param baselines:str list of baselines, e.g. 'otp-mdm9x50-2.39.0.1,otp-host-1.84.0'
    :param review_link:str list of review links, e.g. 'https://buic-scm-dpk.automotive-wan.com:8443/#/c/712607/ https://buic-scm-dpk.automotive-wan.com:8443/#/c/708493'
    :param aList: list of jira tickets
    """
    for index, ticket in enumerate(aList):
        if ticket.get_display() == ticket_id:
            #ticket found
            new_baselines = baselines.split(',')
            util.debug("New Integrated into: {}".format(new_baselines))
            aList[index].set_free_string_c(new_baselines)
            if review_link and review_link != util.VOID:
                util.debug("New review link:{}".format(review_link))
                aList[index].set_review_link(review_link)
            break


def parse_ticket_reviews(review_link):
    """
    Parse reviews from ticket review link
    and converts them to hyperlinks

    :param review_link:str

    e.g.
    >>> parse_ticket_reviews("685657")
    DEBUG:  Checking if https://buic-scm-dpk.automotive-wan.com:8443/685657/ exists
    https://buic-scm-dpk.automotive-wan.com:8443/685657/ exists!
    "<a href=3D'https://buic-scm-dpk.automotive-wan.com:8443/685657/'>685657</a>"

    >>> parse_ticket_reviews("https://buic-scm-zu.automotive-wan.com:8443/685657")
    DEBUG:  Checking if https://buic-scm-dpk.automotive-wan.com:8443/685657/ exists
    https://buic-scm-dpk.automotive-wan.com:8443/685657/ exists!
    "<a href=3D'https://buic-scm-dpk.automotive-wan.com:8443/685657/'>685657</a>"

    >>> parse_ticket_reviews("http://collab-ic.conti.de/ui#review:id=32648")
    DEBUG:  Checking if http://collab-ic.conti.de/ui#review:id=32648 exists
    DEBUG:  Error 404
    http://collab-ic.conti.de/ui#review:id=32648 not available
    "<a href=3D'http://collab-ic.conti.de/ui#review:id=3D32648'>32648</a> (not available)"

    >>> parse_ticket_reviews("review id=32648")
    DEBUG:  review did not match any option!
    DEBUG:  Checking if http://collab-ic.conti.de/ui#review:id=32648 exists
    DEBUG:  Error 404
    http://collab-ic.conti.de/ui#review:id=32648 not available
    "<a href=3D'http://collab-ic.conti.de/ui#review:id=3D32648'>32648</a> (not available)"

    >>> parse_ticket_reviews("685657, review id=32648")
    DEBUG:  Checking if https://buic-scm-dpk.automotive-wan.com:8443/685657/ exists
    https://buic-scm-dpk.automotive-wan.com:8443/685657/ exists!
    DEBUG:  review did not match any option!
    DEBUG:  Checking if http://collab-ic.conti.de/ui#review:id=32648 exists
    DEBUG:  Error 404
    http://collab-ic.conti.de/ui#review:id=32648 not available
    "<a href=3D'https://buic-scm-dpk.automotive-wan.com:8443/685657/'>685657</a> <a href=3D'http://collab-ic.conti.de/ui#review:id=3D32648'>32648</a> (not available)"

    """
    gerrit_host = util.gerrit_host
    gerrit_url = util.gerrit_url
    gerrit_review_url = gerrit_url + r'/{c}/'.format(c='{}')
    old_gerrit_host = util.old_gerrit_host
    old_gerrit_url = util.old_gerrit_url
    old_gerrit_review_url = old_gerrit_url + r'/{c}/'.format(c='{}')
    collaborator_host = util.collaborator_host
    old_collaborator_host = util.old_collaborator_host
    collaborator_review_url = r'http://{host}/ui#review:id=3D{c}'.format(host=collaborator_host, c='{}')
    old_collaborator_review_url = r'http://{host}/ui#review:id=3D{c}'.format(host=old_collaborator_host, c='{}')

    return_review = ""
    previous_review = ""
    # blank space is used by default in get_review_link to separate reviews
    for review in review_link.split(' '):
        #verify if it is a Gerrit URL
        match, parsed_review = parse_gerrit_url(review)
        if match:
            review_url = gerrit_review_url.format(parsed_review)
            parsed_review = gen_anchord(review_url, title=parsed_review)
        else:
            #verify if it is a Code Collaborator URL
            match, parsed_review = parse_collaborator_url(review)
            if match:
                review_url = collaborator_review_url.format(parsed_review)
                parsed_review = gen_anchord(review_url, title=parsed_review)
            else:
                #Verify if pattern match collaborator review, e.g. review id=1234
                match, parsed_review = parse_collaborator_review(review, previous_review)
                if match:
                    review_url = collaborator_review_url.format(parsed_review)
                    parsed_review = gen_anchord(review_url, title=parsed_review)
                else:
                    #Verify if pattern match gerrit review
                    match, parsed_review = parse_review(review)
                    if match:
                        review_url = gerrit_review_url.format(parsed_review)
                        parsed_review = gen_anchord(review_url, title=parsed_review)
                    else:
                        util.debug("{} did not match any option!".format(review))
                        parsed_review = ""

        return_review += " " + parsed_review if return_review else parsed_review
        return_review = return_review.strip()
        previous_review = review

    return return_review


def get_banner_gmr_variant(release_id=None):
    variants = {
        'otp-mdm9x28-2.50.2.y': "_CPL3",
        'otp-mdm9x28-le-2-4-2.34.y': "_CPL1",
        'otp-mdm9x28-2.64.1.y': "_CPL4",
        'otp-mdm9x28-2.69.0.y': "_CPL3",
        'otp-mdm9x28-ngecall-toyota-2.y': "_CPL3",
        'otp-mdm9x50-sop-2.y':  "_SOP",
    }
    return variants.get(release_id, "")

def get_is_fermi(platform):
    """
    :param platform: str

    :return: boolean
    """
    if re.compile(r'FERMI_').match(platform):
        return True
    else:
        return False

def get_platform_components(platform):
    """
    :param is_fermi: boolean

    :return: a list with the components for FERMI or BELL/WATSON
    """
    if not get_is_fermi(platform):
        platform_components = ['OTP', 'NAD', 'TVIP']
    else:
        platform_components = ['OTP-SA', 'OTP-IMX', 'MODEM', 'M4']
    return platform_components

def generate_rows(platform_components):
    """
    :param platform_component: list

    :return: list, [str, dictionary]
    """
    component_dictionary = {}
    ROWS_TEMPLATE = ""
    for component in platform_components:
        last_row = "yes" if component == platform_components[-1] else "no"
        ROWS_TEMPLATE += generate_platform_component_row(component, last_row)
        component_dictionary[component] = ""
    return [ROWS_TEMPLATE, component_dictionary]

def get_sharepoint_platform(release_id=None):
    platforms = {
        'otp-mdm9x28-2.y': "BELL_9x28",
        'otp-mdm9x28-2.50.2.y': "BELL_9x28_CPL3",
        'otp-mdm9x28-le-2-4-2.34.y': "BELL_9x28_CPL1",
        'otp-mdm9x28-2.64.1.y': "BELL_9x28_CPL4",
        'otp-mdm9x28-2.69.0.y': "BELL_9x28_CPL5",
        'otp-mdm9x28-ngecall-toyota-2.y': "BELL_9x28_NGECALL_TOYOTA",
        'otp-mdm9x28-hmc-2.y': "BELL_9x28_HMC",
        'otp-mdm9x50-2.y':  "WATSON",
        'otp-mdm9x50-sop-2.y':  "WATSON_SOP",
    }
    return platforms.get(release_id, "High")


class ChangeLogTicket:
    """
    class to handle tickets read from change_log files
    """
    def __init__(self, aTicket):
        self.ticket = aTicket
        self.otp_version = None
        self.modem_version = None
        self.tvip_version = None
        self.host_version = None

    def __str__(self):
        str_value = "ticket: {0}, otp_version: {1}, modem_version: {2}, tvip_version: {3}, host_version: {4}"
        str_value = str_value.format(self.ticket, self.otp_version if self.otp_version else "-",
                                     self.modem_version if self.modem_version else "-",
                                     self.tvip_version if self.tvip_version else "-",
                                     self.host_version if self.host_version else "-")
        return str_value

    def __eq__(self, other):
        try:
            if self.ticket == other.ticket and self.otp_version == other.otp_version \
                    and self.modem_version == other.modem_version \
                    and self.tvip_version == other.tvip_version \
                    and self.host_version == other.host_version:
                ret_val = True
            else:
                ret_val = False
        except:
            ret_val = False

        return ret_val
# End class change_log_ticket
