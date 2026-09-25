#!/usr/bin/python
# *****************************************************************************
# *
# * (c) 2017-2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: jenkins_trigger_promote_to_stable.py
# *
# * Description: The purpose of this script is to evaluate if a baseline
# *              mets (daily builds).
# *              The conditions to be analized:
# *              1) Smoke tests rate different Domains/Variants
# *              2) Sanity tests rate different Domains/Variants
# *              3) Amount of S-Showstopper and A-Severe Severity existing
# *              4) Report of PRs/CRs from Failed TCs
# *****************************************************************************
import os
import shutil
import sys
from datetime import datetime

from cmlib.jenkins.job_config import JenkinsJobConfig
from cmlib.util import util
from cmlib.util import git
from cmlib.util.manifest import Repository
from cmlib.util.util import execute_cmd
from cmlib.jenkins.util import get_test_rate
from cmlib.jira.query import Query
from cmlib.jenkins.query import JenkinsAPI

from cmlib.jira.structures import jira_ticket
from cmlib.jira.util import readTicket

try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")

# Command line arguments
release = sys.argv[1]           # Ex: otp-mdm9x28-2.y, tvip

# Wrapper Pipeline will provide this value.
wrapper_baseline = sys.argv[2] if len(sys.argv) > 2 else 'null'
# Ex: otp-mdm9x28-2.y_JENKINS_wxyz

force_promote = True
force_reason = "Create otp-mdm9x28-2.39.3.1"

# Lists of Releases & Variants
valid_releases = ['otp-mdm9x28-2.y', 'Tvip']
sw_variant = {'otp-mdm9x28-2.y' : "BELL", 'Tvip' : "TVIP"}

# CAS_TARGET_HW
cas_target_hw = (release.split('-')[1])
base_version = (release.split('-')[-1])
# Testing Job Names
job_names = {
    'otp-mdm9x28-2.y': [
        ('APP', 'HTP-APP-MDM9X28-2Y-TEST'),
        ('NAD', 'HTP-NAD-MDM9X28-2Y-TEST'),
        ('NADIF', 'HTP-NADIF-MDM9X28-2Y-TEST')
        ],
    'Tvip'          : [
        ('TVIP', 'TVIP-VUC-RH850-TEST')
        ]
}

# TCs exceptions
# NOTE: Exceptions should be added in lower case
exception_app = ['tc1463494713']
exception_nad_lte = ['tc46143']
exception_nad_wcdma = ['tc43208']
exception_nadif_smkln = []
exception_nadif_sntln = []

# Map of Exceptions
exception_domain = {
    # This exception is on Testing side
    'APP': {'Sanity': exception_app},
    'NAD': {'Sanity LTE': exception_nad_lte, 'Sanity WCDMA' : exception_nad_wcdma},
    'NADIF': {'Smoke Live_Network': exception_nadif_smkln, \
              'Sanity Live_Network': exception_nadif_sntln},
}

# Allowed A-Severe & S-Showstopper
# Based on A-Severe count allowed on 20/05/2019
# Change from:
# http://buic-confluence.conti.de:8090/display/TP/2019-05-17+Promote+to+stable+A-Sev+Meeting+notes
ALLOWED_SA = {'otp-mdm9x28-2.y' : 135, 'Tvip' : 6}
# For further information:
# http://buic-confluence:8090/display/TP/%5BEpic5%5DSys+Stability+vs+Release+Line+-+Int+Integration%3A+Build+Framework+improvements+-+Stability+vs+Release+Line
# S-Showstopper MUST BE 0.
ALLOWED_SS = 0

# Map of expected rates
test_rate_expected = {
    'otp-mdm9x28-2.y': {
        'APP': {'Smoke': 100, 'Sanity': 95},
        'NAD': {'Smoke': 100, 'Sanity LTE': 100, 'Sanity WCDMA': 100},
        'NADIF': {'Smoke Live_Network': 100, 'Sanity Live_Network': 95},
        },
    'Tvip'           : {
        'TVIP': {'Smoke': 100, 'Sanity': 100, 'Integration': 100, \
                 'Regression': 100},
        }
}

test_reports_pattern = "/u01/app/jenkins/documents/{release}/{baseline}/test_reports_{domain}/{variant}/TP_BELL_{domain}_{subvariant}"
# Global List for Map: Rates, TTCs, PTCs, Variants & Types
rates = []

#############################################################################################
####################################     FUNCTIONS     ######################################

