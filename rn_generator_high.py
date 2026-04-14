#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2016-2025 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     rn_generator_high.py
# *
# * Description:  This python file generates a single web page
# *               with the changes in Jira baselines compared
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
# *        D. Castellon    19/12/2017    Add Hal and Framework label
# *****************************************************************************
import sys
import urllib
import http.client
from time import mktime, strptime, time
from datetime import datetime
from itertools import groupby

from cmlib.confluence import CONFLUENCE_URL
from cmlib.confluence.util import get_page_id
from cmlib.jira.query import Query
from cmlib.jira.structures import jira_ticket
from cmlib.jira.util import readTicket, customer_projects, jira_project, \
                            get_platform_from_release, jira_server
from cmlib.documents.release_notes_combined_tp import *
from cmlib.gerrit.query import fetch_merged_revs_by_ticket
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
from cmlib.util.rn_utils import get_banner_gmr_variant
from cmlib.util.rn_utils import get_sharepoint_platform
from cmlib.util.rn_utils import parse_change_log
from cmlib.util.rn_utils import sort_free_string_c
from cmlib.util.rn_utils import ChangeLogTicket
from cmlib.util.rn_utils import fix_baseline_in_list
from cmlib.util.rn_utils import fetch_review_links
from cmlib.util.rn_utils import update_ticket_baselines_reviews
from cmlib.util.rn_utils import parse_ticket_reviews
from cmlib.util.rn_utils import get_is_fermi
from cmlib.util.rn_utils import get_gerrit_release_area
from cmlib.util.rn_utils import get_platform_components
from cmlib.util.rn_utils import generate_rows
from cmlib.util.sanitize import sanitizeString, sanitizePath

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

if len(sys.argv) > 8:
    raise BaseException("ERROR: More parameters than expected were specified")

# Command-line arguments
otp_release_id = sys.argv[1]        # e.g. otp-1.y
util.debug("Parameters: {}".format(len(sys.argv)))
if len(sys.argv) > 7:
    platform = sys.argv[2]              # e.g. High
    otp_baseline = sys.argv[3]          # e.g. otp-1.22.0.0
                                        # or multiple separrated by comma
                                        # e.g. otp-1.25.0.0,otp-1.25.1.0
                                        # or otp-1.22 for Major (delta)
    tvip_baseline = sys.argv[4]         # e.g. TVIP_V00.08.01
                                        # or multiple separated by comma
                                        # e.g. TVIP_V01.16.01,TVIP_V01.16.02
    rel_baseline = sys.argv[5]          # e.g. TP_HIGH_V03.25.00
    reqs_baseline = sys.argv[6]         # e.g. TP_RE_1610
    otp_arch_baseline = sys.argv[7]     # e.g. OTP_ARC_1701
else:
    otp_baseline = sys.argv[2]          # e.g. otp-1.22.0.0
                                        # or multiple separrated by comma
                                        # e.g. otp-1.25.0.0,otp-1.25.1.0
                                        # or otp-1.22 for Major (delta)
    platform = ''
    tvip_baseline = ''
    rel_baseline = ''
    reqs_baseline = ''
    otp_arch_baseline = ''
    line_versions_file = "line_versions.txt"
    line_files_dir = os.path.join(docdir, otp_release_id, otp_baseline)
    if not os.path.exists(line_files_dir):
        raise FileNotFoundError('Directory not found: {}'.format(line_files_dir))
    versions_path = os.path.join(line_files_dir, line_versions_file)
    with codecs.open(versions_path, encoding="utf-8") as versions_handler:
        versions = versions_handler.read()

        for version_name in versions.splitlines():
            if "PLATFORM_NAME" in version_name:
                platform = (version_name.split("="))[1]
                continue
            if "OTP_BASELINE" in version_name:
                otp_baseline = (version_name.split("="))[1]
                continue
            if "TVIP_BASELINE" in version_name:
                tvip_baseline = (version_name.split("="))[1]
                continue
            if "REL_NAME" in version_name:
                rel_baseline = (version_name.split("="))[1]
                continue
            if "REQ_BASELINE" in version_name:
                reqs_baseline = (version_name.split("="))[1]
                continue
            if "OTP_ARCH_BASELINE" in version_name:
                otp_arch_baseline = (version_name.split("="))[1]
                continue
        print(r"""PLATFORM_NAME={platform}
        OTP_BASELINE={otp}
        TVIP_BASELINE={tvip}
        REL_NAME={rel}
        REQ_BASELINE={req}
        OTP_ARCH_BASELINE={arch}""".format(platform=platform, otp=otp_baseline, tvip=tvip_baseline,
                                           rel=rel_baseline, req=reqs_baseline,
                                           arch=otp_arch_baseline))
#end else

# Fixed name resources
otp_versions_file = "otp_versions.txt"
git_change_log_file = "change-log.txt"
modem_pkg_pattern = re.compile(r'qcom-mdm9x\d+.*-modem$', re.IGNORECASE)

# Fixed name variables
release_name = "OTP"
release_id = "TP_HIGH"
new_line = '<br />'
later_related_tag = '<b>Later Related: </b>'
mature_level = [5, 7]
not_mature_level = [0, 1, 2, 3, 4, 6]
not_completed_level = [0, 1, 2, 3, 4, 5, 6]
allowed_severities = ["Critical", "Major"]
vuc_comp_name_ver = "Wind River Diab 5.9.6.1"
app_comp_name_ver = "GCC 6.1.0"
nad_comp_name_ver = "Hexagon 6.4.06 v55"
vuc_comp_vendor = "Wind River"
app_comp_vendor = "Free Software Foundation"
nad_comp_vendor = "Qualcomm"
arch_description = "Architecture baseline for {month} releases."
LTE_NAD_DOC_NAME_BELL = "TP_LTE_Modem_ICD-Bell.docx"
LTE_NAD_DOC_NAME_WATSON = "TP_LTE_Modem_ICD-Bell.docx"
LTE_NAD_DOC_NAME_HIGH = "TP_LTE_Modem_ICD-Edison.docx"
LTE_NAD_DOC_VERSION_BELL = "6.6"
LTE_NAD_DOC_VERSION_WATSON = "6.6"
LTE_NAD_DOC_VERSION_HIGH = "3.0"
HW_SUPPLIER_COMMENTS_9x28 = "Development board variants out there supported including the ones with: \n \
                             NAND: 1590AC2C 512M/128K/2K/4b \n \
                             RAM: 256000K"
HW_SUPPLIER_COMMENTS_9x50 = "Development board variants out there supported including the ones with: \n \
                             NAND: 1590AC2C 512M/128K/2K/4b \n \
                             RAM: 256000K"
HW_SUPPLIER_COMMENTS_high = "Development board variants out there supported \
                             including the ones with 2KB page NAND \
                             with either 256 MB or 512MB capacity and boards \
                             with 4KB page NAND with 512MB capacity."
vuc_target_hw_01 = "GDCM F1K P2 \n TCU Baseboard V1 F1L"
reqs_description = "Requirements baseline for {month} releases."
reqs_version_sharepoint = "0.1"
reqs_version_confluence = "v.1"
vuc_build_config_00 = "build.config"
vuc_build_config_01 = "build_RH850.config (for RH850 F1L) or build_RH850_F1K.config (for RH850 F1K)"

#Constants
CURRENT_DATE = datetime.now()
CURRENT_YEAR = CURRENT_DATE.strftime("%Y")

closed_state = util.closed_state
epic_closed_state = util.epic_closed_state
epic_working_state = util.epic_working_state

test_variant = get_banner_gmr_variant(otp_release_id)

build_base_dir = os.path.join(docdir, otp_release_id)

is_fermi = get_is_fermi(platform)

if not is_fermi:
    PROJECT_NAME = "High Telematics Platform"
else:
    PROJECT_NAME = "Fermi Classic"

#Verifying if it is a multiple otp release or not
if len(otp_release_id.split(".")) == len(otp_baseline.split(".")) and otp_baseline.endswith("."):
    #We have a major instead of a baseline
    util.debug("Processing for Major baseline")
    otp_baseline = get_baselines(build_base_dir, otp_baseline)
else:
    util.debug("Splitting {}".format(otp_baseline))
    otp_baseline = [x for x in otp_baseline.split(",") if x]
    #Sort baselines by the "numeric" part
    otp_baseline.sort(key=util.weight)

util.debug("OTP Baselines: {}".format(otp_baseline))
last_baseline = otp_baseline[-1]
first_baseline = otp_baseline[0]

#Verifying tvip baseline(s)
util.debug("Splitting {}".format(tvip_baseline))
tvip_baseline = [x for x in tvip_baseline.split(",") if x]
tvip_baseline = sorted(tvip_baseline)
util.debug("TVIP Baselines: {}".format(tvip_baseline))
last_tvip_baseline = tvip_baseline[-1]
first_tvip_baseline = tvip_baseline[0]

# Paths and Anchors
gerrit_host = util.gerrit_host
gerrit_url = util.gerrit_url
gerrit_review_url = gerrit_url + r'/{c}/'.format(c='{}')
old_gerrit_host = util.old_gerrit_host
old_gerrit_url = util.old_gerrit_url
old_gerrit_review_url = old_gerrit_url + r'/{c}/'.format(c='{}')
collaborator_host = util.collaborator_host
old_collaborator_host = util.old_collaborator_host
collaborator_review_url = r'http://{host}/ui#review:id=3D{c}'.format(host=collaborator_host,
                                                                     c='{}')
old_collaborator_review_url = r'http://{host}/ui#review:id=3D{c}'.format(host=old_collaborator_host,
                                                                         c='{}')
