#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     rn_generator_framework.py
# *
# * Description:  This python file generates a release notes
# *               for framework
# *
# * Revision History:
# *
# * CR#    Author          Date         Description of Change(s)
# * -----  -------------   ----------   ---------------------------------------
# *        A. Gutierrez    04/15/2015    init version
# *        A. Quintero     05/08/2015    adding KPI section
# *        A. Quintero     05/13/2015    adding unsupported Functionality
# *        A. Quintero     05/14/2015    objects to contain set_ftr_from_text
# *        A. Quintero     06/15/2015    add customer related tickets
# *        A. Quintero     09/11/2015    Fixes for TP_Dpk#2256 findings
# *        A. Quintero     09/15/2015    Fixes for TP_Dpk#2261 findings
# *        A. Quintero     10/12/2015    Fix broken link for EFS sharepoint
# *        A. Quintero     10/15/2015    Findings of RN for TP_HIGH_V03.11.00
# *        A. Quintero     12/15/2015    Fix for duplicated Date: sections
# *  2986  A. Quintero     12/29/2018    include changes without tasks related
# *  2993  A. Quintero     12/30/2015    Findings for TP_HIGH_v03.13.00
# *  3424  A. Quintero     01/06/2016    Findings for TP_HIGH_v03.14.00
# *        A. Quintero     02/08/2016    Add PREVIOUS_BASELINE to the env
# *  3430  A. Quintero     02/08/2016    Findings for TP_HIGH_v03.14.01
# *  3631  A. Quintero     02/10/2016    Findings for TP_HIGH_v03.15.00
# *        D. Castellon    09/01/2018    Add Hal and Framework details
# *****************************************************************************
import sys
import urllib
import http.client
from time import mktime, strptime, time
from datetime import datetime
from itertools import groupby

from cmlib.confluence import CONFLUENCE_URL
from cmlib.jira.query import Query
from cmlib.jira.structures import jira_ticket
from cmlib.jira.util import readTicket, customer_projects, jira_project, get_platform_from_release
from cmlib.documents.release_notes_combined_tp import *
from cmlib.gerrit.query import fetch_merged_revs_by_ticket
from cmlib.kw import query
from cmlib.kw.query import KlocworkQuery
from cmlib.metrics.kpi import kpi_sccd
from cmlib.util import util
from cmlib.util.util import dfs_server
from cmlib.util.rn_utils import filter_db
from cmlib.util.rn_utils import filter_free_string_c
from cmlib.util.rn_utils import filter_programEpic_fix_versions
from cmlib.util.rn_utils import gen_anchord
from cmlib.util.rn_utils import get_baselines
from cmlib.util.rn_utils import get_descendants
from cmlib.util.rn_utils import parse_change_log
from cmlib.util.rn_utils import sort_free_string_c
from cmlib.util.rn_utils import ChangeLogTicket
from cmlib.util.rn_utils import fix_baseline_in_list
from cmlib.util.rn_utils import fetch_review_links
from cmlib.util.rn_utils import update_ticket_baselines_reviews
from cmlib.util.rn_utils import parse_ticket_reviews
from cmlib.util.sanitize import sanitizeString, sanitizePath

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

if len(sys.argv) > 5:
    raise BaseException("ERROR: More parameters than expected were specified")

# Command-line arguments
otp_release_id = sys.argv[1]        # e.g. otp-framework-2.y
otp_baseline = sys.argv[2]          # e.g. otp-framework-2.0.0.0
                                    # or multiple separrated by comma
                                    # e.g. otp-framework-2.0.0.0,otp-framework-2.0.0.1
                                    # or otp-framework-2.0 for Major (delta)
if len(sys.argv) > 3:
    reqs_baseline = sys.argv[3]     # e.g. TP_RE_1810
    otp_arch_baseline = sys.argv[4] # e.g. OTP_ARC_1801
else:
    reqs_baseline = ''
    otp_arch_baseline = ''
    line_versions_file = "line_versions.txt"
    line_files_dir = os.path.join(docdir, otp_release_id, otp_baseline)
    if not os.path.exists(line_files_dir):
        raise FileNotFoundError('Directory not found: {}'.format(line_files_dir))
    versions_path = os.path.join(line_files_dir, line_versions_file)
    with open(versions_path)  as versions_handler:
        versions = versions_handler.read()

        for version_name in versions.splitlines():
            if "OTP_BASELINE" in version_name:
                otp_baseline = (version_name.split("="))[1]
                continue
            if "REQ_BASELINE" in version_name:
                reqs_baseline = (version_name.split("="))[1]
                continue
            if "OTP_ARCH_BASELINE" in version_name:
                otp_arch_baseline = (version_name.split("="))[1]
                continue
        print(r"""OTP_BASELINE={otp}
        REQ_BASELINE={req}
        OTP_ARCH_BASELINE={arch}""".format(otp=otp_baseline,
                                           req=reqs_baseline, arch=otp_arch_baseline))
#end else

# Fixed name resources
otp_versions_file = "otp_versions.txt"
git_change_log_file = "change-log.txt"

# Fixed name variables
release_name = "OTP"
release_id = "TP_HIGH"
new_line = '<br />'
later_related_tag = '<b>Later Related: </b>'
mature_level = [5,7]
not_mature_level = list(range(7))
not_completed_level = list(range(7))
vuc_comp_name_ver = "NA"
app_comp_name_ver = "GCC 6.1.0"
nad_comp_name_ver = "NA"
vuc_comp_vendor = "NA"
app_comp_vendor = "NA"
nad_comp_vendor = "NA"
arch_description = "Architecture baseline for {month} releases."
reqs_description = "Requirements baseline for {month} releases."
reqs_version = "0.1"

UNSUPPORTED_SECTIONS = ""
TBD_SECTIONS = ""

closed_state = util.closed_state
epic_closed_state = util.epic_closed_state
build_base_dir = os.path.join(docdir, otp_release_id)

#Verifying if it is a multiple otp release or not
if len(otp_release_id.split(".")) == len(otp_baseline.split(".")):
   #We have a major instead of a baseline
   util.debug("Processing for Major baseline")
   otp_baseline = get_baselines(build_base_dir, otp_baseline)
elif not isinstance(otp_baseline, list):
   util.debug("Splitting {}".format(otp_baseline))
   otp_baseline = [ x for x in otp_baseline.split(",") if x ]
   otp_baseline = sorted(otp_baseline)

util.debug("OTP Baselines: {}".format(otp_baseline))
last_baseline = otp_baseline[-1]
first_baseline = otp_baseline[0]

# Paths and Anchors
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
sharepoint_base = 'https://continental.sharepoint.com/teams/ext_10001455/Project%20Documents'
testing_href = '{base}/Releases/Public/FRAMEWORK/{release}'
requirements_href = '{base}/Releases/Public/Requirements/{requirements_baseline}_Reqs_Summary.xlsx'
reqs_confluence_href = r'{base}/display/TP/{requirements_baseline}+Summary'
arch_confluence_href = r'{base}/display/TP/{arch_baseline}+Baseline+Summary'
otp_image_loc = r'\\{dfs_server}\TELEMATICS_PLATFORM\TEST_SW\{otp_release}\{c}-devel'.format(dfs_server=dfs_server, otp_release=otp_release_id,c='{}')
doxygen_url = r'{host}/sdk/{otp_release}/{c}/telematics_framework/'.format(host=util.publish_url, otp_release=otp_release_id,c='{}')
oss_packages_docname= 'TP_SW_Module_List.xlsx'
oss_packages_href = '{base}/Project%20Management/Planning/{oss_packages_docname}'


