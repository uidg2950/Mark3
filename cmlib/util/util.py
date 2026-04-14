#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2016-2025 Continental Automotive Systems, Inc., all rights reserved
# *  Copyright 2025 AUMOVIO. All rights reserved.
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename: util/util.py
# *
# *   Revision History: Utilities
# *
# *****************************************************************************
"""
import codecs
import os
import random
import re
import socket
import string
import subprocess
import sys
import time
import glob

from datetime import timezone
from multiprocessing import TimeoutError
from multiprocessing.pool import ThreadPool
from subprocess import Popen, PIPE
from urllib.parse import urlparse, urlunparse, urljoin
from xml.dom import minidom
from xml.etree import ElementTree

# Custom Conti
from cmlib import util
from cmlib.util.release import edison_releases, bell_releases, watson_releases, \
    fermi_releases, fermi_tvip_releases, stability_lines_releases

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

width = 120
width2 = 80
average_pr_hrs = 1.5  # Average hrs a day spent solving + testing a PR
end_line = '\n'
NBSP = '&nbsp;'
MAX_VERSION_SPLIT = 4

# PMT suggest to stop using FR, switching to NorthAmerica for tests
DEFAULT_GERRIT_SERVER_SUFFIX = 'dpk' # default server

# Exclusion patterns
FUNCTIONAL_USERS = [
    'uidg4627',  # Telematics Functional Account
    'uidr9216',  # Connectivity Functional Account
]

# Service Servers
email_server = "qh00381vmx.qh.us.int.automotive-wan.com"
SERVER_TO_DB = "qh00380vmx.qh.us.int.automotive-wan.com"
URI = "http://{}:8000/api/addbaseline/".format(SERVER_TO_DB)
DB_URL = "http://{}:8000/api/baselineplan/?".format(SERVER_TO_DB)

# Used to split a CSV
separator = re.compile(r'[\s;,:]+')

# Used to analyze file types, usually located at the first line of a script
empty_pattern = re.compile('^$')
shebang_bash_pattern = re.compile(r'#!/bin/(?:ba)?sh')
shebang_python_pattern = re.compile(r'#!/usr/bin/python')
shebang_groovy_pattern = re.compile(r'#!/usr/bin/groovy')
shebang_yaml_pattern = re.compile(r'#!/usr/bin/yaml')

# Used to split the change-log.txt
commit_delimiter_pattern = re.compile(r'^commit [0-9a-f]{40}')

# Git
COMMIT_HASH_PATTERN = re.compile(r'[0-9a-fA-F]{40}')

# LDAP
EMAIL_PATTERN = re.compile(r'^[a-z0-9]+(?:[-\._]?[a-z0-9])+[@][-\w]+[.]\w{2,3}$',
                           flags=re.IGNORECASE)

# Populate the platform dictionary with key-value pairs
platform = {
    "conmod-sa515m-cl46-3.y": "CONMOD_5_G",
    "otp-sa415m-3.y": "FERMI_AP_4_5_G",
    "otp-sa415m-sop-3.y": "FERMI_SOP_AP_4_5G",
    "otp-sa415m-sop2-3.y": "FERMI_SOP2_AP_4_5G",
    "otp-sa415m-sop3-3.y": "FERMI_SOP3_AP_4_5G",
    "otp-sa415m-sop4-3.y": "FERMI_SOP4_AP_4_5G",
    "otp-sa515m-le-2-1-3.y": "FERMI_LE2.1_AP_5_G",
    "otp-sa515m-le-2-1-sop-3.y": "FERMI_LE2.1_SOP_AP_5_G",
    "otp-sa515m-le-2-1-sop2-3.y": "FERMI_LE2.1_SOP2_AP_5_G",
    "otp-sa515m-le-2-1-sop3-3.y": "FERMI_LE2.1_SOP3_AP_5_G",
    "otp-sa515m-le-2-1-sop4-3.y": "FERMI_LE2.1_SOP4_AP_5_G",
    "otp-sa515m-le-2-1-sop5-3.y": "FERMI_LE2.1_SOP5_AP_5_G",
    "tvip_tresos": "FERMI_EB_AP_4_5_G",
    "tvip_tresos_le_2_1": "FERMI_EB_LE2.1_AP_5_G"
}

FERMI_DICT = {
    "FERMI_AP_4_5G": {
        "A7_type": "otp-sa415m-3.y",
        "A35_type": "otp-imx8-3.y"
    },
    "FERMI_SOP_AP_4_5G": {
        "A7_type": "otp-sa415m-sop-3.y"
    },
    "FERMI_SOP2_AP_4_5G": {
        "A7_type": "otp-sa415m-sop2-3.y"
    },
    "FERMI_SOP3_AP_4_5G": {
        "A7_type": "otp-sa415m-sop3-3.y"
    },
    "FERMI_SOP4_AP_4_5G": {
        "A7_type": "otp-sa415m-sop4-3.y"
    },
    "CONMOD_5G": {
        "A7_type": "conmod-sa515m-3.y"
    },
    "CONMOD_5G_CL46R3": {
        "A7_type": "conmod-sa515m-cl46r3-3.y"
    },
    "FERMI_LE2.1_AP_5G": {
        "A7_type": "otp-sa515m-le-2-1-3.y",
        "A35_type": "otp-imx8-sa515m-le-2-1-3.y"
    },
    "FERMI_LE2.1_SOP_AP_5G": {
        "A7_type": "otp-sa515m-le-2-1-sop-3.y",
        "A35_type": "otp-imx8-sa515m-le-2-1-sop-3.y"
    },
    "FERMI_LE2.1_SOP2_AP_5G": {
        "A7_type": "otp-sa515m-le-2-1-sop2-3.y",
        "A35_type": "otp-imx8-sa515m-le-2-1-sop2-3.y"
    },
    "FERMI_LE2.1_SOP3_AP_5G": {
        "A7_type": "otp-sa515m-le-2-1-sop3-3.y",
        "A35_type": "otp-imx8-sa515m-le-2-1-sop3-3.y"
    },
    "FERMI_LE2.1_SOP4_AP_5G": {
        "A7_type": "otp-sa515m-le-2-1-sop4-3.y",
        "A35_type": "otp-imx8-sa515m-le-2-1-sop4-3.y"
    },
    "FERMI_LE2.1_SOP5_AP_5G": {
        "A7_type": "otp-sa515m-le-2-1-sop5-3.y",
        "A35_type": "otp-imx8-sa515m-le-2-1-sop5-3.y"
    },
    "FERMI_EB_AP_4_5G": {
        #"A7_type": "otp-sa415m-3.y",
        "A35_type": "otp-imx8-eb-3.y"
    },
    "FERMI_EB_LE2.1_AP_5G": {
        #"A7_type": "otp-sa515m-le-2-1-3.y",
        "A35_type": "otp-imx8-eb-sa515m-le-2-1-3.y"
    }
}

email_defaults = {
    'reply_to': '07WWMGTPINT@conti.de',
    'build_user': 'Jenkins Automation',
    'build_user_email': 'evo_cm_admin.au_ww_sa@continental-corporation.com',
    'email_server': email_server,
    'email_port': 1025,
    'endpoint': '/api/sendmail'
}

# Metrics values
metrics_usage = {
    'max_ram': 64 * 1024,
    'max_flash': 768 * 1024,
    'max_dflash': 16 * 1024,
    'stack_size': 8192,
    'fbl_flash': 64 * 1024,
    'hw_test_code_flash': 128 * 1024
}

# Parser and Release Notes
closed_state = ['approval', 'closed']
epic_closed_state = ['closed']
epic_working_state = ['approval', 'in progress']
filtered_db = ['MobisDpk']
internal_db = ['ETP_Dpk', 'NAD_Dpk', 'OTP_Dpk', 'TP_Dpk']
internal_releases = [
    "Vehicle_Micro",
    "NAD_APP_Framework",
    "Platform_Apps",
    "Tvip_Vuc",
    "Tvip_Tools",
    "tvip_micro",
    "tvip_eb"
]
external_documents_releases = ['otp-mdm9x28-2.y', 'otp-mdm9x50-2.y']

# ipth is not a platform but our testing fellas used it as part of the suite name
platform_list = ['high', 'bell', 'edison', 'watson', 'ipth']

# Gerrit review constants
BLANK = ' '
CHECK = 'x'
NOT_RUN = '-'  # pending approval
NO_SCORE = '0'
MINUS_ONE = '-1'
MINUS_TWO = '-2'
PLUS_ONE = '+1'
SW_INT_REQ = 'SW Integration requested'
TAB = '\t\t'
UNAVAILABLE = '-'
VOID = '<void>'
# Magical paths
COMMIT_MSG_PATH = '/COMMIT_MSG'
MERGE_LIST_PATH = '/MERGE_LIST'
# Test results
NOT_AVAILABLE = 'Not Available'
NOT_MANDATORY = 'Not Mandatory'
NULL = None
FAILED = -1
UNREQUIRED = -2

# Gerrit review
# Be careful with '-' in filenames :)
baseline_pattern = re.compile('.+-.+(:project:.+)?', re.VERBOSE)

atp_banner_pattern = re.compile(r'(#{67})')
atp_vuc_banner_pattern = re.compile(r'\$#+$')
atp_gmr_pattern = re.compile(r'\+GMR:')
atp_started_step_number_pattern = re.compile(
    r'Started to run (\d+).TEST STEP')
atp_step_verdict_failed_pattern = re.compile(
    r'description = (.+), fct = (.+), verdict = FAILED, reason = (.+)')
atp_case_verdict_failed_pattern = re.compile(
    r'Finished running TEST CASE execution: id = (.+), name = (.+); verdict: FAILED')
atp_finished_test_case_pattern = re.compile(r'Finished running TEST CASE execution')
atp_timestamp_pattern = re.compile('('
                                   r'(\d{1,4}/?){3}'  # match: MM/DD/YYYY
                                   r'\s'  # match: whitespace
                                   r'(\d+:?){4}'  # match: 00:00:00:000
                                   r'\s'  # match: whitespace
                                   '->'  # match: ->
                                   r'\s'  # match: whitespace
                                   r'\(COM\d+[<>]\)'  # match: COM69> | COM15<
                                   ')'
                                   ':'  # separator
                                   '(.*)'  # message
                                   , re.VERBOSE + re.IGNORECASE)
atp_fermi_banner_pattern = {
    'NAD': re.compile(r'OTP-SA[45]15'),
    'APP': re.compile(r'i\.MX8'),
    'VUC': re.compile(r'\$#+$')}

# Windows Builds are using static libraries
cmlib_dir = os.path.realpath('.')
launchers = os.path.join(cmlib_dir, '.launchers')
telematic = os.path.join(cmlib_dir, 'telematics-cm')
if os.name == 'nt':
    if os.path.basename(cmlib_dir) == 'telematics-cm':
        print('Using local references for templates')
    elif os.path.exists(telematic):
        cmlib_dir = telematic
    else:
        cmlib_dir = os.path.join(SCRDIR, 'telematics-cm')
else:
    if os.path.exists(launchers):
        cmlib_dir = launchers
    elif os.path.exists(telematic):
        cmlib_dir = telematic

cmlib_dir = os.path.normpath(cmlib_dir)

# IMPORTANT: DO NOT FORMAT this sting as it is used as it is in confluence.
html_template = """{style}

        <table>

    <tbody>{header}
        {rows}
        </tbody></table>"""

# IMPORTANT: DO NOT FORMAT this sting as it is used as it is in confluence.
confluence_css_style = """<ac:structured-macro ac:name="style" ac:schema-version="1" ac:macro-id="e7555e7b-caf7-483f-8b26-1264eb40ba0b"><ac:plain-text-body><![CDATA[
    tr:nth-child(even) {background-color: #efefef;}
    tr:hover {background-color: orange;}
]]></ac:plain-text-body></ac:structured-macro>
"""
showstoppers_template = """<html lang="en">
    <head>
    </head>
    <h1>Open Showstoppers Report</h1>
    {style}
    <body>
        {html}
    </body>
</html>
"""

issue_macro = """<ac:structured-macro ac:macro-id="90e8adf8-43cb-427f-9586-d4ed673edc20" ac:name="html" ac:schema-version="1">
<ac:parameter ac:name="output">xhtml</ac:parameter>
<ac:parameter ac:name="atlassian-macro-output-type">INLINE</ac:parameter>
<ac:plain-text-body><![CDATA[<ac:structured-macro ac:macro-id="dd8ecf5b-ad38-4aba-9705-ae4d89cb1230" ac:name="jira" ac:schema-version="1">
<ac:parameter ac:name="server">Jira</ac:parameter>
<ac:parameter ac:name="columns">key</ac:parameter>
<ac:parameter ac:name="serverId">fdb1aca5-1d78-37a4-8537-c51473e4dd98</ac:parameter>
<ac:parameter ac:name="key">{ticket}</ac:parameter>
</ac:structured-macro>]]></ac:plain-text-body>
</ac:structured-macro>"""


def header(message) -> None:
    """

    :rtype : None
    """
    message_length = len(message)
    offset = (width - message_length) // 2
    print()
    print('#' * width)
    print(' ' * offset + message.upper())
    print('#' * width)
    print(flush=True)


def header2(message) -> None:
    """

    :rtype : None
    """
    message_length = len(message)
    offset = (width2 - message_length) // 2
    print()
    print('-' * width2)
    print(' ' * offset + message.upper())
    print('-' * width2)
    print(flush=True)


def header3(message) -> None:
    """

    :rtype : None
    """
    message_length = len(message)
    offset = (width2 - message_length) // 2
    print(flush=True)
    print('-' * offset + message.upper() + '-' * offset)


def warning(message, error=False):
    """

    :rtype : None
    """
    head = 'ERROR' if error else 'WARNING'
    message_length = len(message)
    offset = (width - message_length) // 2
    print()
    print('+' * width)
    print(' ' * (offset - 8) + "{}: ".format(head) + message.upper())
    print('+' * width)
    print()


def debug(message):
    """

    :rtype : None
    """
    print('DEBUG: ', message, flush=True)


def average_hours(solved_date, analysis_date):
    """

    :rtype : None
    """
    delta_time = solved_date - analysis_date
    total_days = delta_time.days
    working_days = total_days - (round(total_days / 7) * 2)
    average_hrs = working_days * average_pr_hrs
    return str(average_hrs)


def createdir(directory):
    """

    :rtype : None
    """
    if not os.path.exists(directory):
        print("CREATING DIRECTORY: {0}".format(directory))
        os.mkdir(directory)


def find_path(directory, filename, ignore_case=False):
    """

    :rtype : None
    """
    print("Looking for file {} into {}".format(filename, directory))
    return_value = None
    for result in glob.iglob(directory):
        if os.path.isdir(result):
            print("Processing {}:".format(result))
            for root, _, files in os.walk(result):
                for file in files:
                    if file == filename:
                        return_value = os.path.join(root, file)
                        print("{} found!".format(filename))
                        return os.path.realpath(return_value)
                    elif ignore_case and file.lower() == filename.lower():
                        return_value = os.path.join(root, file)
                        print("{} found ignoring case!".format(filename))
                        return os.path.realpath(return_value)

    print("{} not found!".format(filename))
    return None



def no_merge(baseline_obj):
    """

    :rtype : baseline_obj type
    """
    baseline_name = baseline_obj.get_name()
    # TO DO: change for a RE...
    if len(baseline_name.split('_')[-1]) != 3:  # _M01
        return baseline_obj


def random_digits(n_digits):
    return ''.join(random.choice(string.digits) for _ in range(n_digits))


def get_banner_text(file, prev=False, recorder=False):
    """
    :param file: text to parse
    :param prev: boolean, previous line still part of banner pattern
    :param recorder: boolean, to capture lines while matching the banner pattern
    :return:
    """
    banner = []
    for line in file:
        line = remove_timestamp(line).pop()
        if line.startswith('#####') and (not recorder):
            recorder = True
            banner = [line.strip()]
        elif recorder and line.startswith('#') and (not line.startswith('#####')):
            banner.append(line.strip())
        elif recorder and line.startswith('######'):
            banner.append(line.strip())
            return banner
        else:
            recorder = False  # Recorder to false since banner pattern breaks.
            banner.clear()  # Only capturing when full banner is found from header ### to footer ###


step_output = '''
     Test step:   {}
     fct:         {}
     description: {}
     reason:      {}
'''

pr_output_metrics_synergy = '''
     TP_Dpk#{}
     Status:      {}
     Severity:    {}
     Synopsis:    {}
'''

pr_output_notification_synergy = '''     TP_Dpk#{}: {}
     Status: {}  Severity: {}
'''

pr_output_metrics_jira = '''
    TP-{}
    Status:              {}
    Priority:            {}
    Affects Versions:    {}
    Fix Versions:        {}
    Summary:             {}
'''

pr_output_notification_jira = '''   TP-{}: {}
   Status: {}  Priority: {}  Affected versions: {}  Fix versions: {}
'''

old_collaborator_host = r'fr00761vma.cw01.contiwan.com:4500'
collaborator_host = r'collab-ic.conti.de'

wiki_host = r'buic-scm.auto.automotive-wan.com'
wiki_url = r'http://{}/wiki'.format(wiki_host)
publish_url = r'http://dpvx024x.qh.us.int.automotive-wan.com'
dfs_server = r'dpfs02p001.automotive-wan.com\didt6639'
mongo_server = 'mongodb://dpvx024x.qh.us.int.automotive-wan.com:27017'
cs_dpk_host = r'dpkw091x.dp.us.conti.de'
cs_dpk_port = 8635
cs_ccm_dpk_port = 8412
cs_oslc_url = r'http://{}:{}/change/oslc/db/df44d20c-3b53-42ee-b59c-2694061e0aab/role/User/cr/'
cs_oslc_url = cs_oslc_url.format(cs_dpk_host, cs_dpk_port)

# Jenkins Settings
try:
    jenkins_url = urlparse(os.environ['JENKINS_URL'])
    print('JENKINS_URL found with: {}'.format(os.environ['JENKINS_URL']))
    jenkins_host = jenkins_url.hostname
    if jenkins_url.port:
        jenkins_port = jenkins_url.port
    elif jenkins_url.scheme == 'https':
        jenkins_port = 443
    else:
        jenkins_port = 80
except KeyError:
    jenkins_host = r'buic-jenkins-dpk-1.automotive-wan.com'
    jenkins_port = 443

GERRIT_MANUAL_TRIGGER = urljoin('https://' + jenkins_host, 'gerrit_manual_trigger')

# Synergy
synergy_hosts = {
    # 'Conn_Dpk': 'dpkw091x.dp.us.conti.de', #Database archived
    'CSP_Dpk': 'dpkw091x.dp.us.conti.de',
    'CSP_WZ': 'wetp051x.we.de.conti.de',
    # 'CTE_Dpk': 'dpkw091x.dp.us.conti.de',  #Database archived
    # 'CTP_Hsv': 'dpkw091x.dp.us.conti.de',  # Database archived
    # 'DCX_Hsv': 'dpkw091x.dp.us.conti.de',  # Database not found
    # 'ETP_Dpk': 'dpkw091x.dp.us.conti.de', # Database archived
    'Fiat_Dpk': 'dpkw091x.dp.us.conti.de',
    'Fiat_WZ': 'wetp055x.we.de.conti.de',
    'Ford_Dpk': 'dpkw051x.dp.us.conti.de',  # To be migrated on Jan 23-24
    # 'GLCT_Dpk': 'dpkw091x.dp.us.conti.de',  # Database not found
    'HMCG_Dpk': 'dpkw051x.dp.us.conti.de',  # To be migrated on Jan 25-26
    # 'Marc_WZ': 'wetp052x.we.de.conti.de', # Database not found
    # 'NAD_Dpk': 'dpkw091x.dp.us.conti.de', # Database archived
    'OSRB_Dpk': 'dpkw051x.dp.us.conti.de',  # To be migrated on Jan 20
    # 'OTP_Dpk': 'dpkw091x.dp.us.conti.de', # Database archived
    # 'Pass_Dpk': 'dpkw091x.dp.us.conti.de', #Database archived
    'Sbu_Dpk': 'dpkw091x.dp.us.conti.de',
    'Toy_Dpk': 'dpkw091x.dp.us.conti.de',  # Invalid database user: # 'uidg5736'.
    'TP_Dpk': 'dpkw091x.dp.us.conti.de',
    'CocBrGdl': 'zuas091x.zu.mx.conti.de',
    'Conn_Gdl': 'zuas091x.zu.mx.conti.de',
    'Fiat_Gdl': 'zuas091x.zu.mx.conti.de',
    'Marc_Gdl': 'zuas091x.zu.mx.conti.de'
}

FERMI_MAINLINES = [
    "otp-sa415m-3.y",
    "otp-sa415m-sop-3.y",
    "otp-sa415m-sop2-3.y",
    "otp-sa415m-sop3-3.y",
    "otp-sa415m-sop4-3.y",
    "otp-sa515m-le-2-1-3.y",
    "otp-sa515m-le-2-1-sop-3.y",
    "otp-sa515m-le-2-1-sop2-3.y",
    "otp-sa515m-le-2-1-sop3-3.y",
    "otp-sa515m-le-2-1-sop4-3.y",
    "otp-sa515m-le-2-1-sop5-3.y",
    "otp-imx8-3.y",
    "otp-imx8-sa515m-le-2-1-3.y",
    "otp-imx8-sa515m-le-2-1-sop-3.y",
    "otp-imx8-sa515m-le-2-1-sop2-3.y",
    "otp-imx8-sa515m-le-2-1-sop4-3.y"
]

FERMI_HOSTS = [
    "otp-host-3.y"
]

FERMI_TOOLCHAINS = [
    "otp-toolchain-imx8-3.y",
    "otp-toolchain-imx8-nxp-3.y",
    "otp-toolchain-sa415m-3.y",
    "otp-toolchain-sa515m-3.y",
    "otp-toolchain-sa515m-qc-3.y"
]
#
KLOCWORK_SERVER = 'kw-vni-otp.contiwan.com:8092'
klocwork_projects = dict()
klocwork_projects.update({'etp': dict(server=KLOCWORK_SERVER, project='EntryTelematicsPlatform')})
klocwork_projects.update({'etp_plus': dict(server=KLOCWORK_SERVER, project='ETP_Plus_NAD_SW')})
klocwork_projects.update({'otp-1': dict(server=KLOCWORK_SERVER, project='OTP_Conti_Pckgs_1y')})
klocwork_projects.update({'otp-2': dict(server=KLOCWORK_SERVER, project='OTP_Conti_Pckgs_2y')})
klocwork_projects.update({'otp-imx8-3': dict(server=KLOCWORK_SERVER,
                                             project='OTP_Conti_Pckgs_imx8_3y')})
klocwork_projects.update({'otp-sa415m-3': dict(server=KLOCWORK_SERVER,
                                               project='OTP_Conti_Pckgs_sa415m_3y')})
klocwork_projects.update({'otp-sa515m-3': dict(server=KLOCWORK_SERVER,
                                               project='OTP_Conti_Pckgs_sa515m_3y')})
klocwork_projects.update({'otp-m': dict(server=KLOCWORK_SERVER, project='OTP_Conti_Pckgs_2y')})
# temporary project for 9x40 otp
klocwork_projects.update({'otp-m40': dict(server='zuas711x.zu.mx.conti.de:8098',
                                          project='OTP_Conti_Pckgs_2.y-TEST')})
klocwork_projects.update({'tvi': dict(server=KLOCWORK_SERVER, project='TVIP_HTP')})
klocwork_projects.update({'tvi850': dict(server=KLOCWORK_SERVER, project='TVIP_RH850_HTP')})
klocwork_projects.update({'nad': dict(server=KLOCWORK_SERVER, project='modem_proc_9x15')})
klocwork_projects.update({'mod': dict(server=KLOCWORK_SERVER, project='modem_proc_9x15')})
# temporary project for 9x28 Modem
klocwork_projects.update({'r00': dict(server=KLOCWORK_SERVER, project='modem_proc_9x15')})
klocwork_projects.update({'mod28': dict(server=KLOCWORK_SERVER, project='modem_proc_9x28')})
# temporary project for 9x40 Modem
klocwork_projects.update({'mod40': dict(server=KLOCWORK_SERVER, project='modem_proc_9x40')})
# temporary for 9x50
klocwork_projects.update({'r10': dict(server=KLOCWORK_SERVER, project='modem_proc_9x50')})
klocwork_projects.update({'mod50': dict(server=KLOCWORK_SERVER, project='modem_proc_9x50')})


# Metrics:

def read_file(file_path=""):
    """
    Reads the contents of a text file
    :param file_path: str path of the file to be read
    :return: contents of text file
    """
    file_contents = ""
    if file_path:
        try:
            with open(file_path, 'r') as file:
                file_contents = file.read()
        except OSError:
            print("Could not open/read file:{}".format(file_path))
        except Exception as err:
            print("Unexpected error opening {} is: {}".format(file_path, err))
    return file_contents

def get_raw_banner_from_trace(trace_file, domain='APP'):
    """
    Only used on ctp-metrics-generator.py

    :rtype : str
    :param trace_file:
    :return:
    """

    banner_found = False
    banner_text_list = []
    domain_list = ['APP', 'NAD', 'NADIF', 'APPFW', 'INFRA', 'MODEMAPP', 'SECLO', 'SOCLL',
                   'CAP', 'PKG', 'SYS', 'HAL']
    trace_txt = trace_file.read().splitlines()
    if domain not in domain_list:
        # TO DO apply a similar logic for a MULTILINE pattern in the VuC
        for line in trace_txt:
            line = remove_timestamp(line).pop()
            match = atp_vuc_banner_pattern.search(line)
            if match and banner_found:
                banner_text_list.append(line)
                break
            elif match or banner_found:
                banner_found = True
                banner_text_list.append(line)
    else:
        banner_text_list = get_banner_text(trace_txt)

    return banner_text_list


def write_banner(banner_text, filename):
    """

    :rtype : None
    :param banner_text, filename:
    """
    if banner_text:
        with open(filename, 'w+') as banner_file:
            print('Writing Banner output to: {}'.format(filename))
            for line in banner_text:
                banner_file.write(line + end_line)


def get_fermi_banner_from_trace(trace_file, device):
    """
    Searches the devices banner pattern in the trace files

    :param trace_file: list, paths of files where banners are found
    :param device:     str
    :return:           list, banner_lines

    """
    if not device or not trace_file:
        return ''
    banner_found = False
    banner_lines = []
    recorder = False
    trace_lines = trace_file.read().splitlines()
    if device == 'VUC':
        for line in trace_lines:
            line = remove_timestamp(line).pop().strip()
            match = atp_fermi_banner_pattern['VUC'].search(line)
            if match and banner_found:
                banner_lines.append(line)
                break
            elif match or banner_found:
                banner_found = True
                banner_lines.append(line)
    elif device in atp_fermi_banner_pattern:
        for line in trace_lines:
            line = remove_timestamp(line).pop().strip()
            if line.startswith('#####') and (not recorder):
                recorder = True
                banner_lines.append(line)
            elif recorder and line.startswith('######'):
                banner_lines.append(line)
                break
            elif recorder and line.startswith('#'):
                banner_lines.append(line)
                match = atp_fermi_banner_pattern[device].search(line)
                if match:
                    banner_found = True
            else:
                recorder = False
                banner_found = False
                banner_lines.clear()

    if banner_found:
        return banner_lines
    else:
        return ''

def get_banner(trace_files, device='', is_fermi=False):
    """
    Used to retrive fermi's (nad, app, vuc) banners and bell/watson's (nad, vuc) banner

    :param trace_files: list, paths of files where banners are found
    :param device:      str
    :return:            list, banner_text

    """
    for (name, path) in trace_files:
        with codecs.open(path, 'r', util.encoding, 'ignore') as trace_file:
            if is_fermi or device == 'VUC':
                banner_text = get_fermi_banner_from_trace(trace_file, device)
            else:
                banner_text = get_banner_text(trace_file)
        if banner_text:
            print('{} BANNER information found in {}'.format(device, path))
            print('\n'.join(banner_text))
            return banner_text

    print('{} Banner info not found'.format(device))
    return None


def get_raw_gmr_from_trace(trace_file):
    """


    :rtype : str
    :param trace_file:
    :return:
    """

    trace_txt = trace_file.read()
    for line in trace_txt.splitlines():
        if atp_gmr_pattern.search(line):
            return line + end_line

    return ''


def get_failed_steps_from_test_case(test_case_file):
    failed_steps = []
    test_case_txt = test_case_file.read()
    test_case_lines = test_case_txt.splitlines()
    for line_number, line in enumerate(test_case_lines):
        if atp_started_step_number_pattern.search(line):
            atp_step = atp_started_step_number_pattern.search(line).group(1)
        match = atp_step_verdict_failed_pattern.search(line)
        if match:
            description, fct, reason = match.groups()
            if reason == 'Received message(s):':
                reason = reason + ' ' + test_case_lines[line_number + 1]
            elif reason == 'Did not receive the following message(s): ':
                reason = reason + ' ' + test_case_lines[line_number + 1]
            failed_steps.append({'step': atp_step,
                                 'description': description,
                                 'fct': fct,
                                 'reason': reason
                                })
        else:
            match = atp_case_verdict_failed_pattern.search(line)
            if match:
                id, name = match.groups()
                return {'id': id, 'name': name, 'steps': failed_steps}


def is_completed_test_case(test_case_file):
    test_case_text = test_case_file.read()
    return atp_finished_test_case_pattern.search(test_case_text, re.MULTILINE)


def remove_timestamp(raw_text):
    message = []
    if len(raw_text.splitlines()) > 0:
        for line in raw_text.splitlines():
            match = atp_timestamp_pattern.search(line)
            if match:
                message.append(match.groups()[-1])
            else:
                message.append(line)
    else:
        message.append(raw_text)

    return message


def execute_cmd(cmd, cwd=None, verbose=False, stderr=None):
    '''

    :param cmd:
    :param verbose:
    :return:
    '''
    if verbose:
        print('CMD: {}'.format(cmd))
    output = subprocess.check_output(cmd, shell=True, universal_newlines=True,
                                     cwd=cwd, stderr=stderr)
    if verbose and output:
        print(output)

    return output


def run_thread(command, timeout=None, delay=None, dry_run=False, verbose=True):
    """Runs a console_command within a queue in order to provide delay and
    timeouts at execution time.

    :rtype : list
    :param command:
    :type timeout: int
    :param timeout: seconds to wait for the command to terminate
    :param delay: seconds to wait before executing a command
    :param verbose: prints the command output
    :return: list
    """
    if delay or timeout:
        delay = 0 if delay < 0 else delay
        timeout = 0 if timeout < 0 else timeout
        print('DELAY: {0} TIMEOUT: {1} | {2}'.format(delay, timeout, command))
        time.sleep(delay)

    async_result = []
    pool = ThreadPool(processes=1)
    try:
        async_result = pool.apply_async(console_command,
                                        args=(command, dry_run, verbose)).get(timeout=timeout)
    except TimeoutError:
        print('Timeout ({0}s) reached: {1}'.format(timeout, command))

    print('FINISH: {}'.format(command))
    sys.stdout.flush()
    return async_result


def console_command(command, dry_run=False, verbose=True):
    """


    :rtype : list
    :param command: command to be executed in the host
    :param dry_run: prints the command_list to be executed but do not execute
    :return: list
    """
    return_value = []
    command_list = command if isinstance(command, list) else command.split(' ')
    process = Popen(command_list, stderr=PIPE, stdout=PIPE, shell=True)
    with open('execute.log', 'a+')as logfile:
        command_list = ' '.join(command_list)
        if dry_run:
            print('DRY-RUN: ' + command_list)
        else:
            if verbose:
                print('CMD: ' + command_list)
                logfile.writelines(['CMD: ', command_list])
            while True:
                output = process.stdout.readline()
                try:
                    output = output.decode()
                except UnicodeDecodeError:
                    try:
                        output = output.decode("cp1252")
                    except:
                        output = output.decode(errors='ignore')
                # the exit code if the process is completed,
                # None if the process is still running
                if output == '' and process.poll() is not None:
                    break
                if output:
                    if verbose:
                        logfile.write(output.strip('\r'))
                        print(output.strip('\r\n'))
                    sys.stdout.flush()
                    return_value.append(output.strip())

    return return_value


def check_errorlevel(output):
    """

    :param output:
    :return:
    """
    for line in output:
        if re.match(r'ERRORLEVEL IS : [1-9]\d*', line):
            return True
        elif re.search('Build Tools does not exist!', line):
            return True
            # return re.search('ERRORLEVEL IS : [1-9]\d*', output, re.MULTILINE)


# function to get top-1.w.x.y and separate in "otp" & "1.w.x.y"
def weight(branch_name):
    """

    :param branch_name:
    :return:
    """
    print('Checking for:', branch_name)
    version = 0
    versions_list = list(reversed((branch_name.split('-')[-1].split('.')[0:MAX_VERSION_SPLIT])))
    versions_list_filtered = [v for v in versions_list if v.isdecimal()]
    for index, id_value in enumerate(versions_list_filtered):
        # 200 because I have never seen a baseline with 200 in a version
        version += pow(200, index) * int(id_value)

    return version


def prettify(elem):
    """Return a pretty-printed XML string for the Element.
    """
    rough_string = ElementTree.tostring(elem)
    reparsed = minidom.parseString(rough_string)
    return reparsed.toxml(encoding='UTF-8')


def get_success_rate(release_id=None):
    """Returns an integer containing the minimum rate to consider a test suite as successful

    :param release_id: release string
    :type release_id: str
    :rtype: int
    :return: minimum number to consider a test suite as successful.
    """
    if bell_releases.match(release_id):
        success_rate = 100
    elif watson_releases.match(release_id):
        # At this moment the Smoke suites consists of 7 cases, only one can fail
        success_rate = int(100 * 5 / 6)
    elif edison_releases.match(release_id):
        success_rate = 100
    elif fermi_releases.match(release_id) or fermi_tvip_releases.match(release_id):
        success_rate = 100
    else:
        success_rate = 100

    return success_rate


def get_components(release_id=None):
    components = {
        'otp-mdm9x28-2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-le-2-4-2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-le-2-4-2.34.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-hmc-2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-2.50.2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-2.64.1.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-2.69.0.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-ngecall-toyota-2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-ngecall-aivc-2.y':   ['otp', 'framework', 'hal'],
        'otp-mdm9x50-2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x50-sop-2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x50-sop1-2.y': ['otp', 'framework', 'hal'],
        'otp-sa415m-2.y': ['otp', 'framework', 'hal'],
        'otp-sa415m-3.y': ['otp', 'framework', 'hal'],
        'otp-sa415m-sop-3.y': ['otp', 'framework', 'hal'],
        'otp-sa415m-sop2-3.y': ['otp', 'framework', 'hal'],
        'otp-sa415m-sop3-3.y': ['otp', 'framework', 'hal'],
        'otp-sa415m-sop4-3.y': ['otp', 'framework', 'hal'],
        'otp-sa415m-rc-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-le-2-1-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-le-2-1-sop-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-le-2-1-sop2-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-le-2-1-sop3-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-le-2-1-sop4-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-le-2-1-sop5-3.y': ['otp', 'framework', 'hal'],
        'otp-sa515m-le-2-1-rc-3.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x28-rc-2.50.2.y': ['otp', 'framework', 'hal'],
        'otp-mdm9x50-rc-2.y': ['otp', 'framework', 'hal'],
    }
    return components.get(release_id, ['otp'])


def get_modem_from_otp(otp_release_id=None):
    modems_map = {
        'otp-1.y': 'MODEM9x15',
        'otp-1.13.y': 'MODEM9x15',
        'otp-1.30.2.y': 'MODEM9x15',
        'otp-ipth-1.y': 'MODEM9x15',
        'otp-mdm9x28-2.y': 'MODEM9x28',
        'otp-mdm9x28-le-2-4-2.y': 'MODEM9X28_LE.2.4',
        'otp-mdm9x28-le-2-4-2.34.y': 'MODEM9X28_LE.2.4',
        'otp-mdm9x28-hmc-2.y': 'MODEM9x28_HMC',
        'otp-mdm9x28-aivc-2.y': 'MODEM9x28',
        'otp-mdm9x28-2.50.2.y': 'MODEM9x28',
        'otp-mdm9x28-2.64.1.y': 'MODEM9x28',
        'otp-mdm9x28-2.69.0.y': 'MODEM9x28',
        'otp-mdm9x28-ngecall-toyota-2.y': 'MODEM9x28_NGTOY',
        'otp-mdm9x28-ngecall-aivc-2.y': 'MODEM9x28_NGAIV',
        'otp-mdm9x50-2.y': 'MODEM9x50',
        'otp-mdm9x50-sop1-2.y': 'MODEM9x50',
        'otp-mdm9x50-sop-2.y': 'MODEM9x50',
        'otp-mdm9x50-r15123.2-sop-2.y': 'MODEM9x50',
        'otp-mdm9x50-r15134.1-sop-2.y': 'MODEM9x50',
        'otp-sa415m-2.y': 'MODEMSA415M',
        'otp-sa415m-3.y': 'MODEMSA415M',
        'otp-sa415m-sop-3.y': 'MODEMSA415M_SOP',
        'otp-sa415m-sop2-3.y': 'MODEMSA415M_SOP2',
        'otp-sa415m-sop3-3.y': 'MODEMSA415M_SOP3',
        'otp-sa415m-sop4-3.y': 'MODEMSA415M_SOP4',
        'otp-sa515m-3.y': 'MODEMSA515M',
        'otp-sa515m-le-2-1-3.y': 'MODEMSA515M',
        'otp-sa515m-le-2-1-sop-3.y': 'MODEMSA515M_SOP',
        'otp-sa515m-le-2-1-sop2-3.y': 'MODEMSA515M_SOP2',
        'otp-sa515m-le-2-1-sop3-3.y': 'MODEMSA515M_SOP3',
        'otp-sa515m-le-2-1-sop4-3.y': 'MODEMSA515M_SOP4',
        'otp-sa515m-le-2-1-sop5-3.y': 'MODEMSA515M_SOP5',
        # Integration lines
        #'otp-sa415m-r00180.4-3.y': 'MODEMSA415M',
        'otp-sa515m-le-2-1-r00750.1-3.y': 'MODEMSA515M',
        'otp-sa515m-thick-le-2-1-r00120.3-3.y': 'MODEMSA515M',
        'otp-mdm9x28-2.64.1.16.y': 'MODEM9x28',
        'otp-mdm9x28-r00242.1-2.y': 'MODEM9x28',
        'otp-mdm9x28-r00041.1a-2.50.2.y': 'MODEM9x28',
        'otp-mdm9x28-r16830.1-2.69.0.y': 'MODEM9x28',
        'otp-mdm9x28-r16864.1-2.69.0.y': 'MODEM9x28',
        'otp-mdm9x28-le-2-4-r00165.3-2.y': 'MODEM9x28',
        'otp-mdm9x28-le-2-4-r00155.1-2.y': 'MODEM9x28',
        'otp-mdm9x28-r16830.1-2.64.1.y': 'MODEM9x28',
        'otp-mdm9x28-hmc-r16839.6-2.y': 'MODEM9x28_HMC',
        'otp-mdm9x28-r00006.1d-ngecall-toyota-2.y': 'MODEM9x28_NGTOY',
        'otp-mdm9x28-r00006.1d-ngecall-aivc-2.y': 'MODEM9x28_NGAIV',
        'otp-mdm9x50-r00260.1-2.y': 'MODEM9x50',
        # Release Candidate lines for baseline + fix
        'otp-mdm9x28-rc-2.50.2.y': 'MODEM9x28',
        'otp-mdm9x28-rc-2.64.1.y': 'MODEM9x28',
        'otp-mdm9x50-rc-2.y': 'MODEM9x50',
        'otp-sa415m-rc-3.y': 'MODEMSA415M',
        'otp-sa515m-le-2-1-rc-3.y': 'MODEMSA515M'
    }
    return modems_map.get(otp_release_id, None)


def remove_proxy(host):
    """Disable proxy auth in unix environments

    :param host:
    :return:
    """

    if os.name == 'posix':
        no_proxy = os.environ.get('NO_PROXY', '')
        if host not in no_proxy:
            no_proxy += ',{}'.format(host)
            os.environ['NO_PROXY'] = no_proxy
        debug('Disable proxy authentication for {}'.format(no_proxy))


def get_job_name():
    """

    :return: str
    """
    job_name = 'JOB_NAME'

    try:
        job_name = os.environ['JOB_BASE_NAME']
        return job_name
    except KeyError:
        warning('JOB_BASE_NAME not found in the environment')

    # only if JOB_BASE_NAME is not available
    try:
        job_name = os.environ['JOB_NAME']
        return job_name
    except KeyError:
        warning('JOB_NAME not found in the environment')

    return job_name


def set_subject(TestDocumentobj, baseline, test_result, domain, test_type, short_test_suite):
    """
    :param TestDocumentobj:
    :param baseline:
    :param test_result:
    :param domain:
    :param test_type:
    :param short_test_suite:
    :return:
    """
    subject = "Test Report ({domain}-{type}): {baseline} [{result}] {suite}"
    default_subject = subject.format(baseline=baseline, result=test_result,
                                     domain=domain, type=test_type,
                                     suite=short_test_suite)
    execution_atr = TestDocumentobj.execution_atr

    if execution_atr:
        regex = r'HW:(?=BL28|WT50)([\w\-\d]+).*(?:FEAT):(\w+).*(?:RAT):(\w+).*(?:BAND):\w(\w\d+)'
        pattern = re.compile(regex)
        subject = "Test Report ({domain}-{type}): {baseline} [{result}] {hw} {feat} {rat} {band}"
        with open(execution_atr) as file:
            data = file.read()
            match = pattern.search(data)
            if match:
                hw_variant = match.group(1)
                feat = match.group(2)
                rat = match.group(3)
                test_band = match.group(4)
                return subject.format(baseline=baseline, result=test_result, domain=domain,
                                      type=test_type, hw=hw_variant, feat=feat,
                                      rat=rat, band=test_band)
            else:
                return default_subject
    return default_subject


def text_to_file(file_name, text_to_write, mode='a+'):
    if file_name == '':
        raise BaseException("ERROR: Trying to write to a file without name.")
    file_name = '{}'.format(os.path.basename(file_name))
    with open(file_name, mode) as opened_file:
        opened_file.write(text_to_write)
    print(text_to_write)
    print('Text written to: {}'.format(file_name))


# Chipset list for wiki reporting
chipset_list = ["mdm9x28", "mdm9x50", "sa415m", "sa515m", "generic"]
release_to_chipset = {
    'otp-1.13.y': 'generic',
    'otp-1.30.2.y': 'generic',
    'otp-1.y': 'generic',
    'otp-imx8-3.y': 'imx8-xl-gm',
    'otp-imx8-sa515m-le-2-1-3.y': 'imx8-xl-gm',
    'otp-ipth-1.y': 'generic',
    'otp-mdm9x28-2.y': 'mdm9x28',
    'otp-mdm9x28-le-2-4-2.y': 'mdm9x28',
    'otp-mdm9x28-le-2-4-2.34.y': 'mdm9x28',
    'otp-mdm9x28-hmc-2.y': 'mdm9x28',
    'otp-mdm9x28-aivc-2.y': 'mdm9x28',
    'otp-mdm9x28-2.50.2.y': 'mdm9x28',
    'otp-mdm9x28-2.64.1.y': 'mdm9x28',
    'otp-mdm9x28-2.69.0.y': 'mdm9x28',
    'otp-mdm9x28-ngecall-toyota-2.y': 'mdm9x28',
    'otp-mdm9x28-ngecall-aivc-2.y': 'mdm9x28',
    'otp-mdm9x28-openssl-2.y': 'mdm9x28',
    'otp-mdm9x28-swl-feature-2.y': 'mdm9x28',
    'otp-mdm9x50-2.y': 'mdm9x50',
    'otp-mdm9x50-sop1-2.y': 'mdm9x50',
    'otp-mdm9x50-sop-2.y': 'mdm9x50',
    'otp-mdm9x50-swl-feature-2.y': 'mdm9x50',
    'otp-sa415m-2.y': 'sa415m',
    'otp-sa415m-3.y': 'sa415m',
    'otp-sa515m-le-2-1-3.y': 'sa515m',
    # Stability lines
    'otp-sa415m-sop-3.y': 'sa415m',
    'otp-sa415m-sop2-3.y': 'sa415m',
    'otp-sa415m-sop3-3.y': 'sa415m',
    'otp-sa415m-sop4-3.y': 'sa415m',
    'otp-sa515m-le-2-1-sop-3.y': 'sa515m',
    'otp-sa515m-le-2-1-sop2-3.y': 'sa515m',
    'otp-sa515m-le-2-1-sop3-3.y': 'sa515m',
    'otp-sa515m-le-2-1-sop4-3.y': 'sa515m',
    'otp-sa515m-le-2-1-sop5-3.y': 'sa515m',
    'otp-imx8-sa515m-le-2-1-sop-3.y': 'imx8-xl-gm',
    'otp-imx8-sa515m-le-2-1-sop2-3.y': 'imx8-xl-gm',
    'otp-imx8-sa515m-le-2-1-sop4-3.y': 'imx8-xl-gm',
    # Integration lines
    'otp-mdm9x28-r16805.1-2.y': 'mdm9x28',
    'otp-mdm9x28-r00041.1a-2.50.2.y': 'mdm9x28',
    'otp-mdm9x28-r16830.1-2.69.0.y': 'mdm9x28',
    'otp-mdm9x28-r16864.1-2.69.0.y': 'mdm9x28',
    'otp-mdm9x28-le-2-4-r00165.3-2.y': 'mdm9x28',
    'otp-mdm9x28-le-2-4-r00155.1-2.y': 'mdm9x28',
    'otp-mdm9x28-2.64.1.16.y': 'mdm9x28',
    'otp-mdm9x28-hmc-r16839.6-2.y': 'mdm9x28',
    'otp-mdm9x28-r00006.1d-ngecall-toyota-2.y': 'mdm9x28',
    'otp-mdm9x28-r00006.1d-ngecall-aivc-2.y': 'mdm9x28',
    'otp-mdm9x50-r15123.2-sop-2.y': 'mdm9x50',
    'otp-mdm9x50-r15134.1-sop-2.y': 'mdm9x50',
    #'otp-sa415m-r00180.4-3.y': 'sa415m',
    'otp-sa515m-le-2-1-r00750.1-3.y': 'sa515m',
    'otp-imx8-sa515m-le-2-1-r00750.1-3.y': 'imx8-xl-gm',
    'otp-sa515m-thick-le-2-1-r00120.3-3.y': 'sa515m',
    #'otp-imx8-r00180.4-3.y': 'imx8-xl-gm',
    'otp-imx8-5.4.70-2.3.11-3.y': 'imx8-xl-gm',
    'tensor-gm-otp-sa515m-le-2-1-c3-3.y': 'sa515m',
    'tensor-ramses-otp-sa515m-le-2-1-sop3-3.y': 'sa515m',
    # Release Candidate lines for baseline + fix
    'otp-mdm9x28-rc-2.50.2.y': 'mdm9x28',
    'otp-mdm9x28-rc-2.64.1.y': 'mdm9x28',
    'otp-mdm9x50-rc-2.y': 'mdm9x50',
    'otp-sa415m-rc-3.y': 'sa415m',
    'otp-sa515m-le-2-1-rc-3.y': 'sa515m',
    'otp-imx8-sa515m-le-2-1-rc-3.y': 'imx8-xl-gm'
}


def is_release_lfs(achipset):
    """ Check if the chipset release is contained as part of one of the lfs repositories """
    chipsets = ["sa415m", "sa515m", "imx8-xl-gm"]
    return achipset in chipsets


def load_properties(filename, sep='=', comment_char='#'):
    """
    :param filename:
    :param sep:
    :param comment_char:
    :return:
    """
    properties = {}
    with codecs.open(filename, "r", encoding=util.encoding) as file:
        for line in file:
            line = line.strip()
            if line and not line.startswith(comment_char) and line.__contains__(sep):
                key_value = line.split(sep)
                properties[key_value[0].strip()] = key_value[1].strip('" \t')
    return properties


def utc_to_local(utc_dt):
    """
    :param utc_dt: datetime
    :return:
    """
    return utc_dt.replace(tzinfo=timezone.utc).astimezone(tz=None)


def test_schedule(mode, time_ref, domain):
    """
    :param mode: After or before reference local time given, i.e "after"
    :param time_ref: Reference local time i.e 14 hrs
    :param domain: Test domain to add
    :return: list
    """
    # Allowed options -> after, before
    # Reference local time will be set to 12 hrs if method argument is incorrect

    domain = [domain.upper()] if isinstance(domain, str) else []
    mode = mode if mode in ['after', 'before'] else 'after'
    time_ref = time_ref if isinstance(time_ref, int) else 12
    time_ref = time_ref if time_ref in range(0, 24) else 12
    localtime = time.localtime(time.time())

    if mode == 'before':
        # Timezones from UTC-12:00 to UTC-00:00
        if 0 < time.timezone:
            # Morning in GDL-DPK
            if time_ref >= localtime.tm_hour:
                return domain
        # If triggered from timezones UTC-00:00 to UTC+12:00
        else:
            # Morning in GDL-DPK
            if time_ref <= localtime.tm_hour:
                return domain
    elif mode == 'after':
        # Timezones from UTC-12:00 to UTC-00:00
        if 0 < time.timezone:
            # Morning in GDL-DPK
            if time_ref <= localtime.tm_hour:
                return domain
        # If triggered from timezones UTC-00:00 to UTC+12:00
        else:
            # Morning in GDL-DPK
            if time_ref >= localtime.tm_hour:
                return domain
    return []


def list_directories(directory):
    """os.listdir + os.path.isdir

    :param directory:
    :return:
    """
    return_value = []
    for file in [os.path.join(directory, _) for _ in os.listdir(directory)]:
        if os.path.isdir(file):
            return_value.append(file)
        else:
            warning('Skipping non-directory: {}'.format(file))

    return return_value


def sort_by_name(directory):
    """

    :param directory:
    :return:
    """
    directory_name = os.path.basename(directory)
    directory_name = re.sub(r'\D', '', directory_name)  # Remove non digits
    ord_value = sum(10 ** i * ord(c) for i, c in enumerate(reversed(directory_name)))

    return ord_value


def replace_element_in_list(old_value, new_value, the_list):
    """

    :param old_value: value to look for
    :param new_value: value to be replaced with
    :param the_list: list to be modified
    :return: received list with old_value entries replaced with new_value
    """
    return_list = [new_value if x == old_value else x for x in the_list]

    return return_list


def sort_by_architecture(release_id):
    """Sort by splitting a string and getting the arch versions.

    :param release_id: otp-mdm9x28-2.y
    :return:
    """
    return release_id.split('-')[-1]


def is_otp(release_id):
    """ Check if the release_id is contained as part of one of the platforms """
    platforms = [bell_releases, watson_releases, edison_releases, fermi_releases]
    return any(platform.match(release_id) for platform in platforms)


def get_location_posix():
    """ Unix systems can locate based on hostname """
    location = DEFAULT_GERRIT_SERVER_SUFFIX
    hostname = socket.gethostname()

    if re.match('(dp|qh)', hostname, re.IGNORECASE):
        location = 'dpk'
    elif re.match('zu', hostname, re.IGNORECASE):
        location = 'zu'

    return location


def get_location_nt():
    """ Windows nodes work better with the LOGONSERVER setting rather than hostname """
    location = DEFAULT_GERRIT_SERVER_SUFFIX

    logon_server = os.getenv('LOGONSERVER')
    if not logon_server:
        return location

    # Sanitize for NT and POSIX (unit-test)
    logon_server = re.sub('[^a-zA-Z0-9]+', '', logon_server)
    if logon_server.startswith('ZU'):
        location = 'zu'
    elif logon_server.startswith('QS'):
        location = 'dpk'

    return location


def get_location():
    """ Based on the host OS return the best locations """
    return get_location_nt() if os.name == 'nt' else get_location_posix()

def get_digit_to_increase(release_id=None):
    """
    Returns a string stating the digit to be increased.

    :param release_id: release string
    :return: rebuild if a fermi release, otherwise returns minor

    """
    if fermi_releases.match(release_id):
        digit = 'rebuild'
    elif stability_lines_releases.match(release_id):
        digit = 'rebuild'
    else:
        digit = 'minor'

    return digit

# Gerrit
gerrit_host = r'buic-scm-{}.automotive-wan.com'.format(get_location())
gerrit_ssh_port = 29418
gerrit_https_port = 8443
gerrit_review_template = r'https://{}:{}/#/c/{}/'.format(gerrit_host, gerrit_https_port, '{}')
old_gerrit_host = r'buic-scm.auto.automotive-wan.com'
old_gerrit_url = 'http://{}'.format(old_gerrit_host)

try:
    gerrit_url = os.environ['GERRIT_CHANGE_URL']
    print('GERRIT_CHANGE_URL found with: {}'.format(os.environ['GERRIT_CHANGE_URL']))
    gerrit_url = urlparse(gerrit_url)
    gerrit_url = urlunparse((gerrit_url.scheme, gerrit_url.netloc, '', '', '', ''))
except KeyError:
    gerrit_url = 'https://{}:{}'.format(gerrit_host, gerrit_https_port)
# end: Gerrit

def get_size_multiplier(unit="B"):
    """
    Gets the file size unit multiplier

    :param unit: string
    :return: integer value of multiplier
    """
    multiplier = {
        "B": 1,
        "KB": 1024,
        "MB": 1048576,
        "GB": 1073741824
    }
    return multiplier.get(unit, 1)