sharepoint_base = 'https://continental.sharepoint.com/teams/ext_10001455/Project%20Documents'
efs_href_base = '{base}/Releases/TP_SW-EFS-HW_list{plat}.xlsx'
testing_href = '{base}/Releases/Public/{platform}/{year}/{release}'
requirements_href = '{base}/Releases/Public/Requirements/{requirements_baseline}_Reqs_Summary.xlsx'
reqs_confluence_href = r'{base}/display/TP/{requirements_baseline}+Summary'
arch_confluence_href = r'{base}/display/TA/{arch_baseline}+Baseline+Summary'
lte_nad_href = '{base}/Requirements/Modem/{document}'
flashing_bell_href = r'{base}/display/TP/Flashing+procedure#Flashingprocedure-BELL/'
flashing_bell_href += r'WATSONmanualflashingprocedure'
flashing_high_href = '{base}/Releases/Process/Setup/OTP_SW_Flashing_procedure_manual.docx'
flashing_scrub_href = '{base}/Requirements/TP_Flash_Scrub_Software_Upgrade_Procedure.docx'
flashing_tool_href = '{base}/display/TP/NAD+Flashing+Tool+-+NFT'
flashing_rh850_f1l_href = '{base}/User_Manuals_Internal/TVIP/'
flashing_rh850_f1l_href += 'TP_TVIP_Renesas_RH850F1L_Developers_Guide.docx'
flashing_rh850_f1k_href = '{base}/User_Manuals_Internal/TVIP/'
flashing_rh850_f1k_href += 'TP_TVIP_Renesas_RH850F1x_Developers_Guide.docx'
sbl_pageid='773481900'
sbl_info_text = 'TP SBL to load on each NAD HW variant/version'
banner_gmr_base_dir = os.path.join(docdir, otp_release_id, last_baseline, \
    'test_reports_*')
otp_image_loc = r'\\{dfs_server}\TELEMATICS_PLATFORM\TEST_SW\{otp_release}\{c}-devel'
otp_image_loc = otp_image_loc.format(dfs_server=dfs_server, otp_release=otp_release_id, c='{}')
doxygen_url = r'{host}/sdk/{otp_release}/{c}/telematics{suf}/'.format(host=util.publish_url,
                                                                      otp_release=otp_release_id,
                                                                      c='{}', suf='{}')
tvip_icd_href = '{base}/Releases/Public/TVIP/{tvip_vuc}_{suf}/{tvip_vuc}_{suf}_ICD.7Z'
tvip_sp_href = '{base}/Releases/Public/{platform}/{year}/{release}'
tvip_shell_command_00 = 'Shell.bat'
tvip_shell_command_01 = 'Shell_rh850.bat (for RH850 F1L) or Shell_rh850_F1K.bat  (for RH850 F1K)'
oss_packages_docname = 'Package Owners Groups'
oss_packages_href = '{base}/display/TP/Package%2BOwners%2BGroups'
external_documents_url = r'{shared_drive}\{otp_release}\{otp_baseline}\tp_external_doc.zip'.format(shared_drive=DOCDIR_WIN,otp_release=otp_release_id,otp_baseline='{}')
modem_config_manager_href = r'{base}/x/oq1YB'
modem_config_text = 'Modem configuration manager: automatic configuration activation'
pdp_profiles_href = r'{base}/x/B425B'
pdp_profiles_text = 'PDP Profiles (APNs)'
syst_lim_otp_sw_loading_href = '{base}/display/TP/Backward+compatibility+for+SWL+Update+persistence'
syst_lim_otp_sw_loading_text = 'Software loading persistence keys upgrade have some limitations. Please refer to: {link}'
syst_lim_otp_sw_updates_href = '{base}/browse/TP-31513'.format(base=jira_server)
syst_lim_otp_redbend_href = '{base}/browse/TP-36506'.format(base=jira_server)
syst_lim_otp_redbend_text = "There is a limitation with redbend solution when the Update failed during " \
                      "install phase 1. Please refer to: {link}"
syst_lim_otp_sw_updates_text = "Software updates of Modem only or Linux only are not supported. Please refer to: {link}"
confluence_pageid_href = r'{base}/pages/viewpage.action?pageId=3D{pageid}'
confluence_filesystemsize_title = 'File System Size ({release})'
pubilc_interfaces_change_href = '{base}/display/TP/Public+Interface+Change+Notifications'
pd_platform_changes_href = '{base}/display/TP/How+to+PD+take+Platform+changes'
qpst_href = '{base}/display/TP/QPST'


# Document sections
section_9_1   = '<!-- CM_INSERT_POINT_SECTION_9.1 -->'
section_9_2   = '<!-- CM_INSERT_POINT_SECTION_9.2 -->'
section_10    = '<!-- CM_INSERT_POINT_SECTION_10 -->'
section_11_tp = 'SECTION_11_TEMPLATE_START'
section_11_1  = '<!-- CM_INSERT_POINT_SECTION_11.1 -->'
section_12_1  = '<!-- CM_INSERT_POINT_SECTION_12.1 -->'
section_12_2  = '<!-- CM_INSERT_POINT_SECTION_12.2 -->'
section_12_3  = '<!-- CM_INSERT_POINT_SECTION_12.3 -->'
section_13    = '<!-- CM_INSERT_POINT_SECTION_13 -->'


#Document settings
TEST_CONFIGURATIONS_TEXT = "For tested configurations please refer to: "

# Flashing Tool
if otp_release_id == "otp-1.y":
    #Flashing Scrub tool
    flash_tool_href = flashing_scrub_href.format(base=sharepoint_base)
    FLASHING_TOOL = gen_anchord(flash_tool_href, 'Flash Scrub Software Upgrade')
else:#Flashing Tool
    flash_tool_href = flashing_tool_href.format(base=CONFLUENCE_URL)
    FLASHING_TOOL = gen_anchord(flash_tool_href, 'Flashing Tool User Guide')

OTP_NAME = release_name
OTP_RELEASE_ID = release_id
OTP_TARGET = ""
SECOND_REPO_SYNC = ""
SECOND_MAKE = ""
DEFECTS_DISCLAIMER = ""

UNSUPPORTED_SECTIONS = ""
TBD_SECTIONS = ""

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
        REQUIREMENTS_LINK = gen_anchord(reqs_confluence_href, '{} Summary'.format(reqs_baseline))
        REQUIREMENTS_VERSION = reqs_version_confluence
    else:
        requirements_href = requirements_href.format(base=sharepoint_base, requirements_baseline=reqs_baseline)
        REQUIREMENTS_LINK = gen_anchord(requirements_href)
        REQUIREMENTS_VERSION = reqs_version_sharepoint
else:
    util.debug("Invalid Requirements baseline: {}".format(reqs_baseline))

#Architecture
OTP_ARCH_LINK = "NA"
OTP_ARCH_DESCRIPTION = "NA"
OTP_ARCH_VER = "NA"

month = get_month(otp_arch_baseline) if otp_arch_baseline != '-' else None
if month:
    OTP_ARCH_DESCRIPTION = arch_description.format(month=month)
    yearmonth = otp_arch_baseline.split("_")[-1]
    otp_arch_href = arch_confluence_href.format(base=CONFLUENCE_URL, arch_baseline=yearmonth)
    OTP_ARCH_LINK = gen_anchord(otp_arch_href, '{} Baseline Summary'.format(yearmonth))
    OTP_ARCH_VER = "v.1"
else:
    util.debug("Invalid OTP Architecture baseline: {}".format(otp_arch_baseline))

#Customizable Tables
platform_components = get_platform_components(platform)

[COMPONENTS_ROWS_TEMPLATE, unsupported_functionalities] = generate_rows(platform_components)
system_limitations = unsupported_functionalities.copy()
integration_observations = unsupported_functionalities.copy()

if platform == "BELL":
    OTP_TARGET = "M=3D1 bootstrap CAS_TARGET_HW=3Dmdm9x28 OTP_HOST_VERSION=3D{}"
    HW_COMPONENT_NAME = "Beechnut 9x28"
    HW_SUPPLIER_COMMENTS = generate_hw_supplier_comments(HW_SUPPLIER_COMMENTS_9x28)
    HW_CONFIG_VUC_INFO = generate_vuc_info(vuc_target_hw_01)
    SECOND_REPO_SYNC = repo_sync_code
    SECOND_MAKE = make_code.format(cas_target_hw="")
    LTE_NAD_DOC_NAME = LTE_NAD_DOC_NAME_BELL
    LTE_NAD_DOC_VERSION = LTE_NAD_DOC_VERSION_BELL
    lte_nad_href = lte_nad_href.format(base=sharepoint_base,document=LTE_NAD_DOC_NAME_BELL)
    efs_href = efs_href_base.format(base=sharepoint_base, plat='_Bell')
    flashing_href = flashing_bell_href.format(base=CONFLUENCE_URL)
    FLASHING_PROCEDURE = gen_anchord(flashing_href,'Flashing Instructions')
    SBL_INFO = generate_sbl_info(gen_anchord(confluence_pageid_href.format(base=CONFLUENCE_URL,
                                                                           pageid=sbl_pageid),
                                              sbl_info_text))
    MODEM_CONFIGURATION_MANAGER = generate_modem_config_manager(gen_anchord(modem_config_manager_href.format(base=CONFLUENCE_URL), modem_config_text))
    PDP_PROFILES = generate_pdp_profiles(gen_anchord(pdp_profiles_href.format(base=CONFLUENCE_URL), pdp_profiles_text))
    otp_sys_lim_sw_loading_link = gen_anchord(syst_lim_otp_sw_loading_href.format(base=CONFLUENCE_URL))
    otp_sys_lim_rdb_link = gen_anchord(syst_lim_otp_redbend_href)
    system_limitations['OTP'] = syst_lim_otp_sw_loading_text.format(link=otp_sys_lim_sw_loading_link) + '<br>' + syst_lim_otp_redbend_text.format(link=otp_sys_lim_rdb_link)
    AT_GMR_FORMAT = html.escape('"<QC Metabuild ID>", "<Boot Ver>", "<Apps Ver>", "<Modem SW Ver>", "<xQCN Ver>", \
                                "<Conti custom config Ver>", "<OEM Ver>", "<Carrier config Ver>"', quote=True)
    FLASH_IMAGES_FROM_OTP = generate_images_from_otp("Please refer to the Flashing Procedure Manual for more details \
                            about the steps to be used on this process:", FLASHING_PROCEDURE)
    HW_CONFIG_BOARD_LAST_ROW = "no"
    SW_CONFIG_EFS_LAST_ROW = "no"
    SW_CONFIG_COMPILERS_INFO = generate_sw_config_row("VuC", vuc_comp_name_ver,vuc_comp_vendor)
    SW_CONFIG_COMPILERS_INFO += generate_sw_config_row("APP", app_comp_name_ver,app_comp_vendor)
    SW_CONFIG_COMPILERS_INFO += generate_sw_config_row("NAD", nad_comp_name_ver,nad_comp_vendor, "yes")
    #last row in the table
    TVIP_FLASHING = tvip_flashing_rh850.format(anchord="See: {}, {}".format(gen_anchord(flashing_rh850_f1l_href.format(base=sharepoint_base)),gen_anchord(flashing_rh850_f1k_href.format(base=sharepoint_base))))