# Document sections
section_4_3   = '<!-- CM_INSERT_POINT_SECTION_4.3 -->'
section_5     = '<!-- CM_INSERT_POINT_SECTION_5 -->'
section_5_1   = '<!-- CM_INSERT_POINT_SECTION_5_1 -->'
section_9_1   = '<!-- CM_INSERT_POINT_SECTION_9.1 -->'
section_9_2   = '<!-- CM_INSERT_POINT_SECTION_9.2 -->'
section_9_3   = '<!-- CM_INSERT_POINT_SECTION_9.3 -->'
section_9_4   = '<!-- CM_INSERT_POINT_SECTION_9.4 -->'
section_10    = '<!-- CM_INSERT_POINT_SECTION_10 -->'
section_11_tp = 'SECTION_11_TEMPLATE_START'
section_11_1  = '<!-- CM_INSERT_POINT_SECTION_11.1 -->'
section_11_2  = '<!-- CM_INSERT_POINT_SECTION_11.2 -->'
section_12_1  = '<!-- CM_INSERT_POINT_SECTION_12.1 -->'
section_12_2  = '<!-- CM_INSERT_POINT_SECTION_12.2 -->'
section_12_3  = '<!-- CM_INSERT_POINT_SECTION_12.3 -->'
section_13    = '<!-- CM_INSERT_POINT_SECTION_13 -->'


#Document settings
TEST_CONFIGURATIONS_TEXT = ""
SECOND_REPO_SYNC = ""
OTP_TARGET = "M=3D1 bootstrap CAS_TARGET_HW=3Dmdm9x28"
SECOND_MAKE = make_code.format(cas_target_hw="CAS_TARGET_HW=3Dmdm9x28")
HW_COMPONENT_NAME = ""
HW_CONFIG_VUC_INFO = ""
HW_SUPPLIER_COMMENTS = "NA"

#Requirements
REQUIREMENTS_LINK = "NA"
REQUIREMENTS_DESCRIPTION = "NA"
REQUIREMENTS_VERSION = "NA"

month=get_month(reqs_baseline)
if month:
    REQUIREMENTS_DESCRIPTION = reqs_description.format(month=month)
    yearmonth = int(reqs_baseline.split("_")[-1])
    if yearmonth >= 1705:
        reqs_confluence_href = reqs_confluence_href.format(base=CONFLUENCE_URL, requirements_baseline=reqs_baseline)
        REQUIREMENTS_LINK = gen_anchord(reqs_confluence_href,'{} Summary'.format(reqs_baseline))
    else:
        requirements_href = requirements_href.format(base=sharepoint_base, requirements_baseline=reqs_baseline)
        REQUIREMENTS_LINK = gen_anchord(requirements_href)
    REQUIREMENTS_VERSION = reqs_version
else:
    util.debug("Invalid Requirements baseline: {}".format(reqs_baseline))

#Architecture
OTP_ARCH_LINK = "NA"
OTP_ARCH_DESCRIPTION = "NA"
OTP_ARCH_VER = "NA"

month=get_month(otp_arch_baseline)
if month:
    OTP_ARCH_DESCRIPTION = arch_description.format(month=month)
    yearmonth = otp_arch_baseline.split("_")[-1]
    otp_arch_href = arch_confluence_href.format(base=CONFLUENCE_URL, arch_baseline=yearmonth)
    OTP_ARCH_LINK = gen_anchord(otp_arch_href,'{} Baseline Summary'.format(yearmonth))
    OTP_ARCH_VER = yearmonth
else:
    util.debug("Invalid OTP Architecture baseline: {}".format(otp_arch_baseline))

UNSUPPORTED_SECTIONS = not_support_txt
TBD_SECTIONS = tbd_txt

OTP_NAME = release_name
SW_CONFIG_COMPILERS_INFO = generate_sw_config_app_row("APP",app_comp_name_ver,app_comp_vendor,"yes")
FLASHING_PROCEDURE = UNSUPPORTED_SECTIONS
SECOND_REPO_SYNC = repo_sync_code
HW_CONFIG_BOARD_LAST_ROW = "no"
SW_CONFIG_EFS_LAST_ROW = "no"
FLASH_IMAGES_FROM_OTP = "NA"
SBL_INFO = "NA"
AT_GMR_FORMAT = "NA"
GMR_STRING = ""
LTE_NAD_DOC_NAME = "NA"
LTE_NAD_DOC_LINK = "NA"
LTE_NAD_DOC_VERSION = "NA"
EFS_VERSION_ANCHOR = "-"
VUC_BUILD_CONFIG = "NA"
SHELL_COMMAND = "NA"
FLASHING_TOOL = "NA"
DEFECTS_DISCLAIMER = defects_disclaimer_code

#Customizable Tables
unsupported_functionalities = ""
system_limitation = ""
integration_observation = ""
COMPONENTS_ROWS_TEMPLATE = generate_platform_component_row('OTP', "yes")

# Main execution
util.header("GETTING OTP SOFTWARE VERSIONS")
PREV_REL_DATE = "-"
PREVIOUS_BASELINE = None

conti_change_doc_list = []
external_change_doc_list = []
otp_versions = []
host_versions = []

# Check for baselines documents
for baseline in otp_baseline:
    build_files_dir = os.path.join(docdir, otp_release_id, baseline)
    change_log_path = os.path.join(build_files_dir, git_change_log_file)
    if not os.path.exists(build_files_dir):
       raise FileNotFoundError('Build not found: {}'.format(build_files_dir))

    OTP_VERSION = "-"
    OTP_HOST_VERSION = "-"
    API_FW_VERSION = "-"

    versions_path = os.path.join(build_files_dir, otp_versions_file)
    with open(versions_path)  as versions_handler:
        versions = versions_handler.read()

        for version_name in versions.splitlines():
            if ("PREV_REL_DATE" in version_name) and (PREV_REL_DATE == "-"):
                PREV_REL_DATE = (version_name.split("="))[1]
                continue
            if ("PREVIOUS_BASELINE" in version_name) and (PREVIOUS_BASELINE is None):
                PREVIOUS_BASELINE = (version_name.split("="))[1]
                continue
            if "OTP_VERSION" in version_name:
                OTP_VERSION = (version_name.split("="))[1]
                if not OTP_VERSION in otp_versions:
                   otp_versions.append(OTP_VERSION)
                continue
            if "OTP_HOST_VERSION" in version_name:
                OTP_HOST_VERSION = (version_name.split("="))[1]
                if not OTP_HOST_VERSION in host_versions:
                   host_versions.append(OTP_HOST_VERSION)
                continue
            if "API_FW_VERSION" in version_name:
                API_FW_VERSION = (version_name.split("="))[1]
                continue

    OTP_VERSION_NUMBER = (OTP_VERSION.split("-"))[1]
    if "framework" in  OTP_VERSION_NUMBER:
        OTP_VERSION_NUMBER += "-" + (OTP_VERSION.split("-"))[2]
    elif "aivc" in OTP_VERSION_NUMBER:
        OTP_VERSION_NUMBER += "-" + (OTP_VERSION.split("-"))[3]
    elif "mdm9x" in OTP_VERSION_NUMBER:
        OTP_VERSION_NUMBER += "-" + (OTP_VERSION.split("-"))[2]

    print(r"""
    OTP_VERSION={otp}
    OTP_HOST_VERSION={host}
    API_FW_VERSION={api_fw}
    PREV_REL_DATE={rel}""".format(otp=OTP_VERSION, host=OTP_HOST_VERSION, api_fw=API_FW_VERSION, rel=PREV_REL_DATE))

    util.header("PARSING ALL INCLUDED CHANGES FROM continental-corporation.com for {}".format(OTP_VERSION))
    change_doc_list = parse_change_log(change_log_path, OTP_VERSION)

    for a_change in change_doc_list:
        # Changes are not being treated as 'commit' unit but 'ticket'
        ticket_name = a_change[2]
        ticket_name = re.sub('[^a-zA-Z0-9#_\-,\s]+', '', ticket_name)
        ticket_name = re.split('[\s]+', ticket_name)

        # TODO: change 'in' for a RegEx
        if "conti" in a_change[5].lower() or ticket_name[-1]: # not the best filter but works right no
            if len(ticket_name) > 1:
                for single_ticket in ticket_name:
                    aTicket = ChangeLogTicket(single_ticket)
                    aTicket.otp_version = OTP_VERSION
                    if aTicket not in conti_change_doc_list:
                        conti_change_doc_list.append(aTicket)
                        util.debug("Appending {} to the list: {}".format(single_ticket, aTicket))
                    else:
                        util.debug("{} already in the list".format(aTicket))
            elif ticket_name:
                if ticket_name[-1]:
                    aTicket = ChangeLogTicket(ticket_name[-1])
                    aTicket.otp_version = OTP_VERSION
                    if aTicket not in conti_change_doc_list:
                        conti_change_doc_list.append(aTicket)
                        util.debug("Appending {} to the list: {}".format(ticket_name[-1], aTicket))
                    else:
                        util.debug("{} already in the list".format(aTicket))
                else:
                    print('Not including commit without id: ', a_change[6])
        else:
            external_change_doc_list.append(a_change)