def recal_pass_rate(domain, variant, subvariant, count_of_exceptions):
    '''
    Re-calculate the rate value based on the exceptions found in
    exception_analyzer.
    :return:
    '''
    # local_subvariant will be used to avoid modify global subvariant variable
    if variant != subvariant:
        local_subvariant = str(subvariant.replace("_", " ", 1))
        local_subvariant = local_subvariant.split(" ")[1]
        var_key = 'variant'
    else:
        local_subvariant = subvariant
        var_key = 'type'

    for item in rates:
        if str(domain) == item['domain'] and str(local_subvariant) == item[var_key]:
            recal_ptc = item['ptc']
            recal_ptc += count_of_exceptions
            n_rate = int(recal_ptc / item['ttc'] * 100)
            item['rate'] = n_rate
            util.warning("{} {} rate was recalculated".format(domain, local_subvariant))

def exception_analyzer(domain, variant, subvariant):
    '''
    Analyze if there are existing exceptions in each domain.
    :return: count of exceptions
    '''
    # To avoid modify global subvariant variable
    local_subvariant = subvariant
    if variant != local_subvariant:
        local_subvariant = str(local_subvariant.replace("_", " ", 1))

    if domain in exception_domain and local_subvariant in exception_domain[domain]:
        e_list = exception_domain[domain][local_subvariant]
        exception_found = []
        for e_tcs in e_list:
            exception_found += [s for s in tcs if e_tcs in s.lower()]
            if len(exception_found) == 0:
                util.debug("NO EXCEPTION(S) FOUND FOR {} {}".format(domain, local_subvariant))
            else:
                util.warning("EXCEPTION(S) FOUND FOR {} {}: TCs {}".format(domain, \
                             local_subvariant, e_tcs))
        # return total of exceptions

        return len(exception_found)

def counter_eprs_sa(test_case, domain, variant, subvariant, tticket):
    '''
    Count of A-Severe Tickets, taking into account exceptions
    If the existing PRs is part of exceptions return will be 0 for the addition.
    If the existing PR isn't part of exceptions return will be 1 for the addition.
    :return: 1 or 0
    '''
    # To avoid modify global subvariant variable
    local_subvariant = subvariant
    if variant != local_subvariant:
        local_subvariant = str(local_subvariant.replace("_", " ", 1))

    # Domain Verification
    try:
        exception_domain[domain][local_subvariant]
    except KeyError:
        util.warning("No exceptions found in {}".format(domain))
        return 0

    if test_case not in exception_domain[domain][local_subvariant]:
        if tticket.get_severity() == "A-Severe":
            return 1
        else:
            return 0
    else:
        util.warning("The Ticket {} has an exception".format(tticket.get_display()))
        return 0

#############################################################################################
######################################     START     ########################################
if release not in valid_releases:
    raise BaseException("ERROR: release {release} not valid!".format(release=release))

if wrapper_baseline == 'null':
    # Stand Alone Execution
    util.header("No Daily Build ID provided, Looking for the latest Daily Build available...")
    util.header2("Getting manifest information for the {} development line".format(release))
    project = release.split("-")[0]
    manifest_folder = 'manifest'
    manifest_name = 'p1/project/{0}/{1}'.format(project, manifest_folder)
    myrepo = Repository(manifest_folder, manifest_name)
    myrepo.download_manifest()
    util.header2('Get all branches')
    remote_branches = git.get_branches(myrepo.git_dir, remote=True)
    chopped_release = release.split('.y')[0]
    release_branches = []

    daily_branch = [item for item in remote_branches if item[2] == \
                   'origin/{}_daily'.format(release)]
    daily_branch = list(daily_branch[0])
    daily_branch = daily_branch[2].replace('origin/', '')

    util.header2("checkout for {}".format(daily_branch))
    git.git_checkout(myrepo.git_dir, daily_branch)

    util.header2("Latest ID from {}".format(daily_branch))
    latest_daily_id = git.git_subject(myrepo.git_dir)
    latest_daily_id = str(latest_daily_id.split(' ')[0])
    # This is the value used in the next stages (TESTING RESULTS, EVALUATING RATES, etc)
    baseline = latest_daily_id
    util.debug("Latest Daily Build: {}".format(latest_daily_id))

else:
    # Value passed through the Wrapper Pipeline
    baseline = wrapper_baseline
    util.debug("Daily Build from Wrapper: {}".format(wrapper_baseline))