elif platform == "WATSON":
    OTP_TARGET = "M=3D1 bootstrap CAS_TARGET_HW=3Dmdm9x50 OTP_HOST_VERSION=3D{}"
    HW_COMPONENT_NAME = "Almond 9x50"
    HW_SUPPLIER_COMMENTS = generate_hw_supplier_comments(HW_SUPPLIER_COMMENTS_9x50)
    HW_CONFIG_VUC_INFO = generate_vuc_info(vuc_target_hw_01)
    SECOND_REPO_SYNC = repo_sync_code
    SECOND_MAKE = make_code.format(cas_target_hw="")
    LTE_NAD_DOC_NAME = LTE_NAD_DOC_NAME_WATSON
    LTE_NAD_DOC_VERSION = LTE_NAD_DOC_VERSION_WATSON
    lte_nad_href = lte_nad_href.format(base=sharepoint_base,document=LTE_NAD_DOC_NAME_WATSON)
    efs_href = efs_href_base.format(base=sharepoint_base, plat='_Watson')
    otp_sys_lim_sw_updates_link = gen_anchord(syst_lim_otp_sw_updates_href.format(base=jira_server))
    otp_sys_lim_rdb_link = gen_anchord(syst_lim_otp_redbend_href)
    otp_sys_lim_sw_loading_link = gen_anchord(syst_lim_otp_sw_loading_href.format(base=CONFLUENCE_URL))
    flashing_href = flashing_bell_href.format(base=CONFLUENCE_URL)
    FLASHING_PROCEDURE = gen_anchord(flashing_href,'Flashing Instructions')
    SBL_INFO = generate_sbl_info(gen_anchord(confluence_pageid_href.format(base=CONFLUENCE_URL,
                                                                           pageid=sbl_pageid),
                                             sbl_info_text))
    MODEM_CONFIGURATION_MANAGER = ""
    PDP_PROFILES = ""
    system_limitations['OTP'] = syst_lim_otp_sw_loading_text.format(link=otp_sys_lim_sw_loading_link) + '<br>' + syst_lim_otp_redbend_text.format(link=otp_sys_lim_rdb_link) + '<br>' + syst_lim_otp_sw_updates_text.format(link=otp_sys_lim_sw_updates_link)

    AT_GMR_FORMAT = html.escape('"<QC Metabuild ID>", "<Boot Ver>", "<Apps Ver>", "<Modem SW Ver>", "<xQCN Ver>", \
                                "<Conti custom config Ver>", "<OEM Ver>", "<Carrier config Ver>"', quote=True)
    FLASH_IMAGES_FROM_OTP = generate_images_from_otp("Please refer to the Flashing Procedure Manual for more details \
                            about the steps to be used on this process:", FLASHING_PROCEDURE)
    HW_CONFIG_BOARD_LAST_ROW = "no"
    SW_CONFIG_EFS_LAST_ROW = "no"
    SW_CONFIG_COMPILERS_INFO = generate_sw_config_row("VuC",vuc_comp_name_ver,vuc_comp_vendor)
    SW_CONFIG_COMPILERS_INFO += generate_sw_config_row("APP",app_comp_name_ver,app_comp_vendor)
    SW_CONFIG_COMPILERS_INFO += generate_sw_config_row("NAD",nad_comp_name_ver,nad_comp_vendor,"yes")
    #last row in the table
    TVIP_FLASHING = tvip_flashing_rh850.format(anchord="See: {}, {}".format(gen_anchord(flashing_rh850_f1l_href.format(base=sharepoint_base)),gen_anchord(flashing_rh850_f1k_href.format(base=sharepoint_base))))
else:
    HW_COMPONENT_NAME = "Subaru HW (P8)"
    HW_SUPPLIER_COMMENTS = generate_hw_supplier_comments(HW_SUPPLIER_COMMENTS_high)
    HW_CONFIG_VUC_INFO = ""
    LTE_NAD_DOC_NAME = LTE_NAD_DOC_NAME_HIGH
    LTE_NAD_DOC_VERSION = LTE_NAD_DOC_VERSION_HIGH
    lte_nad_href = lte_nad_href.format(base=sharepoint_base,document=LTE_NAD_DOC_NAME_HIGH)
    efs_href = efs_href_base.format(base=sharepoint_base, plat='')
    flashing_href = flashing_high_href.format(base=sharepoint_base)
    FLASHING_PROCEDURE = gen_anchord(flashing_href, 'Flashing Procedures Document')
    SBL_INFO = ""
    MODEM_CONFIGURATION_MANAGER = ""
    PDP_PROFILES = ""
    system_limitations['OTP'] = ""
    AT_GMR_FORMAT = html.escape('"<Qualcomm Metabuild ID>", "<Boot version>", "<RPM version>", "<LPASS version>", "<Apps version>", \
                     "<Modem FW version>", "<Modem SW version>", "<EFS version>", "<MCFG SW version>", "<OEM version>"', quote=True)
    FLASH_IMAGES_FROM_OTP = generate_images_from_otp("Please follow the instruction in section 7 of release-notes from OTP package")
    HW_CONFIG_BOARD_LAST_ROW = "yes"
    SW_CONFIG_EFS_LAST_ROW = "yes"
    SW_CONFIG_COMPILERS_INFO = ""
    TVIP_FLASHING = tvip_flashing_bolero

LTE_NAD_DOC_LINK = gen_anchord(lte_nad_href)
EFS_VERSION_ANCHOR = gen_anchord(efs_href)

# Main execution
util.header("GETTING OTP SOFTWARE VERSIONS")
PREV_REL_DATE = "-"
PREVIOUS_BASELINE = None

conti_change_doc_list = []
external_change_doc_list = []
otp_versions = []
host_versions = []
modem_version_names = []
otp_hal_versions = []
otp_framework_versions = []