#END Check for baselines documents

LAST_OTP_VERSION = OTP_VERSION
LAST_OTP_VERSION_NUMBER = OTP_VERSION_NUMBER
LAST_HOST_VERSION = OTP_HOST_VERSION
HOST_VERSION_NUMBER = OTP_HOST_VERSION.split("-")[-1]
util.debug("otp_versions: {}".format(otp_versions))
util.debug("LAST_HOST_VERSION: {}".format(LAST_HOST_VERSION))
util.debug("HOST_VERSION_NUMBER: {}".format(HOST_VERSION_NUMBER))
util.debug("host_versions: {}".format(host_versions))
util.debug("LAST_OTP_VERSION: {}".format(LAST_OTP_VERSION))
util.debug("API_FW_VERSION: {}".format(API_FW_VERSION))
DOXYGEN_LABEL = "Doxygen APIs:"
doxygen_url = doxygen_url.format(LAST_OTP_VERSION)
DOXYGEN_LINK = gen_anchord(doxygen_url,doxygen_url)

OTP_FW_IMAGE_LOCATION = gen_anchord(otp_image_loc.format(LAST_OTP_VERSION))

util.debug("PREV_REL_DATE: {}".format(PREV_REL_DATE))
previous_release_date = strptime(PREV_REL_DATE, "%a %b %d %H:%M:%S %Y %z")

#Host versions
util.header("GETTING HOST SOFTWARE VERSIONS")
host_release_id = "otp-host-1.y"
otp_host_versions = []
for baseline in host_versions:
    build_files_dir = os.path.join(docdir, host_release_id, baseline)
    if not os.path.exists(build_files_dir):
       raise FileNotFoundError('Host directory not found: {}'.format(build_files_dir))
    change_log_path = os.path.join(build_files_dir, git_change_log_file)
    util.header("PARSING ALL INCLUDED CHANGES FROM continental-corporation.com for {}".format(baseline))
    try:
        host_change_doc_list = parse_change_log(change_log_path, baseline)
        for a_change in host_change_doc_list:
            # Changes are not being treated as 'commit' unit but 'ticket'
            ticket_name = a_change[2]
            ticket_name = re.sub('[^a-zA-Z0-9#_\-,\s]+', '', ticket_name)
            ticket_name = re.split('[\s]+', ticket_name)

            # TODO: change 'in' for a RegEx
            if "conti" in a_change[5].lower() or ticket_name[-1]: # not the best filter but works right now
                if len(ticket_name) > 1:
                    for single_ticket in ticket_name:
                        aTicket = ChangeLogTicket(single_ticket)
                        aTicket.host_version = baseline
                        if aTicket not in conti_change_doc_list:
                            conti_change_doc_list.append(aTicket)
                            util.debug("Appending {} to the list: {}".format(single_ticket, aTicket))
                        else:
                            util.debug("{} already in the list".format(aTicket))
                elif ticket_name:
                    if ticket_name[-1]:
                        aTicket = ChangeLogTicket(ticket_name[-1])
                        aTicket.host_version = baseline
                        if aTicket not in conti_change_doc_list:
                            conti_change_doc_list.append(aTicket)
                            util.debug("Appending {} to the list: {}".format(ticket_name[-1], aTicket))
                        else:
                            util.debug("{} already in the list".format(aTicket))
                    else:
                        print('Not including commit without id: ', a_change[6])
        otp_host_versions.append(baseline)
    except BaseException:
        util.warning("Error when opening {}. Skipping!".format(change_log_path))
        #End host_change_doc_list
#End host versions

valid_versions = otp_versions + otp_host_versions
util.debug("Versions in scope: {}".format(valid_versions))
all_tickets = []
all_included_epic = []
all_included_defects = []
all_included_subtasks = []
all_included_stories = []
all_included_enablerstories = []
programEpic_tickets = []  # those which crstatus > 5
remaining_cr = []
new_defect = []
all_remaining_defects = []   # not only those created after the previous release
all_merged_defects = []  # Defects merged/to be merged
not_programEpic_tickets = []  # those which crstatus < 6
past_programEpic_tickets = [] # those from past releases with crstatus < 9
all_customer_problem = []   # Holds all the customer ticket currently open
solved_customer_ticket = []  # Contains all those customer Epics/Defects 'solved'
ongoing_customer_problem = []  # Contains all those tickets worked release

# default values
valid_tickets = []

jira_querier = Query()

#Reading Jira Tickets
util.header("Verifying tickets in Jira")
util.header2("Add tickets from change-log.txt")
for one_ticket in reversed(conti_change_doc_list):
    a_ticket = one_ticket.ticket
    OTP_VERSION = one_ticket.otp_version
    OTP_HOST_VERSION = one_ticket.host_version

    if a_ticket not in valid_tickets:
        try:
            cr_info = jira_querier.get_ticket_info(a_ticket)
            if (cr_info != ['']) and (cr_info):
                valid_tickets.append(a_ticket)
                temp_change = jira_ticket()
                ticket_project, ticket_number = a_ticket.split('-')
                temp_change.set_project(ticket_project)
                temp_change.set_number(ticket_number)
                util.debug(temp_change.get_display())
                temp_change = readTicket(temp_change,cr_info,jira_querier)
                #Verifying Review link
                if not temp_change.get_review_link():
                    #Review Link field empty. Fetching reviews from gerrit
                    util.debug("Fetching gerrit reviews for {}...".format(a_ticket))
                    review_link = fetch_review_links(a_ticket)
                    print("Fetched Review link: {}".format(review_link))
                    temp_change.set_review_link(review_link)
                integrated_into = temp_change.get_free_string_c()
                temp_fsc = []
                int_into = []
                if OTP_VERSION:
                    temp_fsc.append(OTP_VERSION)
                if OTP_HOST_VERSION:
                    temp_fsc.append(OTP_HOST_VERSION)
                util.debug("change-log entry for: {}".format(temp_fsc))
                if integrated_into:
                    for baseline in integrated_into:
                        print("Integrated into: {}".format(baseline))
                        if baseline in temp_fsc:
                            #Jira information and change-log match
                            util.debug("Appending {}".format(baseline))
                            int_into.append(baseline)
                        elif baseline in valid_versions:
                            #Info from Jira does not match with change-log, at least for now
                            util.debug("Appending +{}".format(baseline))
                            int_into.append("+{}".format(baseline))
                        else:
                            util.debug("Ignoring {} as it is out of scope!".format(baseline))
                else:
                    util.debug("Integrated into: None")
                if temp_fsc:
                    for baseline in temp_fsc:
                        util.debug("temp_fsc: {}".format(baseline))
                        if baseline not in integrated_into:
                            util.debug("Appending *{}".format(baseline))
                            int_into.append("*{}".format(baseline))
                temp_change.set_free_string_c(int_into)
                for fsc in temp_change.get_free_string_c():
                    util.debug(fsc)
                util.debug("Appending Jira ticket {}".format(temp_change))
                all_tickets.append(temp_change)
            else:
                util.warning("{0} not in Jira or is not accessible".format(a_ticket))
        except urllib.error.HTTPError:
            util.warning("Something happened, please check the upper queries")
        except Exception as e:
            util.warning("Unexpected error!: {}".format(e.args))
    else:
        util.debug("{} already retrieved. Looking for it!".format(a_ticket))
        #Looking downside up
        ticket_index = None
        ticket_found = False
        for n, aTicket in enumerate(all_tickets):
            if aTicket.get_display() == a_ticket:
                util.debug("{} found [{}]!".format(a_ticket,n))
                ticket_index = n
                ticket_found = True
                break
        if ticket_found:
            util.debug("Analyzing baselines of {}".format(all_tickets[ticket_index].get_display()))
            integrated_into = all_tickets[ticket_index].get_free_string_c()
            util.debug("Integrated into: {}".format(integrated_into))
            if OTP_VERSION:
                integrated_into = fix_baseline_in_list(OTP_VERSION, integrated_into)
            if OTP_HOST_VERSION:
                integrated_into = fix_baseline_in_list(OTP_HOST_VERSION, integrated_into)
            util.debug("Updated Integrated into: {}".format(integrated_into))
            util.debug("Updating baselines of {}".format(all_tickets[ticket_index].get_display()))
            all_tickets[ticket_index].set_free_string_c(integrated_into)
        #end if ticket_found