# Promotion Report:
verdicts = []
timestamp = (datetime.now().strftime('%H_%M_%S'))
promotion_report = ("%s_report_%s.txt" % (baseline, timestamp))

#############################################################################################
#################################     TESTING RESULTS     ###################################

util.header('Getting Jenkins Jobs Information from {}'.format(baseline))

jenkins_query = JenkinsAPI()

for domain, job_name in job_names[release]:
    util.header2(job_name)
    job_config = JenkinsJobConfig(job_name, jenkins_query)
    buildNumber = job_config.get_baseline_build_number(baseline=baseline)
    if int(buildNumber) < 1:
        util.warning("baseline {} for {} was not executed correctly!".format(baseline, \
                     job_name), error=True)
    else:
        util.header3("Baseline {} for {} found at build: {}".format(baseline, \
                     job_name, str(buildNumber)))
        build_log = job_config.get_console(buildNumber)
        test = list(test_rate_expected[release][domain].keys())
        for type_variant in test:
            if len(type_variant.split()) == 2:
                atype, variant = type_variant.split()
            else:
                atype = type_variant
                variant = ""
            rate, ttc, ptc = get_test_rate(build_log, release, baseline, domain, atype, variant)
            if not rate:
                rate = -1
            util.header2("Rate for {} {} {}: {}".format(domain, atype, variant, rate))
            myrate = {}
            myrate['domain'] = domain
            myrate['type'] = atype
            myrate['variant'] = variant
            myrate['rate'] = int(rate)
            myrate['ttc'] = int(ttc)
            myrate['ptc'] = int(ptc)
            rates.append(myrate)

#############################################################################################
##################################   COVERAGE   #############################################
util.header("Verifying Coverage")
OMISSIONS = 0

# For tracking domains
coverage = []
missing = []

for drates in rates:
    ddomain = drates['domain']
    if (ddomain not in coverage):
        coverage.append(ddomain)

required = list(test_rate_expected[release].keys())

print("Testing Executed for: {}".format(str(coverage)[1:-1]))

for item in required:
    if item not in coverage:
        util.warning("{} testing not executed or not obtained!!".format(item),error=True)
        missing.append(item)
        OMISSIONS += 1

verdicts.append(("OMISSION",OMISSIONS))
#############################################################################################
##############################   SHOWSTOPPERS & A-SEVERE   ##################################
util.header("Checking there are no Showstoppers or A-Severe for {}".format(baseline))

jira_querier = Query()

defect_type = ['S-Showstopper','A-Severe']

for defect in defect_type:
    # Loop for Defect verifications
    util.header2("Getting {} created/still open for {}".format(defect,release))
    exec("%s = %s" % ((defect.split('-')[1].lower()),"jira_querier.get_severity_all(severity='{}',release='{}')".format(defect,release)))

# Variables for Evaluation
SS_DEF_VERDICT = len(eval(defect_type[0].split('-')[1].lower()))
SA_DEF_VERDICT = len(eval(defect_type[1].split('-')[1].lower()))

verdicts.append(("S-SHOWSTOPPER", SS_DEF_VERDICT))
verdicts.append(("A-SEVERE", SA_DEF_VERDICT))
#############################################################################################
##############################   CHECKING CRs/PRs   #########################################
util.header("Checking PRs/CRs for {}".format(baseline))
filename = 'failed_test_cases.txt'
core_dump_file = 'core_dumps.7z'
required = sorted(required)
coverage = sorted(coverage)

# Variables for Evaluation
TOTAL_NPRS = 0              # Total Count of NEW PRs for Final Decision
TOTAL_EPRS = 0              # Total Count of EXISTING PRs for Final Decision
TOTAL_EPRS_AS = 0           # Total Count of EXISTING PRs with Severity A-Severe
CORE_DUMP_VERDITC = 0       # CORE DUMP FOUND FLAG
REPORT_NOT_FOUND = []       # Reports not found due to errors