# Check for baselines documents
for baseline in otp_baseline:
    build_files_dir = os.path.join(docdir, otp_release_id, baseline)
    change_log_path = os.path.join(build_files_dir, git_change_log_file)
    if not os.path.exists(build_files_dir):
        util.warning('Build not found: {}. Skipping!'.format(build_files_dir))

    else:
        LINUX_KERNEL_VERSION = "-"
        QCOM_VERSION_BASE = "-"
        MODEM_VERSION_NAME = "-"
        MODEM_VERSION_NUMBER = "-"
        OTP_VERSION = "-"
        OTP_HOST_VERSION = "-"
        OTP_HAL_VERSION = "-"
        OTP_FRAMEWORK_VERSION = "-"
        OTP_TOOLCHAIN_VERSION = "-"
        API_HAL_VERSION = "-"
        API_FW_VERSION = "-"

        versions_path = os.path.join(build_files_dir, otp_versions_file)
        if not os.path.exists(versions_path):
            util.warning('{} does not exist! Skipping {} baseline!'.format(versions_path, baseline))
            continue

        with open(versions_path)  as versions_handler:
            versions = versions_handler.read()

            for version_name in versions.splitlines():
                if ("PREV_REL_DATE" in version_name) and (PREV_REL_DATE == "-"):
                    PREV_REL_DATE = (version_name.split("="))[1] if (version_name.split("="))[1] else "-"
                    continue
                if ("PREVIOUS_BASELINE" in version_name) and (PREVIOUS_BASELINE is None):
                    PREVIOUS_BASELINE = (version_name.split("="))[1]
                    continue
                if "QCOM_METABUILD_STRING" in version_name:
                    QCOM_VERSION_BASE = (version_name.split("="))[1]
                    continue
                if "NAD_CAS_MODEM_STRING" in version_name:
                    MODEM_VERSION_NAME = (version_name.split("="))[1]
                    MODEM_VERSION_NUMBER = (MODEM_VERSION_NAME.split("_"))[-1]
                    if not MODEM_VERSION_NAME in modem_version_names:
                       modem_version_names.append(MODEM_VERSION_NAME)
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
                if "OTP_HAL_VERSION" in version_name:
                    OTP_HAL_VERSION = (version_name.split("="))[1]
                    if not OTP_HAL_VERSION in otp_hal_versions:
                       otp_hal_versions.append(OTP_HAL_VERSION)
                    continue
                if "OTP_FRAMEWORK_VERSION" in version_name:
                    OTP_FRAMEWORK_VERSION = (version_name.split("="))[1]
                    if not OTP_HAL_VERSION in otp_framework_versions:
                       otp_framework_versions.append(OTP_FRAMEWORK_VERSION)
                    continue
                if "API_HAL_VERSION" in version_name:
                    API_HAL_VERSION = (version_name.split("="))[1]
                    continue
                if "API_FW_VERSION" in version_name:
                    API_FW_VERSION = (version_name.split("="))[1]
                    continue
                if "OTP_TOOLCHAIN_VERSION" in version_name:
                    OTP_TOOLCHAIN_VERSION = (version_name.split("="))[1]
                    continue
                if "LINUX_KERNEL_VERSION" in version_name:
                    LINUX_KERNEL_VERSION = (version_name.split("="))[1]
                    continue

        #OTP_VERSION_NUMBER = (OTP_VERSION.split("-"))[1]
        OTP_VERSION_NUMBER = '-'.join(OTP_VERSION.split('-')[1:])
        #if "mdm9x" in  OTP_VERSION_NUMBER:
        #    OTP_VERSION_NUMBER += "-" + (OTP_VERSION.split("-"))[2]
        #    if "sop" in OTP_VERSION_NUMBER or "-devel-" in OTP_VERSION_NUMBER:
        #        OTP_VERSION_NUMBER += "-" + (OTP_VERSION.split("-"))[3]

        if OTP_FRAMEWORK_VERSION != "-" and OTP_HAL_VERSION != "-":
            OTP_FRAMEWORK_VERSION_NUMBER = (OTP_FRAMEWORK_VERSION.split("-"))[2]
            if "framework" in  OTP_FRAMEWORK_VERSION_NUMBER:
                OTP_FRAMEWORK_VERSION_NUMBER += "-" + (OTP_FRAMEWORK_VERSION.split("-"))[2]

            OTP_HAL_VERSION_NUMBER = (OTP_HAL_VERSION.split("-"))[2]
            if "hal" in  OTP_HAL_VERSION_NUMBER:
                OTP_HAL_VERSION_NUMBER += "-" + (OTP_HAL_VERSION.split("-"))[2]
        else:
            OTP_FRAMEWORK_VERSION_NUMBER = not_support_txt
            OTP_HAL_VERSION_NUMBER = not_support_txt

        print(r"""MODEM_VERSION={modem}
        QCOM_VERSION={qcom}
        OTP_VERSION={otp}
        LINUX_KERNEL_VERSION={kv}
        OTP_HOST_VERSION={host}
        PREV_REL_DATE={rel}
        OTP_HAL_VERSION={hal}
        OTP_FRAMEWORK_VERSION={fwk}
        OTP_TOOLCHAIN_VERSION={tcv}
        API_HAL_VERSION={api_hal}
        API_FW_VERSION={api_fw}""".format(modem=MODEM_VERSION_NAME, qcom=QCOM_VERSION_BASE, otp=OTP_VERSION, kv=LINUX_KERNEL_VERSION, host=OTP_HOST_VERSION, rel=PREV_REL_DATE,hal=OTP_HAL_VERSION,fwk=OTP_FRAMEWORK_VERSION,api_hal=API_HAL_VERSION,api_fw=API_FW_VERSION,tcv=OTP_TOOLCHAIN_VERSION))

        util.header("PARSING ALL INCLUDED CHANGES FROM aumovio.com for {}".format(OTP_VERSION))
        change_doc_list = parse_change_log(change_log_path, OTP_VERSION)

        for a_change in change_doc_list:
            # Changes are not being treated as 'commit' unit but 'ticket'
            ticket_name = a_change[2].upper()
            ticket_name = re.sub('[^a-zA-Z0-9#_\-,\s]+', '', ticket_name)
            ticket_name = re.split('[\s]+', ticket_name)
            ticket_pkg  = a_change[4].split('/')[-1] #needed to know if applies for MODEM

            util.debug("Processing for {} in pkg:{}-".format(ticket_name,ticket_pkg))
            # TODO: change 'in' for a RegEx
            if ("conti" in a_change[5].lower() or "aumovio" in a_change[5].lower()
                or ticket_name[-1]): # not the best filter but works right no
                if len(ticket_name) > 1:
                    for single_ticket in ticket_name:
                        aTicket = ChangeLogTicket(single_ticket)
                        aTicket.otp_version = OTP_VERSION
                        if modem_pkg_pattern.match(ticket_pkg):
                            aTicket.modem_version = MODEM_VERSION_NAME
                        if aTicket not in conti_change_doc_list:
                            conti_change_doc_list.append(aTicket)
                            util.debug("Appending {} to the list: {}".format(single_ticket, aTicket))
                        else:
                            util.debug("{} already in the list".format(aTicket))
                elif ticket_name:
                    if ticket_name[-1]:
                        aTicket = ChangeLogTicket(ticket_name[-1])
                        aTicket.otp_version = OTP_VERSION
                        if modem_pkg_pattern.match(ticket_pkg):
                            aTicket.modem_version = MODEM_VERSION_NAME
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
if not otp_versions:
    raise BaseException("ERROR: No OTP versions found: {}".format(otp_baseline))

LAST_OTP_VERSION = OTP_VERSION
LAST_OTP_VERSION_NUMBER = OTP_VERSION_NUMBER
LAST_MODEM_VERSION_NAME = MODEM_VERSION_NAME
LAST_MODEM_VERSION_NUMBER = MODEM_VERSION_NUMBER
LAST_HOST_VERSION = OTP_HOST_VERSION
HOST_VERSION_NUMBER = OTP_HOST_VERSION.split("-")[-1]
OTP_TOOLCHAIN_VERSION_NAME = OTP_TOOLCHAIN_VERSION.split("otp-")[1]
LAST_OTP_HAL_VERSION = OTP_HAL_VERSION
LAST_OTP_HAL_VERSION_NUMBER = OTP_HAL_VERSION_NUMBER
LAST_OTP_FRAMEWORK_VERSION = OTP_FRAMEWORK_VERSION
LAST_OTP_FRAMEWORK_VERSION_NUMBER = OTP_FRAMEWORK_VERSION_NUMBER
OTP_REPO_NAME = LAST_OTP_VERSION
util.debug("LAST_OTP_VERSION: {}".format(LAST_OTP_VERSION))
util.debug("LAST_OTP_VERSION_NUMBER: {}".format(LAST_OTP_VERSION_NUMBER))
util.debug("LAST_MODEM_VERSION_NAME: {}".format(LAST_MODEM_VERSION_NAME))
util.debug("LAST_MODEM_VERSION_NUMBER: {}".format(LAST_MODEM_VERSION_NUMBER))
util.debug("otp_versions: {}".format(otp_versions))
util.debug("modem_version_names: {}".format(modem_version_names))
util.debug("LAST_OTP_HOST_VERSION: {}".format(LAST_HOST_VERSION))
util.debug("HOST_VERSION_NUMBER: {}".format(HOST_VERSION_NUMBER))
util.debug("host_versions: {}".format(host_versions))
util.debug("LAST_OTP_HAL_VERSION: {}".format(LAST_OTP_HAL_VERSION))
util.debug("LAST_OTP_FRAMEWORK_VERSION: {}".format(LAST_OTP_FRAMEWORK_VERSION))
util.debug("API_HAL_VERSION: {}".format(API_HAL_VERSION))
util.debug("API_FW_VERSION: {}".format(API_FW_VERSION))
util.debug("OTP_TOOLCHAIN_VERSION: {}".format(OTP_TOOLCHAIN_VERSION))
util.debug("LINUX_KERNEL_VERSION: {}".format(LINUX_KERNEL_VERSION))
DOXYGEN_LABEL = "Doxygen APIs:"
doxygen_otp_url = doxygen_url.format(LAST_OTP_VERSION,'')
DOXYGEN_LINK = gen_anchord(doxygen_otp_url,doxygen_otp_url)

if 'framework' in util.get_components(otp_release_id):
    doxygen_fw_url = doxygen_url.format(LAST_OTP_VERSION,'_framework')
    DOXYGEN_LINK += ', {}'.format(gen_anchord(doxygen_fw_url,doxygen_fw_url))

if 'hal' in util.get_components(otp_release_id):
    doxygen_hal_url = doxygen_url.format(LAST_OTP_VERSION,'_hal')
    DOXYGEN_LINK += ', {}'.format(gen_anchord(doxygen_hal_url,doxygen_hal_url))

#Storage Location
OTP_IMAGE_LOCATION = gen_anchord(otp_image_loc.format(LAST_OTP_VERSION))
OTP_RELEASE_AREA = get_gerrit_release_area(LAST_OTP_VERSION)

util.debug("PREV_REL_DATE: {}".format(PREV_REL_DATE))
if PREV_REL_DATE == "-":
    raise BaseException("ERROR: Previous Release Date found!")
previous_release_date = strptime(PREV_REL_DATE, "%a %b %d %H:%M:%S %Y %z")

util.header("GETTING TVIP SOFTWARE VERSIONS")
git_tvip = False
tvip_repository = "Tvip"
tvip_versions = []
tvip_vuc_versions = []