# add CRs/Defects/Stories/Sub-tasks marked for the component releases
util.header2("add CRs/Defects/Stories/Sub-tasks marked for the component releases")

util.header3('app component')
for a_otp_version in otp_versions:
    otp_changes_free = jira_querier.get_tickets_by_integrated_into(a_otp_version)

    for otp_ticket in otp_changes_free:
        otp_display = sanitizeString(otp_ticket.get_display())
        request_type = otp_ticket.get_request_type()

        warning = 'WARNING: {} not related to an entry in change-log'
        for included_cr in all_tickets:
            included_display = sanitizeString(included_cr.get_display())
            if otp_display == included_display:
                break
        else:
            print(warning.format(otp_display))
            temp_fsc = []
            integrated_into = otp_ticket.get_free_string_c()
            for baseline in integrated_into:
                if baseline in valid_versions:
                    temp_fsc.append('+' + baseline)
            util.debug("Integrated into: {}".format(temp_fsc))
            otp_ticket.set_free_string_c(temp_fsc)

            #Verifying Review link
            if not otp_ticket.get_review_link():
                #Review Link field empty. Fetching reviews from gerrit
                util.debug("Fetching gerrit reviews for {}...".format(otp_display))
                review_link = fetch_review_links(otp_display)
                print("Fetched Review link: {}".format(review_link))
                otp_ticket.set_review_link(review_link)


            all_tickets.append(otp_ticket)

util.header3('otp-host component')
for a_host_version in host_versions:
    host_changes_free = jira_querier.get_tickets_by_integrated_into(a_host_version)

    for host_ticket in host_changes_free:
        host_display = host_ticket.get_display()
        request_type = host_ticket.get_request_type()

        warning = 'WARNING: {} not related to an entry in change-log'
        for included_cr in all_tickets:
            included_display = sanitizeString(included_cr.get_display())
            if host_display == included_display:
                break
        else:
            print(warning.format(host_display))
            temp_fsc = []
            integrated_into = host_ticket.get_free_string_c()
            for baseline in integrated_into:
                if baseline in valid_versions:
                    temp_fsc.append('+' + baseline)
            util.debug("Integrated into: {}".format(temp_fsc))
            host_ticket.set_free_string_c(temp_fsc)

            #Verifying Review link
            if not host_ticket.get_review_link():
                #Review Link field empty. Fetching reviews from gerrit
                util.debug("Fetching gerrit reviews for {}...".format(host_display))
                review_link = fetch_review_links(host_display)
                print("Fetched Review link: {}".format(review_link))
                host_ticket.set_review_link(review_link)

            all_tickets.append(host_ticket)

util.header2("All remaining Defects")
variant = get_platform_from_release(otp_release_id)
for defect in jira_querier.get_remaining_tickets(variant,aOtpRelease=otp_release_id):
    defect_head = defect.get_summary().lower()
    creation_date = defect.get_creation_date_struct()
    defect_number = defect.get_display()

    for otp_filter in otp_baseline:
        if (previous_release_date < creation_date) or (otp_filter in defect_head):
            if defect_number not in [pr.get_display() for pr in new_defect]:
                new_defect.append(defect)
                util.debug("Appending new Defects {}:{}".format(defect_number,defect_head))
    if defect.get_status().lower() == "approval":
        all_merged_defects.append(defect)
        util.debug("Appending merged Defect {}:{}".format(defect_number,defect_head))
    else:
        all_remaining_defects.append(defect)
        util.debug("Appending open Defect {}:{}".format(defect_number,defect_head))


util.header2('Getting all Resolved Customer Epic/Defect')
try:
    cps = customer_projects[otp_release_id]
except KeyError:
    #No customers for release
    cps = None

if cps:
    util.header2('Getting all Resolved Customer Epic/Defect')
    for change in all_tickets:
        if '?' not in ','.join(sorted(change.get_free_string_c(),reverse=True)):
            change.determine_customer(jira_project)
            if change.get_customer() in cps:
                ct_status = change.get_status().lower()
                if ct_status in closed_state or ct_status in epic_closed_state:
                    if ct_status != "closed":
                        solved_customer_ticket.append(change)
                        util.debug("Appending Solved Customer {}".format(change.get_display()))
                else:
                    ongoing_customer_problem.append(change)
                    util.debug("Appending Ongoing Customer {}".format(change.get_display()))
            else:
                util.debug("Customer {} not valid for {}".format(change.get_customer(),change.get_display()))
        else:
            util.debug("Customer ticket not considered: {} as of {}".format(change.get_display(),','.join(sorted(change.get_free_string_c(),reverse=True))))


    # Open customer Epic/Defect
    util.header2('Getting all Open Customer Epic/Defect')
    for customer_ticket in jira_querier.get_customer_tickets(otp_release_id):
        status_lower = customer_ticket.get_status().lower()
        if status_lower not in closed_state and status_lower not in epic_closed_state:
            customer_ticket.determine_customer(jira_project)
            if customer_ticket.get_customer() in cps:
                if status_lower in ["in progress"]:
                    if customer_ticket not in ongoing_customer_problem:
                        ongoing_customer_problem.append(customer_ticket)
                        util.debug("Appending Ongoing Customer {}".format(customer_ticket.get_display()))
                    else:
                        util.debug("{} already in Ongoing Customer tickets".format(customer_ticket.get_display()))
                else:
                    all_customer_problem.append(customer_ticket)
                    util.debug("Appending Open Customer {}".format(customer_ticket.get_display()))
            else:
                util.debug("Customer {} not valid for {}".format(customer_ticket.get_customer(),customer_ticket.get_display()))
else:
    util.debug("No customers for {}; skipping!".format(otp_release_id))

# ProgramEpic tickets
util.header2("Getting current ProgramEpic tickets")
rel_baseline_parts = otp_versions[0].split(".")
rel_base_number = ".".join(rel_baseline_parts[:-1]) + "."
for programEpic_ticket in jira_querier.get_programEpic_tickets(rel_base_number):
    util.debug("FML: {} for {}".format(programEpic_ticket.iFml,programEpic_ticket.get_display()))
    if programEpic_ticket.iFml and int(programEpic_ticket.iFml) in mature_level:
        programEpic_tickets.append(programEpic_ticket)
    else:
        not_programEpic_tickets.append(programEpic_ticket)

util.header2("Getting ProgramEpic tickets")
past_programEpic_tickets.extend(jira_querier.get_programEpics_major(otp_versions[0]))

#End Jira Tickets

util.header("Classifying tickets")