#Getting list of TCs failed (with and without PRs Assigned)
for domain in coverage:
    test_rate_variant = list(test_rate_expected[release][domain].keys())
    for variant in test_rate_variant:
        util.header2("Existing PRs from {} {}".format(domain,variant))
        subvariant = variant.replace(" ", "_")
        variant = variant.split(" ")[0]
        docs_dir = test_reports_pattern.format(release=release, baseline=baseline, domain=domain, variant=variant, subvariant=subvariant)
        if os.path.exists(docs_dir):
            report_dir = sorted(os.listdir(docs_dir), reverse=True)
            report_dir = "{}/{}".format(docs_dir,report_dir[0])
            failed_file = report_dir+"/"+filename
            print(failed_file)
            if os.path.isfile(failed_file):
                infile = open(failed_file,'rt')
                content = infile.read()
                content = content.split('\n\n')
                tcs = [s for s in content if "[TC" in s.upper()]
                new_prs=[s for s in tcs if "PR not found" in s]
                exist_prs=[s for s in tcs if "PR not found" not in s]
                TOTAL_NPRS += len(new_prs)
                TOTAL_EPRS += len(exist_prs)
                util.header2("Existing PRs")
                for teprs in exist_prs:
                    teprs = teprs.split(" ")[0].strip("[]")
                    e_tickets = jira_querier.get_pr_by_affected_testcase(teprs, sw_variant[release])
                    for tticket in e_tickets:
                        print(tticket)
                        # Count of Total Existing PRs (A-Severe)
                        TOTAL_EPRS_AS += counter_eprs_sa(teprs.lower(), domain, variant, subvariant, tticket)

                util.header2("PRs to be Submitted")
                for n_tickets in new_prs:
                    n_tickets = n_tickets.split('\n')[0]
                    print(n_tickets)

                infile.close()
#############################################################################################
#################################   EXCEPTIONS   ############################################
                core_dump = report_dir+"/"+core_dump_file

                if os.path.isfile(core_dump):
                    util.warning("CORE DUMP DETECTED FOR {} {}".format(variant,subvariant))
                    CORE_DUMP_VERDITC += 1
                # Analyze exceptions
                count_of_exceptions = exception_analyzer(domain, variant, subvariant)

                # Re-calculation of rates
                if count_of_exceptions != None and count_of_exceptions != 0:
                    recal_pass_rate(domain, variant, subvariant, count_of_exceptions)
            else:
                print("No failed test cases registered")
        else:
            REPORT_NOT_FOUND.append(domain+" "+subvariant)
            util.warning("NO TEST REPORT FOUND DUE TO ERRORS")
if missing:
    for mssg in missing:
        util.warning("NO TEST REPORT FOUND DUE TO JOBS OMISSIONS FOR {}".format(mssg))

verdicts.append(("CORE DUMPS", CORE_DUMP_VERDITC))
verdicts.append(("REPORTS NOT FOUND", len(REPORT_NOT_FOUND)))
verdicts.append(("FAILED TCs WITH PRs A-SEVERE",TOTAL_EPRS_AS))
verdicts.append(("FAILED TCs WITHOUT PRs",TOTAL_NPRS))

# Writing report
prf = open(promotion_report,"w+")

prf.write("#############################################################################################\r\n")
prf.write("##############################   EVALUATING RATES   #########################################\r\n")
util.header("Evaluating rates")

## Variables for Evaluation
RATES_VERDICT = 0
passed = True
result = ""
below_results = []
result_template = "WARNING: Rate for {} {}: {}, expected: {}"
for arate in rates:
    rate = arate['rate']
    variant = arate['variant']
    mytype = arate['type']
    domain = arate['domain']
    test = "{} {}".format(mytype, variant) if variant else mytype
    minimum_rates = test_rate_expected[release][domain][test]
    if rate < minimum_rates:
        passed = False
        text = result_template.format(domain, test, rate, minimum_rates)
        print(text)
        prf.write("WARNING: {} {} = {} out of {}\r\n".format(domain, test, rate, minimum_rates))
        result = text if result == "" else "{}\n{}".format(result, text)
        below_results.append(str(domain+" "+test))

        # For Verdict
        RATES_VERDICT += 1
    else:
        util.debug("Rate for {} {}: {}".format(domain, test, rate))
        prf.write("{} {} = {}\r\n".format(domain, test, rate))


verdicts.append(("RATES BELOW",RATES_VERDICT))
prf.write("#############################################################################################\r\n")
prf.write("##################################   SUMMARY   ##############################################\r\n")
util.header("Analysis Summary")