for baseline in tvip_baseline:
    TVIP_VERSION_NAME = baseline.upper()
    TVIP_VERSION_NUMBER = (TVIP_VERSION_NAME.split("_"))[-1]
    TVIP_VUC_VERSION_NAME = (TVIP_VERSION_NAME.split("_"))[0] + "_VUC_" + TVIP_VERSION_NUMBER

    tvip_directory = "{}_rh850".format(TVIP_VUC_VERSION_NAME)
    util.debug("tvip_directory: {}".format(tvip_directory))
    git_tvip = False

    if not TVIP_VERSION_NUMBER.startswith("V00"):
        tvip_files_dir = os.path.join(docdir, tvip_repository, tvip_directory)
        if not os.path.exists(build_files_dir):
            util.debug('TVIP Directory not found: {}'.format(tvip_files_dir))
            #tvip from CM Synergy or not generated
        else:
            #tvip from git
            git_tvip = True
            change_log_path = os.path.join(tvip_files_dir, git_change_log_file)
            mystring = "PARSING ALL INCLUDED CHANGES FROM aumovio.com for {}"
            util.header(mystring.format(TVIP_VUC_VERSION_NAME))
            try:
                tvip_change_doc_list = parse_change_log(change_log_path, TVIP_VUC_VERSION_NAME)
                for a_change in tvip_change_doc_list:
                    # Changes are not being treated as 'commit' unit but 'ticket'
                    ticket_name = a_change[2].upper()
                    ticket_name = re.sub('[^a-zA-Z0-9#_\-,\s]+', '', ticket_name)
                    ticket_name = re.split('[\s]+', ticket_name)

                    # TODO: change 'in' for a RegEx
                    if ("conti" in a_change[5].lower() or "aumovio" in a_change[5].lower()
                        or ticket_name[-1]): # not the best filter but works right no
                        if len(ticket_name) > 1:
                            for single_ticket in ticket_name:
                                aTicket = ChangeLogTicket(single_ticket)
                                aTicket.tvip_version = TVIP_VUC_VERSION_NAME
                                if aTicket not in conti_change_doc_list:
                                    conti_change_doc_list.append(aTicket)
                                    util.debug("Appending {} to the list: {}".format(single_ticket, aTicket))
                                else:
                                    util.debug("{} already in the list".format(aTicket))
                        elif ticket_name:
                            if ticket_name[-1]:
                                aTicket = ChangeLogTicket(ticket_name[-1])
                                aTicket.tvip_version = TVIP_VUC_VERSION_NAME
                                if aTicket not in conti_change_doc_list:
                                    conti_change_doc_list.append(aTicket)
                                    util.debug("Appending {} to the list: {}".format(ticket_name[-1], aTicket))
                                else:
                                    util.debug("{} already in the list".format(aTicket))
                            else:
                                print('Not including commit without id: ', a_change[6])
                    else:
                        external_change_doc_list.append(a_change)
            except BaseException:
                util.warning("Error when opening {}. Skipping!".format(change_log_path))
                TVIP_VUC_VERSION_NAME = None
    if TVIP_VUC_VERSION_NAME:
        tvip_version = {'vuc_version': TVIP_VUC_VERSION_NAME, 'git_tvip': git_tvip, 'number': TVIP_VERSION_NUMBER, 'version': TVIP_VERSION_NAME}
        tvip_versions.append(tvip_version)
        tvip_vuc_versions.append(TVIP_VUC_VERSION_NAME)
        util.debug('tvip_version: {}'.format(tvip_version))
    else:
        util.debug('{} skipped!'.format(baseline))
#End tvip_baselines

#Host versions
util.header("GETTING HOST SOFTWARE VERSIONS")
host_release_id = "otp-host-1.y"
otp_host_versions = []
for baseline in host_versions:
    build_files_dir = os.path.join(docdir, host_release_id, baseline)
    if not os.path.exists(build_files_dir):
        raise FileNotFoundError('Host directory not found: {}'.format(build_files_dir))
    change_log_path = os.path.join(build_files_dir, git_change_log_file)
    mystring = "PARSING ALL INCLUDED CHANGES FROM aumovio.com for {}"
    util.header(mystring.format(baseline))
    try:
        host_change_doc_list = parse_change_log(change_log_path, baseline)
        for a_change in host_change_doc_list:
            # Changes are not being treated as 'commit' unit but 'ticket'
            ticket_name = a_change[2].upper()
            ticket_name = re.sub('[^a-zA-Z0-9#_\-,\s]+', '', ticket_name)
            ticket_name = re.split('[\s]+', ticket_name)

            # TODO: change 'in' for a RegEx
            if ("conti" in a_change[5].lower() or "aumovio" in a_change[5].lower()
                or ticket_name[-1]): # not the best filter but works right now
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

valid_versions = otp_versions + modem_version_names + tvip_vuc_versions + otp_host_versions
util.debug("Versions in scope: {}".format(valid_versions))
otp_release_root = otp_release_id.split(".y")[0]
host_release_root = host_release_id.split(".y")[0]
modem_release_root = util.get_modem_from_otp(otp_release_id)
util.debug("roots: {},{},{}".format(otp_release_root, host_release_root, modem_release_root))
all_tickets = []
non_platform_tickets = []
all_included_epic = []
all_included_defects = []
all_included_subtasks = []
all_included_stories = []
all_included_enablerstories = []
remaining_cr = []
new_defect = []
all_remaining_defects = []   # not only those created after the previous release
all_customer_problem = []   # Holds all the customer ticket currently open
solved_customer_ticket = []  # Contains all those customer Epics/Defects 'solved'
ongoing_customer_problem = []  # Contains all those tickets worked release

# default values
vuc_changes = []
modem_changes = []
valid_tickets = []

jira_querier = Query()
if not jira_querier.client:
    raise BaseException("ERROR: Connection to Jira could not be established!")

#Reading Jira Tickets
util.header("Verifying tickets in Jira")
util.header2("Add tickets from change-log.txt")
for one_ticket in reversed(conti_change_doc_list):
    a_ticket = one_ticket.ticket
    OTP_VERSION = one_ticket.otp_version
    MODEM_VERSION_NAME = one_ticket.modem_version
    TVIP_VUC_VERSION_NAME = one_ticket.tvip_version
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
                if MODEM_VERSION_NAME:
                    temp_fsc.append(MODEM_VERSION_NAME)
                if TVIP_VUC_VERSION_NAME:
                    temp_fsc.append(TVIP_VUC_VERSION_NAME)
                if OTP_HOST_VERSION:
                    temp_fsc.append(OTP_HOST_VERSION)
                util.debug("change-log entry for: {}".format(temp_fsc))
                if integrated_into:
                    for baseline in integrated_into:
                        baseline = re.sub('\_rh850$','',baseline)
                        print("Integrated into: {}".format(baseline))
                        if baseline in temp_fsc:
                            #Jira information and change-log match
                            util.debug("Appending {}".format(baseline))
                            int_into.append(baseline)
                        elif baseline in valid_versions:
                            #Info from Jira does not match with change-log, at least for now
                            util.debug("Appending +{}".format(baseline))
                            int_into.append("+{}".format(baseline))
                        elif baseline.startswith(otp_release_root):
                            util.debug("Appending ?{}".format(baseline))
                            int_into.append("?{}".format(baseline))
                        elif baseline.startswith(host_release_root):
                            util.debug("Appending ?{}".format(baseline))
                            int_into.append("?{}".format(baseline))
                        elif baseline.startswith(modem_release_root):
                            util.debug("Appending ?{}".format(baseline))
                            int_into.append("?{}".format(baseline))
                        else:
                            util.debug("Ignoring {} as it is out of scope!".format(baseline))
                else:
                    util.debug("Integrated into: None")
                if temp_fsc:
                    for baseline in temp_fsc:
                        baseline = '{}_rh850'.format(baseline) if baseline.startswith('TVIP') else baseline
                        util.debug("temp_fsc: {}".format(baseline))
                        if baseline not in integrated_into:
                            util.debug("Appending *{}".format(baseline))
                            int_into.append("*{}".format(baseline))
                temp_change.set_free_string_c(int_into)
                for fsc in temp_change.get_free_string_c():
                    util.debug(fsc)
                responsible_organization = temp_change.get_responsible_organization()
                if responsible_organization == "Telematics Platform":
                    util.debug("Appending Jira ticket {}".format(temp_change))
                    all_tickets.append(temp_change)
                else:
                    util.debug("Non Platform Jira ticket {}".format(temp_change))
                    non_platform_tickets.append(temp_change)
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
            if MODEM_VERSION_NAME:
                integrated_into = fix_baseline_in_list(MODEM_VERSION_NAME, integrated_into)
            if TVIP_VUC_VERSION_NAME:
                integrated_into = fix_baseline_in_list(TVIP_VUC_VERSION_NAME, integrated_into)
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
                #Removing suffix _rh850 from ticket baselines
                baseline = re.sub('\_rh850$','',baseline)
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

util.header3('modem component')
for a_modem_version in modem_version_names:
    modem_changes_free = jira_querier.get_tickets_by_integrated_into(a_modem_version)

    for modem_ticket in modem_changes_free:
        modem_display = modem_ticket.get_display()
        request_type = modem_ticket.get_request_type()

        warning = 'WARNING: {} not related to an entry in change-log'
        for included_cr in all_tickets:
            included_display = sanitizeString(included_cr.get_display())
            if modem_display == included_display:
                break
        else:
            print(warning.format(modem_display))
            temp_fsc = []
            integrated_into = modem_ticket.get_free_string_c()
            for baseline in integrated_into:
                #Removing suffix _rh850 from ticket baselines
                baseline = re.sub('\_rh850$','',baseline)
                if baseline in valid_versions:
                    temp_fsc.append('+' + baseline)
            util.debug("Integrated into: {}".format(temp_fsc))
            modem_ticket.set_free_string_c(temp_fsc)

            #Verifying Review link
            if not modem_ticket.get_review_link():
                #Review Link field empty. Fetching reviews from gerrit
                util.debug("Fetching gerrit reviews for {}...".format(modem_display))
                review_link = fetch_review_links(modem_display)
                print("Fetched Review link: {}".format(review_link))
                modem_ticket.set_review_link(review_link)

            all_tickets.append(modem_ticket)