for a_ticket in all_tickets:
    request_type = a_ticket.get_request_type()
    if "Epic" in request_type:
        all_included_epic.append(a_ticket)
    elif "Problem Report" in request_type:
        all_included_defects.append(a_ticket)
    elif "Sub-task" in request_type:
        all_included_subtasks.append(a_ticket)
    elif "Story" in request_type:
        all_included_stories.append(a_ticket)
    else:
        util.debug('WARNING: not able to categorize {} in: {}'.format(request_type, a_ticket))

util.header2("All included CRs:")
for change in all_included_epic:
    print(change)

util.header2("All included Defects:")
for change in all_included_defects:
    print(change)

util.header2("All included Stories:")
for change in all_included_stories:
    print(change)

util.header2("All included Sub-tasks:")
for change in all_included_subtasks:
    print(change)

util.header2("All remaining Defects:")
for change in new_defect:
    print(change)

util.header2("All remaining CRs:")
for change in remaining_cr:
    print(change)

util.header2("All solved customer tickets:")
for customer in solved_customer_ticket:
    print(customer)

util.header2("All ongoing customer tickets:")
for customer in ongoing_customer_problem:
    print(customer)

util.header2("All open customer tickets:")
for customer in all_customer_problem:
    print(customer)

util.header2("All programepics in 5,7:")
for programEpic in programEpic_tickets:
    print(programEpic)

util.header2("All programepics not in 5 nor 7:")
for programEpic in not_programEpic_tickets:
    print(programEpic)

util.header2("All past programepics:")
for programEpic in past_programEpic_tickets:
    print(programEpic)

util.header('KPI Stuff')
kpi_list = []
util.header2('sccd')

baselines = [("OTP", LAST_OTP_VERSION)]
print(baselines)
for tag, baseline in baselines:
    if tag == 'OTP':
        mod = None  #to be defined when project for framework is created

    if mod:
        server = util.klocwork_projects[mod]['server']
        project = util.klocwork_projects[mod]['project']
        build = baseline.upper() if tag != 'MODEM' else baseline
        base = PREVIOUS_BASELINE.split('-')[-1] if PREVIOUS_BASELINE else None
        kw_querier = KlocworkQuery(project, server, build, base)
        queries = [kw_querier.get_query('C & C++', only_open=True), kw_querier.get_query('Misra mandatory', only_open=True)]
        actual = 0
        comments = 'server: {server} <br />'.format(server=server)
        comments += 'project: {project} <br />'.format(project=project)
        comments += 'build: {build} <br />'.format(build=build)
        comments += 'query: '

        try:
            for category_queries in queries:
                title = category_queries[0]
                code = kw_querier.project_queries[title]['query']
                for query_cmd in category_queries[1:]:  # after the title
                    report = kw_querier.search(query=query_cmd)
                    actual += len(report)
                comments += r"'{title}',".format(title=title)
            kpi_static = kpi_sccd(actual=actual, comments=comments, description=project)
        except urllib.error.HTTPError:
            util.warning("Something happened, please check the upper queries")
            kpi_static = kpi_sccd(actual=-1, comments=comments)
        except http.client.RemoteDisconnected:
            util.warning("Remote end closed connection without response, skipping")
            kpi_static = kpi_sccd(actual=-1, comments=comments)
        except urllib.error.URLError:
            util.warning("Something happened, please check the upper queries")
            kpi_static = kpi_sccd(actual=-1, comments=comments)

        kpi_list.append(kpi_static)

    else:
        util.warning('NO KPI information available for {tag}'.format(tag=tag))

util.header("GENERATING DOCUMENT")
mydir = os.path.dirname(__file__)
template_doc = os.path.join(mydir, r"cmlib/documents/TP_HIGH_RN_COMBINED_TEMPLATE.mht")
template_doc = sanitizePath(template_doc)
HTP_rn = tp_rn_doc(template_doc, otp_versions[0])

rel_baseline_base = OTP_VERSION
testing_href = testing_href.format(base=sharepoint_base, release=rel_baseline_base)
TESTING_SHAREPOINT = gen_anchord(testing_href, rel_baseline_base)

OTP_TARGET = OTP_TARGET.format(LAST_HOST_VERSION)
oss_packages_href = oss_packages_href.format(base=sharepoint_base, oss_packages_docname=oss_packages_docname)
OSS_PACKAGE_LINK = gen_anchord(oss_packages_href)

util.header2('Section 2.1: Scope')
HTP_rn.remove_tp_bell_baselines_text()
HTP_rn.remove_tp_high_baselines_text()

util.header2('Section 2.2: Identification')
HTP_rn.remove_sw_component_text()

util.header2('Section 3: Documentation Baseline')
HTP_rn.remove_lte_nad_row_text()

util.header2('Section 4.1: API Changes')
API_HAL_VERSION_CODE = ""
if not API_FW_VERSION == "-":
    API_FW_VERSION_CODE = api_version_code.format(version=API_FW_VERSION,component="FW")
    util.debug("API FW VERSION: {}".format(API_FW_VERSION))
    API_FW_VERSION_CODE += api_version_separator
else:
    API_FW_VERSION_CODE = ""

UNSUPPORTED_FUNCTIONALITIES_ROWS = fill_row_content_framework(COMPONENTS_ROWS_TEMPLATE,
                                                              unsupported_functionalities)
SYSTEM_LIMITATION_ROWS = fill_row_content_framework(COMPONENTS_ROWS_TEMPLATE,
                                                    system_limitation)
INTEGRATION_OBSERVATIONS_ROWS = fill_row_content_framework(COMPONENTS_ROWS_TEMPLATE,
                                                           integration_observation)
util.header2('Section 9.6: External Documents')
util.debug('External documents not for Framework Only. Removing section!')
HTP_rn.remove_external_documents()