util.debug("Rates values below of expected: {}".format(RATES_VERDICT))
util.debug("Omissions of Testing Jobs: {}".format(OMISSIONS))
util.debug("Core Dumps found: {}".format(CORE_DUMP_VERDITC))
util.debug("Total number of S-Showstopper Tickets: {}".format(SS_DEF_VERDICT))
util.debug("Total number of A-Severe Tickets: {}".format(SA_DEF_VERDICT))
util.debug("Total number of TCs Failed (with Ticket): {}".format(TOTAL_EPRS))
util.debug("Total number of TCs Failed (with A-Severe Ticket): {}".format(TOTAL_EPRS_AS))
util.debug("Total number of TCs Failed (PR to be Submitted): {}".format(TOTAL_NPRS))

for v in verdicts:
    prf.write("{} = {}\r\n".format(v[0],v[1]))

if len(REPORT_NOT_FOUND) > 0:
    util.warning("REPORTS NOT FOUND")
    for reports in REPORT_NOT_FOUND:
        print("********* {} Report".format(reports))

prf.write("#############################################################################################\r\n")
############################################### DECISION ###############################################
util.header("FINAL DECISION")

no_promote = "WON'T BE PROMOTED"
promote_msg = "WILL BE PROMOTED"

# Flag for exceeded amount of A-Severe Tickets.
SA_DEF_EXCEEDED = 1 if SA_DEF_VERDICT > ALLOWED_SA[release] else 0
SS_DEF_EXCEEDED = 1 if SS_DEF_VERDICT > ALLOWED_SS else 0
# Due PO request on Nov 23,2018.
TOTAL_NPRS_EXCEEDED = 1 if TOTAL_NPRS > 0 else 0
TOTAL_REPORTS_NOT_FOUND = len(REPORT_NOT_FOUND)

# Map of values
all_verdicts=[CORE_DUMP_VERDITC, OMISSIONS, RATES_VERDICT, SS_DEF_EXCEEDED, SA_DEF_EXCEEDED, TOTAL_NPRS_EXCEEDED, TOTAL_EPRS_AS,TOTAL_REPORTS_NOT_FOUND]
values=[CORE_DUMP_VERDITC, (str(missing)[1:-1]), (str(below_results)[1:-1]), SS_DEF_VERDICT, SA_DEF_VERDICT, TOTAL_NPRS,TOTAL_EPRS_AS, TOTAL_REPORTS_NOT_FOUND]
reasons={0: "# Core dump(s)detected:", 1: "# Testing jobs not executed:", 2: "Rate(s) below of expected:", 3: "# S-Showstoppers:", 4: "# A-Severe Tickets:", 5: "# TCs Failed (PR to be Submitted):",6: "# TCs Failed (with A-Severe Ticket)", 7: "# report(s) not found due to erros:"}
final_verdict = sum(all_verdicts)

properties_text = "false"

if final_verdict > 0 and not force_promote:
    util.header2("The {} build {}".format(baseline,no_promote))
    prf.write("DECISION: THE {} BUILD {}\r\n".format(baseline,no_promote))
    print("REASON(s):")
    for r in range(len(all_verdicts)):
        if all_verdicts[r] != 0:
            print("REASON: {} {}".format(reasons[r],values[r]))
            prf.write("REASON: {} {}\r\n".format(reasons[r],values[r]))
else:
    util.header2("The {} build {}".format(baseline,promote_msg))
    prf.write("DECISION: The {} build {}\r\n".format(baseline,promote_msg))
    if final_verdict <= 0:
        print("REASON: This build accomplished all the rules")
    elif force_reason:
        print("REASON: {}".format(force_reason))
    else:
        print("REASON: Promotion forced!")
    properties_text = "true"

# Closing & copying promotion's report
prf.close()

# Creating Paths
promote_report_dir = ("otp-{}-{}-promote/".format(cas_target_hw,base_version))
doc_path = os.path.sep.join([docdir, promote_report_dir])

# Checking path & Copying file
if not os.path.exists(doc_path):
    os.mkdir(doc_path)

shutil.copy2(promotion_report,doc_path)

# Promote env variables to a <job_name>.properties file to communicate among
# pipeline stages:  Use BASELINE_NAME and PUSH_RESULTS to indicate
# if analized daily will be promoted stable to stable branch
job_name = util.get_job_name()
properties_text  = 'PUSH_RESULTS={}\n'.format(properties_text)
properties_text += 'BASELINE_NAME={}\n'.format(baseline)
properties_text += 'REPORT_FILE={}{}\n'.format(doc_path,promotion_report)
properties_filename = '{}.properties'.format(job_name)
util.text_to_file(properties_filename, properties_text)

util.header("END OF EXECUTION")