util.header3('vuc component')
for a_tvip_version in tvip_versions:
    TVIP_VERSION_NUMBER = a_tvip_version['number']
    TVIP_VUC_VERSION_NAME = a_tvip_version['vuc_version']
    TVIP_VERSION_NAME = a_tvip_version['version']
    git_tvip = a_tvip_version['git_tvip']
    util.debug("git_tvip for {}: {}".format(TVIP_VERSION_NAME,git_tvip))

    #for vuc_ticket in vuc_changes:
    if not git_tvip:
        util.debug("Old tvip tickets are not located in Jira. Nothing to do here.")
    else:
        vuc_changes = jira_querier.get_tickets_by_integrated_into("{}_rh850".format(TVIP_VUC_VERSION_NAME))
        for vuc_ticket in vuc_changes:
            vuc_display = sanitizeString(vuc_ticket.get_display())
            request_type = vuc_ticket.get_request_type()

            warning = 'WARNING: {} not related to an entry in change-log'
            for included_cr in all_tickets:
                included_display = sanitizeString(included_cr.get_display())
                if vuc_display == included_display:
                    break
            else:
                print(warning.format(vuc_display))
                temp_fsc = []
                integrated_into = vuc_ticket.get_free_string_c()
                for baseline in integrated_into:
                    #Removing suffix _rh850 from ticket baselines
                    baseline = re.sub('\_rh850$','',baseline)
                    if baseline in valid_versions:
                        temp_fsc.append('+' + baseline)
                util.debug("Integrated into: {}".format(temp_fsc))
                vuc_ticket.set_free_string_c(temp_fsc)

                #Verifying Review link
                if not vuc_ticket.get_review_link():
                    #Review Link field empty. Fetching reviews from gerrit
                    util.debug("Fetching gerrit reviews for {}...".format(vuc_display))
                    review_link = fetch_review_links(vuc_display)
                    print("Fetched Review link: {}".format(review_link))
                    vuc_ticket.set_review_link(review_link)

                all_tickets.append(vuc_ticket)
else:
    util.warning('TVIP_VERSIONS not available')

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
                #Removing suffix _rh850 from ticket baselines
                baseline = re.sub('\_rh850$','',baseline)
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
    defect_severity = defect.get_severity()

    if defect_severity in allowed_severities:
        for otp_filter in otp_baseline:
            if (previous_release_date < creation_date) or (otp_filter in defect_head):
                if defect_number not in [pr.get_display() for pr in new_defect]:
                    new_defect.append(defect)
                    util.debug("Appending new Defects {}:{}".format(defect_number,defect_head))
        all_remaining_defects.append(defect)
        util.debug("Appending open Defect {}:{}".format(defect_number,defect_head))
    else:
        util.debug("Ignoring {} as Severity is {}...".format(defect_number, defect_severity))


util.header2('Getting all Resolved Customer Epic/Defect')
for change in all_tickets:
    valid_baselines = False
    for aBaseline in change.get_free_string_c():
        if not aBaseline.startswith('?'):
            #At least one baseline within scope
            valid_baselines = True
            break
    if valid_baselines:
        if change.get_reported_by_customer().lower() == "yes":
            ct_status = change.get_status().lower()
            if ct_status in closed_state or ct_status in epic_closed_state:
                if ct_status != "closed":
                    solved_customer_ticket.append(change)
                    util.debug("Appending Solved Customer {}".format(change.get_display()))
            else:
                ongoing_customer_problem.append(change)
                util.debug("Appending Ongoing Customer {}".format(change.get_display()))
        else:
            util.debug("{} Reported by Customer:{}".format(change.get_display(),change.get_reported_by_customer()))
    else:
        util.debug("Ticket not considered: {} as of {}".format(change.get_display(),','.join(sorted(change.get_free_string_c(),reverse=True))))

# Open customer Epic/Defect
util.header2('Getting all Open Customer Epic/Defect')
for customer_ticket in jira_querier.get_customer_tickets(otp_release_id,aVariant=variant):
    status_lower = customer_ticket.get_status().lower()
    if status_lower not in closed_state and status_lower not in epic_closed_state:
        if status_lower in ["in progress"]:
            if customer_ticket not in ongoing_customer_problem:
                ongoing_customer_problem.append(customer_ticket)
                util.debug("Appending Ongoing Customer {}".format(customer_ticket.get_display()))
            else:
                util.debug("{} already in Ongoing Customer tickets".format(customer_ticket.get_display()))
        else:
            all_customer_problem.append(customer_ticket)
            util.debug("Appending Open Customer {}".format(customer_ticket.get_display()))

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

util.header2("Non Platform Tickets:")
for change in non_platform_tickets:
    print(change)

util.header2("All remaining Defects:")
for change in new_defect:
    print(change)

util.header2("All remaining CRs:")
for change in remaining_cr:
    print(change)

util.header2("All solved customer tickets")
for customer in solved_customer_ticket:
    print(customer)

util.header2("All ongoing customer tickets")
for customer in ongoing_customer_problem:
    print(customer)

util.header2("ALL OPEN CUSTOMER TICKETS")
for customer in all_customer_problem:
    print(customer)


util.header('KPI Stuff')
kpi_list = []
util.header2('sccd')
git_tvip = tvip_versions[-1]['git_tvip']
TVIP_VUC_VERSION_NAME = tvip_versions[-1]['vuc_version']
TVIP_VERSION_NAME = tvip_versions[-1]['version']
if git_tvip:
    TVIP_SCCD = "{}_rh850".format(TVIP_VUC_VERSION_NAME)
    TVIP_ICD_RH850_LABEL = "ICD for RH850:"
    TVIP_ICD_RH850_LINK = tvip_icd_href.format(base=sharepoint_base,tvip_vuc=TVIP_VUC_VERSION_NAME,suf="rh850")
    TVIP_ICD_RH850_LINK = gen_anchord(TVIP_ICD_RH850_LINK)
    SHELL_COMMAND = tvip_shell_command_01
    VUC_BUILD_CONFIG = vuc_build_config_01
else:
    TVIP_SCCD = TVIP_VERSION_NAME
    TVIP_ICD_RH850_LABEL = ""
    TVIP_ICD_RH850_LINK = ""
    SHELL_COMMAND = tvip_shell_command_00
    VUC_BUILD_CONFIG = vuc_build_config_00

baselines = [("OTP", LAST_OTP_VERSION), ("MODEM", LAST_MODEM_VERSION_NAME), ("TVIP", TVIP_SCCD)]
print(baselines)
for tag, baseline in baselines:
    #mod = baseline[:5].lower() if tag == 'OTP' else baseline[:3].lower()
    if tag == 'OTP':
        # For FERMI this will need to be adapted for MODEMAP and EXTAP matches
        mod = baseline[:5].lower()
    elif (tag == 'MODEM') and ('mdm9x28' in otp_release_id):
        mod = 'mod28'
    elif (tag == 'MODEM') and ('mdm9x50' in otp_release_id):
        mod = 'mod50'
    elif (tag == 'TVIP') and git_tvip:
        mod = 'tvi850'
    else:
        mod = baseline[:3].lower()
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
HTP_rn = tp_rn_doc(template_doc, rel_baseline)

#locating gmr_file and banner file
banner_path = util.find_path(banner_gmr_base_dir, "banner.txt")
gmr_path = util.find_path(banner_gmr_base_dir, "gmr.txt", ignore_case=True)
if banner_path:
    banner_line = util.read_file(banner_path)
else:
    banner_line = '&lt;Not available&gt;'
if gmr_path:
    gmr_line = util.read_file(gmr_path).replace('\n', '')
else:
    gmr_line = '&lt;Not available&gt;'

TVIP_BAN_TEXT = "Banner TVIP:"
#Same directory for Bell banner and banner_vuc
vuc_banner_path = util.find_path(banner_gmr_base_dir, "banner_vuc.txt")
if vuc_banner_path:
    TVIP_BANNER = util.read_file(vuc_banner_path)
else:
    TVIP_BANNER = '&lt;Not available&gt;'

stabilities_list = ['sop', '2.50.2', '2.64.1', '2.69.0', 'hmc']
matching = [item for item in stabilities_list if item in otp_release_id]
if matching:
    rel_baseline_base = rel_baseline
else:
    rel_baseline_parts = rel_baseline.split(".")
    rel_base_number = ".".join(rel_baseline_parts[:-1]) + "."
    rel_baseline_base = rel_base_number + '00'

sharepoint_platform = get_sharepoint_platform(otp_release_id)
testing_href = testing_href.format(base=sharepoint_base, platform=sharepoint_platform, \
    year=CURRENT_YEAR, release=rel_baseline_base)
TESTING_SHAREPOINT = gen_anchord(testing_href, rel_baseline_base)

#The year to the path was added here mostly as a "placeholder"
#as the path of the TVIP's location changed to also include
#the year where it was created
TVIP_SHAREPOINT = tvip_sp_href.format(base=sharepoint_base, platform=tvip_repository, \
    year=CURRENT_YEAR, release=TVIP_SCCD)

OTP_TARGET = OTP_TARGET.format(LAST_HOST_VERSION)
oss_packages_href = oss_packages_href.format(base=CONFLUENCE_URL)
OSS_PACKAGE_LINK = gen_anchord(oss_packages_href, oss_packages_docname)

util.header2('Section 2.2: Identification')
HTP_rn.remove_fw_baseline_text()
HTP_rn.remove_framework_component_row()

util.header2('Section 3: Documentation Baseline')
if is_fermi:
    HTP_rn.remove_lte_nad_row_text()

util.header2('Section 4.1: API Changes')
if not API_HAL_VERSION == "-":
    API_HAL_VERSION_CODE = api_version_code.format(version=API_HAL_VERSION,component="HAL")
    util.debug("API HAL VERSION: {}".format(API_HAL_VERSION))
else:
    API_HAL_VERSION_CODE = ""
if not API_FW_VERSION == "-":
    API_FW_VERSION_CODE = api_version_code.format(version=API_FW_VERSION,component="FW")
    util.debug("API FW VERSION: {}".format(API_FW_VERSION))
else:
    API_FW_VERSION_CODE = ""

if API_HAL_VERSION_CODE + API_FW_VERSION_CODE:
    API_FW_VERSION_CODE += api_version_separator