HTP_rn.update_tokens("TITLE.GMR_STRING", GMR_STRING)
HTP_rn.update_tokens("TITLE.RELEASE_NAME", LAST_OTP_VERSION)
HTP_rn.update_tokens("TITLE.RELEASE_CURRENT", LAST_OTP_VERSION)
HTP_rn.update_tokens("TITLE.RELEASE_LONG_DATE", datetime.now().strftime("%d %b %Y"))
HTP_rn.update_tokens("TITLE.RELEASE_DATE", datetime.now().strftime("%m/%d/%Y"))
HTP_rn.update_tokens("TITLE.PREVIOUS_RELEASE_DATE", PREV_REL_DATE)
HTP_rn.update_tokens("TITLE.OTP_VERSION_NAME", LAST_OTP_VERSION)
HTP_rn.update_tokens("TITLE.OTP_VERSION_NUMBER", OTP_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.OTP_HAL_VERSION_NAME", "")
HTP_rn.update_tokens("TITLE.OTP_HAL_VERSION_NUMBER", "")
HTP_rn.update_tokens("TITLE.OTP_FRAMEWORK_VERSION_NAME", LAST_OTP_VERSION)
HTP_rn.update_tokens("TITLE.OTP_FRAMEWORK_VERSION_NUMBER", LAST_OTP_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.HOST_VERSION_NAME", LAST_HOST_VERSION)
HTP_rn.update_tokens("TITLE.HOST_VERSION_NUMBER", HOST_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.MODEM_VERSION_NUMBER", "")
HTP_rn.update_tokens("TITLE.MODEM_VERSION_NAME", "")
HTP_rn.update_tokens("TITLE.EFS_VERSION_ANCHOR", EFS_VERSION_ANCHOR)
HTP_rn.update_tokens("TITLE.TEST_CONFIGURATIONS_TEXT", TEST_CONFIGURATIONS_TEXT)
HTP_rn.update_tokens("TITLE.REQUIREMENTS_LINK", REQUIREMENTS_LINK)
HTP_rn.update_tokens("TITLE.REQUIREMENTS_DESCRIPTION", REQUIREMENTS_DESCRIPTION)
HTP_rn.update_tokens("TITLE.REQUIREMENTS_VERSION", REQUIREMENTS_VERSION)
HTP_rn.update_tokens("TESTING.TESTING_SHAREPOINT", TESTING_SHAREPOINT)
HTP_rn.update_tokens("TITLE.LTE_NAD_DOC_NAME", LTE_NAD_DOC_NAME)
HTP_rn.update_tokens("TITLE.LTE_NAD_DOC_LINK", LTE_NAD_DOC_LINK)
HTP_rn.update_tokens("TITLE.LTE_NAD_DOC_VERSION", LTE_NAD_DOC_VERSION)
HTP_rn.update_tokens("TITLE.OTP_TARGET", OTP_TARGET)
HTP_rn.update_tokens("TITLE.FLASHING_PROCEDURE", FLASHING_PROCEDURE)
HTP_rn.update_tokens("TITLE.FLASHING_TOOL", FLASHING_TOOL)
HTP_rn.update_tokens("TITLE.SBL_INFO", SBL_INFO)
HTP_rn.update_tokens("TITLE.HW_COMPONENT_NAME", HW_COMPONENT_NAME)
HTP_rn.update_tokens("TITLE.HW_SUPPLIER_COMMENTS", HW_SUPPLIER_COMMENTS)
HTP_rn.update_tokens("TITLE.HW_CONFIG_BOARD_LAST_ROW", HW_CONFIG_BOARD_LAST_ROW)
HTP_rn.update_tokens("TITLE.HW_CONFIG_VUC_INFO", HW_CONFIG_VUC_INFO)
HTP_rn.update_tokens("TITLE.SW_CONFIG_EFS_LAST_ROW", SW_CONFIG_EFS_LAST_ROW)
HTP_rn.update_tokens("TITLE.SW_CONFIG_COMPILERS_INFO", SW_CONFIG_COMPILERS_INFO)
HTP_rn.update_tokens("TITLE.AT_GMR_FORMAT", AT_GMR_FORMAT)
HTP_rn.update_tokens("TITLE.FLASH_IMAGES_FROM_OTP", FLASH_IMAGES_FROM_OTP)
HTP_rn.update_tokens("TITLE.OTP_IMAGE_LOCATION", OTP_FW_IMAGE_LOCATION)
HTP_rn.update_tokens("TITLE.DOXYGEN_LABEL", DOXYGEN_LABEL)
HTP_rn.update_tokens("TITLE.DOXYGEN_LINK", DOXYGEN_LINK)
HTP_rn.update_tokens("TITLE.TVIP_ICD_RH850_LABEL", "")
HTP_rn.update_tokens("TITLE.TVIP_ICD_RH850_LINK", "")
HTP_rn.update_tokens("TITLE.OTP_ARCH_LINK", OTP_ARCH_LINK)
HTP_rn.update_tokens("TITLE.OTP_ARCH_DESCRIPTION", OTP_ARCH_DESCRIPTION)
HTP_rn.update_tokens("TITLE.OTP_ARCH_VER", OTP_ARCH_VER)
HTP_rn.update_tokens("TITLE.SECOND_REPO_SYNC", SECOND_REPO_SYNC)
HTP_rn.update_tokens("TITLE.SECOND_MAKE", SECOND_MAKE)
HTP_rn.update_tokens("TITLE.SHELL_COMMAND", SHELL_COMMAND)
HTP_rn.update_tokens("TITLE.OSS_PACKAGE_LINK", OSS_PACKAGE_LINK)
HTP_rn.update_tokens("TITLE.BUILD_CONFIG", VUC_BUILD_CONFIG)
HTP_rn.update_tokens("TITLE.INSERT_TBD", TBD_SECTIONS)
HTP_rn.update_tokens("TITLE.VARIANT", variant)
HTP_rn.update_tokens("TITLE.DEFECTS_DISCLAIMER", DEFECTS_DISCLAIMER)
HTP_rn.update_tokens("TITLE.API_HAL_VERSION_CODE", API_HAL_VERSION_CODE)
HTP_rn.update_tokens("TITLE.API_FW_VERSION_CODE", API_FW_VERSION_CODE)
HTP_rn.update_tokens("TITLE.OTP_NAME", OTP_NAME)
HTP_rn.update_tokens("TITLE.OTP_REPO_NAME", LAST_OTP_VERSION)
HTP_rn.update_tokens("TITLE.OTP_RELEASE_ID", OTP_NAME)
HTP_rn.update_tokens("TABLE.UNSUPPORTED_FUNCIONALITY_ROWS", UNSUPPORTED_FUNCTIONALITIES_ROWS)
HTP_rn.update_tokens("TABLE.SYSTEM_LIMITATIONS_ROWS", SYSTEM_LIMITATION_ROWS)
HTP_rn.update_tokens("TABLE.INTEGRATION_OBSERVATIONS_ROWS", INTEGRATION_OBSERVATIONS_ROWS)

util.header2('Filtering unwanted projects from all sets')
all_customer_problem = list(filter(filter_db, all_customer_problem))
all_included_epic = filter(filter_db, all_included_epic)
all_included_defects = list(filter(filter_db, all_included_defects))
all_remaining_defects = list(filter(filter_db, all_remaining_defects))
new_defect = filter(filter_db, new_defect)
ongoing_customer_problem = list(filter(filter_db, ongoing_customer_problem))
solved_customer_ticket = filter(filter_db, solved_customer_ticket)

util.header2('Filtering Solved Defects from Remaining Defects')
included_tickets = []
for ticket in all_included_defects:
    included_tickets.append(ticket.get_display().strip())

util.debug(included_tickets)
all_remaining_defects = [ change for change in all_remaining_defects if change.get_display().strip() not in included_tickets ]

util.header2('Filtering Solved Defects from Merged Defects')
all_merged_defects = [ change for change in all_merged_defects if change.get_display().strip() not in included_tickets ]


util.header2('Filtering current and future programEpics from past programEpic tickets')
past_programEpic_tickets = list(filter(lambda change: filter_programEpic_fix_versions(change,otp_versions[0]), past_programEpic_tickets))


util.header2('Section 4.3: ProgramEpic Tickets')
for programEpic_ticket in programEpic_tickets:
    pe_id = programEpic_ticket.get_display()
    pe_summary = programEpic_ticket.get_summary()
    pe_status = programEpic_ticket.iFml if programEpic_ticket.iFml else "0"
    pe_pe_planned_for_release = ",".join(programEpic_ticket.get_fix_versions())

util.header2('Section 5: Unsupported functionality')
for programEpic_ticket in not_programEpic_tickets:
    pe_id = programEpic_ticket.get_display()
    pe_summary = programEpic_ticket.get_summary()
    pe_status = programEpic_ticket.iFml if programEpic_ticket.iFml else "0"
    pe_pe_planned_for_release = ",".join(programEpic_ticket.get_fix_versions())

util.header2('Section 5.1: ProgramEpics not completed from past releases')
#Sorting by Release
for programEpic_ticket in past_programEpic_tickets:
    pe_id = programEpic_ticket.get_display()
    pe_pe_specification = programEpic_ticket.get_summary()
    pe_status = programEpic_ticket.iFml if programEpic_ticket.iFml else "0"
    if int(pe_status) in mature_level:
        pe_id = "*{}".format(pe_id)
    pe_pe_planned_for_release = ",".join(programEpic_ticket.get_fix_versions())

util.header2('Section 5.2: Unsupported functionality in each module')
HTP_rn.remove_unsupported_functionality_text()

util.header2('Section 6.1: Build Info')
HTP_rn.remove_hw_install_text()
HTP_rn.remove_modem_config_manager()
HTP_rn.remove_pdp_profiles()

util.header2('Section 7: Target environment and Compatibility')
HTP_rn.remove_hw_config_text()
HTP_rn.remove_at_gmr_cmds_text()
HTP_rn.remove_banner_text()
HTP_rn.remove_linux_kernel_version_text()
HTP_rn.remove_sw_config_text()

util.header2('Section 8: System Limitations and Constraints')
HTP_rn.remove_hw_component_limitations()

util.header('Section 9: Changes to product configuration')

#Creating "indexes"
included_subtask_ids = [ x.get_display() for x in all_included_subtasks ]
included_story_ids = [ x.get_display() for x in all_included_stories ]
included_enablerstory_ids = [ x.get_display() for x in all_included_enablerstories ]
included_defect_ids = [ x.get_display() for x in all_included_defects ]

util.header2('Section 9.4: Sub-tasks Implemented in This Release')
all_included_subtasks = sorted(all_included_subtasks, key=lambda change: sort_free_string_c(change))
for key, group in groupby(all_included_subtasks, key=lambda change: sort_free_string_c(change)):
    length = 0
    for task in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        task_id = task.get_display()
        task_head = task.get_summary()
        task_status = task.get_status()
        task_baseline = ','.join(sorted(task.get_free_string_c(),reverse=True))
        task_review_link = task.get_review_link() if task.get_review_link() else util.VOID
        util.debug("Processing Sub-task_review_link: " + task_review_link)
        task_review = parse_ticket_reviews(task_review_link)

        task_review = '&lt;void&gt;' if task_review == util.VOID else task_review

        if task_status.lower() != 'rejected':
            row_color = None if task_status.lower() in closed_state else 'red'
            included_task_row = HTP_rn.get_included_txt(task_id, task_head, task_status, task_review, task_baseline, row_color, section = 'Subtask')
            HTP_rn.insert_text(included_task_row, section_9_4)
            length += 1
        else:
            util.debug("{} ommited becasue of {}".format(task_id, task_status))

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_9_4, division), section_9_4)


util.header2('Section 9.3: Stories Implemented in This Release')
all_included_stories = sorted(all_included_stories, key=lambda change: sort_free_string_c(change))
for key, group in groupby(all_included_stories, key=lambda change: sort_free_string_c(change)):
    length = 0
    for story in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        story_id = story.get_display()
        story_head = story.get_summary()
        story_status = story.get_status()
        story_baseline = ','.join(sorted(story.get_free_string_c(),reverse=True))
        story_review_link = story.get_review_link() if story.get_review_link() else util.VOID

        #Story may not be implemented directly, look for the task/story used
        if '+' in story_baseline:
            util.debug("{} not implemented directly. Looking for descendents".format(story_id))
            story_id, story_baseline, story_review_link = get_descendants(story, jira_querier, story_id, story_baseline, story_review_link, included_subtask_ids, all_included_subtasks, included_story_ids, included_enablerstory_ids, all_included_stories, all_included_enablerstories, included_defect_ids, all_included_defects)

            if story_id != story.get_display():
                util.debug("{} to  be updated for baselines and/or reviews from children".format(story.get_display()))
                update_ticket_baselines_reviews(story.get_display(),story_baseline,story_review_link,all_included_stories)
                #Sorting new baselines
                story_baseline = ','.join(sorted(story_baseline.split(', '),reverse=True))
                util.debug("New baselines: {}".format(story_baseline))
        #End Story may not be implemented directly

        util.debug("Processing story_review_link: " + story_review_link)
        story_review = parse_ticket_reviews(story_review_link)

        story_review = '&lt;void&gt;' if story_review == util.VOID else story_review

        if story_status.lower() != 'rejected':
            row_color = None if story_status.lower() in closed_state else 'red'
            included_story_row = HTP_rn.get_included_txt(story_id, story_head, story_status, story_review, story_baseline, row_color, section = 'Story')
            HTP_rn.insert_text(included_story_row, section_9_3)
            length += 1
        else:
            util.debug("{} ommited because of {}".format(story_id, story_status))

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_9_3, division), section_9_3)