PUBLIC_INTERFACES_CHANGE = gen_anchord(pubilc_interfaces_change_href.format(base=CONFLUENCE_URL),
                                       "Public Interface Change Notifications")

util.header2('Section 6: Installation')
ubuntu_migration_page_id = "1345159890"
qdart_qrct_page_id = "1345185162"
if not is_fermi:
    UBUNTU_VERSION = ubuntu16_text
else:
    ubuntu_migration_href =confluence_pageid_href.format(base = CONFLUENCE_URL,
                                                         pageid = ubuntu_migration_page_id)
    ubuntu_migration_link = gen_anchord(ubuntu_migration_href, 'Ubuntu 18 Migration')
    UBUNTU_VERSION = ubuntu18_text.format(line=OTP_VERSION.split(".")[0],
                                          link=ubuntu_migration_link)
PD_PLATFORM_CHANGES = gen_anchord(pd_platform_changes_href.format(base=CONFLUENCE_URL),
                                  'How to PD take Platform changes')
QPST_LINK = gen_anchord(qpst_href.format(base=CONFLUENCE_URL),'QPST')
qdart_qrct_href = confluence_pageid_href.format(base=CONFLUENCE_URL, pageid=qdart_qrct_page_id)
QDART_QRCT_LINK = gen_anchord(qdart_qrct_href, 'QDART & QRCT')

util.header2('Section 9.6: External Documents')
if otp_release_id in util.external_documents_releases:
    ext_doc_link = external_documents_url.format(LAST_OTP_VERSION)
    util.debug(ext_doc_link)
    EXTERNAL_DOCUMENTS_LINK = gen_anchord(ext_doc_link,ext_doc_link)
    HTP_rn.update_tokens("TITLE.EXTERNAL_DOCUMENTS_LINK", EXTERNAL_DOCUMENTS_LINK)
else:
    util.debug("Release {} not suitable for External Documens: Removing section!".format(otp_release_id))
    HTP_rn.remove_external_documents()

UNSUPPORTED_FUNCTIONALITIES_ROWS = fill_row_content(COMPONENTS_ROWS_TEMPLATE,
                                                    platform_components,
                                                    unsupported_functionalities)
SYSTEM_LIMITATION_ROWS = fill_row_content(COMPONENTS_ROWS_TEMPLATE,
                                          platform_components,
                                          system_limitations)
INTEGRATION_OBSERVATIONS_ROWS = fill_row_content(COMPONENTS_ROWS_TEMPLATE,
                                                 platform_components,
                                                 integration_observations)

CM_TOOLS_VERSION_TABLE = generate_tools_version_table(cm_tools_version)
UT_TOOLS_VERSION_TABLE = generate_tools_version_table(ut_tools_version)