util.header2('Section 9.2: Defects Corrected in This Release')
all_included_defects = sorted(all_included_defects)

for key, group in groupby(all_included_defects, key=lambda change: change.get_severity()):
    length = 0
    for defect in sorted(group, key=lambda s_change: s_change.get_status(), reverse=True):
        defect_id = defect.get_display()
        defect_head = defect.get_summary()
        defect_status = defect.get_status() if defect.iResponsible_organization == 'Telematics Platform' else "{} <br> ({})".format(defect.get_status(), defect.iResponsible_organization)
        defect_severity = str(defect.get_severity())
        defect_baseline = ','.join(sorted(defect.get_free_string_c(),reverse=True))

        defect_ftr_str = defect.get_review_link()
        if not defect_ftr_str:
            defect_ftr_str = util.VOID

        #Defect may not be implemented directly, look for the task/story used
        if '+' in defect_baseline:
            util.debug("{} not implemented directly. Looking for descendents".format(defect_id))
            defect_id, defect_baseline, defect_ftr_str = get_descendants(defect, jira_querier, defect_id, defect_baseline, defect_ftr_str, included_subtask_ids, all_included_subtasks, included_story_ids, included_enablerstory_ids, all_included_stories, all_included_enablerstories, included_defect_ids, all_included_defects)

            if defect_id != defect.get_display():
                util.debug("{} to  be updated for baselines and/or reviews from children".format(defect.get_display()))
                update_ticket_baselines_reviews(defect.get_display(),defect_baseline,defect_ftr_str,all_included_defects)
                #Sorting new baselines
                defect_baseline = ','.join(sorted(defect_baseline.split(', '),reverse=True))
                util.debug("New baselines: {}".format(defect_baseline))

        #End Defect may not be implemented directly

        util.debug("Processing defect_ftr_str: {}".format(defect_ftr_str))
        defect_review = parse_ticket_reviews(defect_ftr_str)

        defect_review = '&lt;void&gt;' if defect_review == util.VOID else defect_review

        if defect_status != 'rejected':
            row_color = None if defect.get_status().lower() in closed_state or defect.get_status().lower() == 'in progress' else 'red'
            included_row = HTP_rn.get_included_txt(defect_id, defect_head, defect_status, defect_review, defect_baseline, row_color, severity = defect_severity, section = 'Defect')
            HTP_rn.insert_text(included_row, section_9_2)
            length += 1
        else:
            util.debug("{} ommited because of {}".format(defect_id,defect_status))

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_9_2, division), section_9_2)


util.header2('Section 9.1: Epics Implemented in This Release')
all_included_epic = sorted(all_included_epic, key=lambda change: sort_free_string_c(change))
for key, group in groupby(all_included_epic, key=lambda change: sort_free_string_c(change)):
    length = 0
    for epic in sorted(group, key=lambda sub_change: sub_change.get_status()):
        epic_id = epic.get_display()
        epic_head = epic.get_summary()
        if epic.iResponsible_organization == 'Telematics Platform':
            epic_status = epic.get_status()
        else:
            epic_status = "{} <br> ({})".format(epic.get_status(), epic.iResponsible_organization)
        epic_baseline = ','.join(sorted(epic.get_free_string_c(),reverse=True))
        epic_ftr_str = epic.get_review_link()
        if not epic_ftr_str:
            epic_ftr_str = util.VOID

        #Epic may not be implemented directly, look for the task/story used
        if epic_baseline.startswith('+'):
            util.debug("{} not implemented directly. Looking for descendents".format(epic_id))
            epic_id, epic_baseline, epic_ftr_str = get_descendants(epic, jira_querier, epic_id, epic_baseline, epic_ftr_str, included_subtask_ids, all_included_subtasks, included_story_ids, included_enablerstory_ids, all_included_stories, all_included_enablerstories, included_defect_ids, all_included_defects)
            if epic_id != epic.get_display():
                #Sorting new baselines
                epic_baseline = ','.join(sorted(epic_baseline.split(', '),reverse=True))
                util.debug("New baselines: {}".format(epic_baseline))

        #End Epic may not be implemented directly


        util.debug("Processing epic_ftr_str: " + epic_ftr_str)
        epic_review = parse_ticket_reviews(epic_ftr_str)

        epic_review = '&lt;void&gt;' if epic_review == util.VOID else epic_review

        if epic.get_status().lower() != 'rejected':
            row_color = None if epic.get_status().lower() in epic_closed_state or epic.get_status().lower() == 'in progress' else 'red'
            included_epic_row = HTP_rn.get_included_txt(epic_id, epic_head, epic_status, epic_review, epic_baseline, row_color, section='Epic')
            HTP_rn.insert_text(included_epic_row, section_9_1)
            length += 1
        else:
            util.debug("{} ommited because status is {}".format(epic_id,epic_status))

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_9_1, division), section_9_1)