tvips = [ a['version'] for a in tvip_versions ]
util.debug("TVIP Versions: {}".format(tvips))
HTP_rn.update_tokens("TITLE.PROJECT_NAME", PROJECT_NAME)
HTP_rn.update_tokens("TITLE.GMR_STRING", gmr_line)
HTP_rn.update_tokens("TITLE.BANNER_STRING", banner_line)
HTP_rn.update_tokens("TITLE.RELEASE_NAME", rel_baseline_base)
HTP_rn.update_tokens("TITLE.RELEASE_CURRENT", rel_baseline)
HTP_rn.update_tokens("TITLE.RELEASE_LONG_DATE", CURRENT_DATE.strftime("%d %b %Y"))
HTP_rn.update_tokens("TITLE.RELEASE_DATE", CURRENT_DATE.strftime("%m/%d/%Y"))
HTP_rn.update_tokens("TITLE.PREVIOUS_RELEASE_DATE", PREV_REL_DATE)
HTP_rn.update_tokens("TITLE.OTP_VERSION_NAME", LAST_OTP_VERSION)
HTP_rn.update_tokens("TITLE.OTP_VERSIONS_NAME", ', '.join(otp_versions))
HTP_rn.update_tokens("TITLE.OTP_VERSION_NUMBER", LAST_OTP_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.OTP_HAL_VERSION_NAME", LAST_OTP_HAL_VERSION)
HTP_rn.update_tokens("TITLE.OTP_HAL_VERSION_NUMBER", LAST_OTP_HAL_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.OTP_FRAMEWORK_VERSION_NAME", LAST_OTP_FRAMEWORK_VERSION)
HTP_rn.update_tokens("TITLE.OTP_FRAMEWORK_VERSION_NUMBER", LAST_OTP_FRAMEWORK_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.HOST_VERSION_NAME", LAST_HOST_VERSION)
HTP_rn.update_tokens("TITLE.HOST_VERSIONS_NAME", ', '.join(host_versions))
HTP_rn.update_tokens("TITLE.HOST_VERSION_NUMBER", HOST_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.MODEM_VERSION_NUMBER", LAST_MODEM_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.MODEM_VERSION_NAME", LAST_MODEM_VERSION_NAME)
HTP_rn.update_tokens("TITLE.MODEM_VERSIONS_NAME", ', '.join(modem_version_names))
HTP_rn.update_tokens("TITLE.EFS_VERSION_ANCHOR", EFS_VERSION_ANCHOR)
HTP_rn.update_tokens("TITLE.TEST_CONFIGURATIONS_TEXT", TEST_CONFIGURATIONS_TEXT)
HTP_rn.update_tokens("TITLE.TVIP_VERSION_NAME", TVIP_VERSION_NAME)
HTP_rn.update_tokens("TITLE.TVIP_VERSIONS_NAME", ', '.join(tvips))
HTP_rn.update_tokens("TITLE.TVIP_DIR_NAME", TVIP_SHAREPOINT)
HTP_rn.update_tokens("TITLE.TVIP_VERSION_NUMBER", TVIP_VERSION_NUMBER)
HTP_rn.update_tokens("TITLE.TVIP_FLASHING", TVIP_FLASHING)
HTP_rn.update_tokens("TITLE.REQUIREMENTS_LINK", REQUIREMENTS_LINK)
HTP_rn.update_tokens("TITLE.REQUIREMENTS_DESCRIPTION", REQUIREMENTS_DESCRIPTION)
HTP_rn.update_tokens("TITLE.REQUIREMENTS_VERSION", REQUIREMENTS_VERSION)
HTP_rn.update_tokens("TITLE.QUALCOM_BASE_CODE", QCOM_VERSION_BASE)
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
HTP_rn.update_tokens("TITLE.OTP_IMAGE_LOCATION", OTP_IMAGE_LOCATION)
HTP_rn.update_tokens("URL.OTP_RELEASE_AREA", OTP_RELEASE_AREA)
HTP_rn.update_tokens("TITLE.DOXYGEN_LABEL", DOXYGEN_LABEL)
HTP_rn.update_tokens("TITLE.DOXYGEN_LINK", DOXYGEN_LINK)
HTP_rn.update_tokens("TITLE.TVIP_ICD_RH850_LABEL", TVIP_ICD_RH850_LABEL)
HTP_rn.update_tokens("TITLE.TVIP_ICD_RH850_LINK", TVIP_ICD_RH850_LINK)
HTP_rn.update_tokens("TITLE.OTP_ARCH_LINK", OTP_ARCH_LINK)
HTP_rn.update_tokens("TITLE.OTP_ARCH_DESCRIPTION", OTP_ARCH_DESCRIPTION)
HTP_rn.update_tokens("TITLE.OTP_ARCH_VER", OTP_ARCH_VER)
HTP_rn.update_tokens("TITLE.SECOND_REPO_SYNC" , SECOND_REPO_SYNC)
HTP_rn.update_tokens("TITLE.SECOND_MAKE" , SECOND_MAKE)
HTP_rn.update_tokens("TITLE.SHELL_COMMAND", SHELL_COMMAND)
HTP_rn.update_tokens("TITLE.OSS_PACKAGE_LINK", OSS_PACKAGE_LINK)
HTP_rn.update_tokens("TITLE.BUILD_CONFIG", VUC_BUILD_CONFIG)
HTP_rn.update_tokens("TITLE.VARIANT", variant)
HTP_rn.update_tokens("TITLE.DEFECTS_DISCLAIMER", DEFECTS_DISCLAIMER)
HTP_rn.update_tokens("TITLE.API_HAL_VERSION_CODE", API_HAL_VERSION_CODE)
HTP_rn.update_tokens("TITLE.API_FW_VERSION_CODE", API_FW_VERSION_CODE)
HTP_rn.update_tokens("URL.PUBLIC_INTERFACES_CHANGE", PUBLIC_INTERFACES_CHANGE)
HTP_rn.update_tokens("TITLE.OTP_NAME", OTP_NAME)
HTP_rn.update_tokens("TITLE.OTP_REPO_NAME", OTP_REPO_NAME)
HTP_rn.update_tokens("TITLE.INSERT_TBD", TBD_SECTIONS)
HTP_rn.update_tokens("TITLE.TESTING_NAD", UNSUPPORTED_SECTIONS)
HTP_rn.update_tokens("TITLE.TESTING_TVIP", UNSUPPORTED_SECTIONS)
HTP_rn.update_tokens("TITLE.OTP_RELEASE_ID", OTP_NAME)
HTP_rn.update_tokens("TITLE.OTP_TOOLCHAIN_VERSION", OTP_TOOLCHAIN_VERSION_NAME)
HTP_rn.update_tokens("TITLE.LINUX_KERNEL_VERSION", LINUX_KERNEL_VERSION)
HTP_rn.update_tokens("TITLE.MODEM_CONFIGURATION_MANAGER", MODEM_CONFIGURATION_MANAGER)
HTP_rn.update_tokens("TITLE.PDP_PROFILES", PDP_PROFILES)
HTP_rn.update_tokens("TITLE.TVIP_BAN_TEXT", TVIP_BAN_TEXT)
HTP_rn.update_tokens("TITLE.TVIP_BANNER", TVIP_BANNER)
HTP_rn.update_tokens("TABLE.UNSUPPORTED_FUNCIONALITY_ROWS", UNSUPPORTED_FUNCTIONALITIES_ROWS)
HTP_rn.update_tokens("TABLE.SYSTEM_LIMITATIONS_ROWS", SYSTEM_LIMITATION_ROWS)
HTP_rn.update_tokens("TABLE.INTEGRATION_OBSERVATIONS_ROWS", INTEGRATION_OBSERVATIONS_ROWS)
HTP_rn.update_tokens("TABLE.CM_TOOLS_VERSION_TABLE", CM_TOOLS_VERSION_TABLE)
HTP_rn.update_tokens("TABLE.UT_TOOLS_VERSION_TABLE", UT_TOOLS_VERSION_TABLE)
HTP_rn.update_tokens("TEXT.UBUNTU_VERSION", UBUNTU_VERSION)
HTP_rn.update_tokens("URL.PD_PLATFORM_CHANGES", PD_PLATFORM_CHANGES)
HTP_rn.update_tokens("URL.QPST_LINK", QPST_LINK)
HTP_rn.update_tokens("URL.QDART_QRCT", QDART_QRCT_LINK)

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


util.header2('Section 6.1: Build Info')
HTP_rn.remove_framework_build_text()

util.header('Section 9: Changes to product configuration')

#Creating "indexes"
included_subtask_ids = [ x.get_display() for x in all_included_subtasks ]
included_story_ids = [ x.get_display() for x in all_included_stories ]
included_enablerstory_ids = [ x.get_display() for x in all_included_enablerstories ]
included_defect_ids = [ x.get_display() for x in all_included_defects ]

util.header2('Section 9.4: Sub-tasks Implemented in This Release. Just for log and debug purposes')
all_included_subtasks = sorted(all_included_subtasks, key=lambda change: sort_free_string_c(change))
for key, group in groupby(all_included_subtasks, key=lambda change: sort_free_string_c(change)):
    for task in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        task_id = task.get_display()
        task_head = task.get_summary()
        task_status = task.get_status()
        task_baseline = ','.join(sorted(task.get_free_string_c(),reverse=True))
        task_review_link = task.get_review_link() if task.get_review_link() else util.VOID

        if task_status.lower() != 'rejected':
            task_text = "{id}: \"{head}\"; {status}; {review}; {baseline}".format(id=task_id,
                head=task_head, status=task_status, review=task_review_link,
                baseline=task_baseline)
            util.debug(task_text)
        else:
            util.debug("{} ommited becasue of {}".format(task_id, task_status))

util.header2('Section 9.3: Stories Implemented in This Release. Just for log and debug purposes.')
all_included_stories = sorted(all_included_stories, key=lambda change: sort_free_string_c(change))
for key, group in groupby(all_included_stories, key=lambda change: sort_free_string_c(change)):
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

        if story_status.lower() != 'rejected':
            story_text = "{id}: \"{head}\"; {status}; {review}; {baseline}".format(id=story_id,
                head=story_head, status=story_status, review=story_review_link,
                baseline=story_baseline)
            util.debug(story_text)
        else:
            util.debug("{} ommited because of {}".format(story_id, story_status))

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

        util.debug("Processing defect review_link: {}".format(defect_ftr_str))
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
        cr_ftr_str = epic.get_review_link()
        if not cr_ftr_str:
            cr_ftr_str = util.VOID

        #Epic may not be implemented directly, look for the task/story used
        if '+' in epic_baseline:
            util.debug("{} not implemented directly. Looking for descendents".format(epic_id))
            epic_id, epic_baseline, cr_ftr_str = get_descendants(epic, jira_querier, epic_id, epic_baseline, cr_ftr_str, included_subtask_ids, all_included_subtasks, included_story_ids, included_enablerstory_ids, all_included_stories, all_included_enablerstories, included_defect_ids, all_included_defects)
            if epic_id != epic.get_display():
                #Sorting new baselines
                epic_baseline = ','.join(sorted(epic_baseline.split(', '),reverse=True))
                util.debug("New baselines: {}".format(epic_baseline))
        #End Epic may not be implemented directly

        util.debug("Processing cr_ftr_str: " + cr_ftr_str)
        epic_review = parse_ticket_reviews(cr_ftr_str)

        epic_review = '&lt;void&gt;' if epic_review == util.VOID else epic_review

        if epic.get_status().lower() != 'rejected':
            if epic.get_status().lower() in epic_working_state:
                row_color = 'yellow'
            elif epic.get_status().lower() not in epic_closed_state:
                row_color = 'red'
            else:
                row_color = None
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

util.header2('Section 12: Customer Epic/Defect Status')

util.header3('Section 12.1: Resolved Customer Epic/Defect')
new_solved_customer_ticket = []
for customer in solved_customer_ticket:
    customer.determine_customer(jira_project)
    util.debug(customer.get_display() + " " + customer.get_customer())
    new_solved_customer_ticket.append(customer)
solved_customer_ticket = sorted(new_solved_customer_ticket, key=lambda jira_ticket: jira_ticket.get_customer())
#util.debug("After sorting...")
#for customer in solved_customer_ticket:
#    util.debug("Sorted: " +customer.get_display() + " " + customer.get_customer())
for key, group in groupby(solved_customer_ticket, key=lambda jira_ticket: jira_ticket.get_customer()):
    length = 0

    for epic in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
        epic_id = epic.get_display()
        epic_summary = epic.get_summary() #+ new_line
        epic_status = epic.get_status()
        epic_severity = str(epic.get_severity())
        cr_later_related = "" #epic.get_later_related_srt()
        solved_row = HTP_rn.get_solved_customer_txt(epic_id, epic_summary, epic_status, epic_severity, cr_later_related)
        HTP_rn.insert_text(solved_row, section_12_1)
        length += 1

    if length:
        division = '{} [{}]'.format(key, length)
        HTP_rn.insert_text(HTP_rn.get_division(section_12_1,division), section_12_1)

util.header3('Section 12.2: Ongoing Customer CR/Defect')
new_ongoing_customer_problem = []
for customer in ongoing_customer_problem:
    customer.determine_customer(jira_project)
    util.debug(customer.get_display() + " " + customer.get_customer())
    new_ongoing_customer_problem.append(customer)
ongoing_customer_problem = sorted(new_ongoing_customer_problem, key=lambda jira_ticket: jira_ticket.get_customer())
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
new_all_customer_problem = []
for customer in all_customer_problem:
    customer.determine_customer(jira_project)
    new_all_customer_problem.append(customer)
all_customer_problem = sorted(new_all_customer_problem, key=lambda jira_ticket: jira_ticket.get_customer())
#util.debug("After sorting...")
#for customer in all_customer_problem:
#    util.debug("Sorted: " +customer.get_display() + " " + customer.get_customer())
for key, group in groupby(all_customer_problem, key=lambda jira_ticket: jira_ticket.get_customer()):
    length = 0
    for epic in sorted(group, key=lambda jira_ticket: jira_ticket.get_status()):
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

#APP Metrics
otp_filesystem_title = confluence_filesystemsize_title.format(release = otp_release_id)
util.debug('Looking for page: {}'.format(otp_filesystem_title))
page_id = get_page_id(title=otp_filesystem_title)
if page_id:
    otp_filesystemsize_href = confluence_pageid_href.format(base = CONFLUENCE_URL, pageid = page_id)
    FILESYSTEMSIZELINK = gen_anchord(otp_filesystemsize_href, otp_filesystem_title.replace('+',' '))
else:
    FILESYSTEMSIZELINK = '{} not found'.format(otp_filesystem_title)
    util.debug('No metrics page found for {}'.format(otp_filesystem_title))

HTP_rn.update_tokens("TITLE.FILESYSTEMSIZELINK", FILESYSTEMSIZELINK)

util.header2('Section 15: Workarounds')
if not is_fermi:
    util.debug('Not a FERMI line, leaving workarounds')
    HTP_rn.remove_workarounds_dash()
else:
    util.debug('Removing workarounds...')
    HTP_rn.remove_workarounds_text()

util.header2('Section 16.3: Middleware Documentation')
HTP_rn.remove_middleware_docu_text()

if (otp_release_id == 'otp-2.y'):
    HTP_rn.remove_customer_section()

if platform == "BELL" or platform == "WATSON":
    HTP_rn.remove_upgrade_modem_sw_section()
    # Check for HAL and Framework versions
    if OTP_FRAMEWORK_VERSION != "-" and OTP_HAL_VERSION != "-":
        HTP_rn.remove_sw_high_comp_text()
        HTP_rn.remove_tp_high_baselines_text()
    else:
        # Remove all HAL and Framework sections when
        # no versions available
        HTP_rn.remove_tp_bell_baselines_text()
        HTP_rn.remove_sw_bell_comp_text()

if OTP_TOOLCHAIN_VERSION == "-":
    HTP_rn.remove_toolchain_version_text()

if LINUX_KERNEL_VERSION == "-":
    HTP_rn.remove_linux_kernel_version_text()

if otp_release_id == 'otp-1.y':
    HTP_rn.remove_hw_measurements_text()
    HTP_rn.remove_sw_bell_comp_text()
    HTP_rn.remove_tp_bell_baselines_text()

util.header("SAVING DOCUMENT")
timestamp = str(int(time()))
baseline_dir = os.path.join(docdir, release_id, rel_baseline)
baseline_dir = sanitizePath(baseline_dir)
save_to = os.path.join(baseline_dir, r"{0}_{1}.mht".format(rel_baseline, timestamp))

if not os.path.exists(baseline_dir):
    print("Creating directory {0}".format(baseline_dir))
    os.mkdir(baseline_dir)

HTP_rn.save_template(save_to)