util.header2('Section 10: New Defects')
new_defect = sorted(new_defect)
for key, group in groupby(new_defect, key=lambda jira_ticket: jira_ticket.get_severity()):
    length = 0
    for defect in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        defect_id = defect.get_display()
        defect_summary = defect.get_summary()
        defect_status = defect.get_status()
        defect_severity = str(defect.get_severity())
        if defect.get_affects_versions():
            defect_affects_versions = ','.join(defect.get_affects_versions())
        else:
            defect_affects_versions = ""

        # Show only the short date
        defect_creation = defect.get_creation_date_struct()
        defect_creation = datetime.fromtimestamp(mktime(defect_creation))
        defect_creation = defect_creation.strftime("%b %d %Y")

        open_defect_row = HTP_rn.get_new_defect_txt(defect_id, defect_summary, defect_status, defect_severity, defect_creation, defect_affects_versions)
        HTP_rn.insert_text(open_defect_row, section_10)
        length += 1

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_10, division), section_10)

util.header2('Section 11.1: Remaining Open Defect')
all_remaining_defects = sorted(all_remaining_defects)
for key, group in groupby(all_remaining_defects, key=lambda jira_ticket: jira_ticket.get_severity()):
    length = 0
    for defect in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        defect_id = defect.get_display()
        defect_summary = defect.get_summary()
        defect_status = defect.get_status()
        defect_severity = str(defect.get_severity())
        if defect.get_affects_versions():
            defect_affects_versions = ','.join(defect.get_affects_versions())
        else:
            defect_affects_versions = ""

        critical_row = HTP_rn.get_open_defect_txt(defect_id, defect_summary, defect_status,
                                                  defect_severity, defect_affects_versions)
        HTP_rn.insert_text(critical_row, section_11_1)
        length += 1

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_11_tp, division), section_11_1)

util.header2('Section 11.2: Defect Merged but not tested')
all_merged_defects = sorted(all_merged_defects)
otp_release_base = otp_release_id.split(".")[0]
for key, group in groupby(all_merged_defects, key=lambda jira_ticket: jira_ticket.get_severity()):
    length = 0
    for defect in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        defect_id = defect.get_display()
        defect_summary = defect.get_summary()
        defect_status = defect.get_status()
        defect_severity = str(defect.get_severity())
        if defect.get_fix_versions():
            defect_fix_versions = ','.join(defect.get_fix_versions())
        else:
            defect_fix_versions = ""
        if defect.get_affects_versions():
            defect_affects_versions = ','.join(defect.get_affects_versions())
        else:
            defect_affects_versions = ""

        defect_baselines = defect.get_free_string_c()
        if defect_baselines:
            for baseline in defect_baselines:
                util.debug("Processing {} for {}".format(defect_id, baseline))
                if otp_release_base in baseline:
                    if baseline < first_baseline:
                        defect_id = '*' + defect_id if not defect_id.startswith("*") else defect_id

        critical_row = HTP_rn.get_open_defect_txt(defect_id, defect_summary, defect_status,
                                                  defect_severity, defect_affects_versions)
        HTP_rn.insert_text(critical_row, section_11_2)
        length += 1

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_11_tp, division), section_11_2)


util.header2('Section 12: Customer Epic/Defect Status')

util.header3('Section 12.1: Resolved Customer Epic/Defect')
solved_customer_ticket = sorted(solved_customer_ticket, key=lambda jira_ticket: jira_ticket.get_customer())
for key, group in groupby(solved_customer_ticket, key=lambda jira_ticket: jira_ticket.get_customer()):
    length = 0

    for epic in sorted(group):
        epic_id = epic.get_display()
        epic_summary = epic.get_summary() #+ new_line
        epic_status = epic.get_status()
        epic_severity = str(epic.get_severity())
        epic_later_related = ""
        solved_row = HTP_rn.get_solved_customer_txt(epic_id, epic_summary, epic_status, epic_severity, epic_later_related)
        HTP_rn.insert_text(solved_row, section_12_1)
        length += 1

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_12_1,division), section_12_1)

util.header3('Section 12.2: Ongoing Customer CR/Defect')
for customer in ongoing_customer_problem:
    customer.determine_customer(jira_project)
    util.debug(customer.get_display() + " " + customer.get_customer())
ongoing_customer_problem = sorted(ongoing_customer_problem, key=lambda jira_ticket: jira_ticket.get_customer())
#util.debug("After sorting...")
#for customer in ongoing_customer_problem:
#    util.debug("Sorted: " +customer.get_display() + " " + customer.get_customer())
for key, group in groupby(ongoing_customer_problem, key=lambda jira_ticket: jira_ticket.get_customer()):
    length = 0
    for epic in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        epic_id = epic.get_display()
        epic_summary = epic.get_summary() #+ new_line
        epic_status = epic.get_status()
        epic_severity = str(epic.get_severity())
        ongoing_row = HTP_rn.get_ongoing_customer_txt(epic_id, epic_summary, epic_status, epic_severity)
        HTP_rn.insert_text(ongoing_row, section_12_2)
        length += 1

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_12_2, division), section_12_2)

util.header3('Section 12.3: Open Customer Epic/Defect')
#for customer in all_customer_problem:
#    util.debug(customer.get_display() + " " + customer.get_customer())
all_customer_problem = sorted(all_customer_problem, key=lambda jira_ticket: jira_ticket.get_customer())
#util.debug("After sorting...")
#for customer in all_customer_problem:
#    util.debug("Sorted: " +customer.get_display() + " " + customer.get_customer())
for key, group in groupby(all_customer_problem, key=lambda jira_ticket: jira_ticket.get_customer()):
    length = 0
    for epic in sorted(group):
        epic_id = epic.get_display()
        epic_summary = epic.get_summary()
        epic_status = epic.get_status()
        epic_severity = str(epic.get_severity())
        open_row = HTP_rn.get_open_customer_txt(epic_id, epic_summary, epic_status, epic_severity)
        HTP_rn.insert_text(open_row, section_12_3)
        length += 1

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_12_3,division), section_12_3)

util.header2('Section 13: Key Performance Indicators')
for kpi in kpi_list:
    print(kpi)
    kpi_row = HTP_rn.get_kpi_txt(kpi)
    HTP_rn.insert_text(kpi_row, section_13)

HTP_rn.remove_key_performance_text()
HTP_rn.remove_hw_usage_text()

util.header2('Section 14: Testing NAD and TVIP')
HTP_rn.remove_testing_procedure_text()
HTP_rn.remove_hw_measurements_text()

util.header2('Section 15: Workarounds')
HTP_rn.remove_workarounds_text()

util.header2('Section 16: LTE Wiki information')
HTP_rn.remove_lte_wiki_text()
HTP_rn.remove_hw_integration_rows()

util.header("SAVING DOCUMENT")
timestamp = str(int(time()))
baseline_dir = os.path.join(docdir, release_id, LAST_OTP_VERSION)
baseline_dir = sanitizePath(baseline_dir)
save_to = os.path.join(baseline_dir, r"{0}_{1}.mht".format(OTP_VERSION, timestamp))

if not os.path.exists(baseline_dir):
    print("Creating directory {0}".format(baseline_dir))
    os.mkdir(baseline_dir)

HTP_rn.save_template(save_to)

