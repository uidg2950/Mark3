#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     rn_generator.py
# *
# *   Description:  This python file generates a single web page excel table
# *                 with the changes in synergy baselines compared
# *
# *   Revision History:
# *
# *****************************************************************************
import sys
import urllib

from cmlib.kw.query import KlocworkQuery
from cmlib.metrics.kpi import kpi_sccd
from cmlib.documents.release_notes import rn_doc
from cmlib.synergy.cli_query_parser import *
from cmlib.synergy.cli_session import *
from cmlib.util import util
from cmlib.util.rn_utils import no_merge
from cmlib.util.rn_utils import parse_build_configuration
from config.documents.release_notes.components import plus_components



# Prepare environment
try:
    buidir = os.environ['BUIDIR']
    scrdir = os.environ['SCRDIR']
    docdir = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


# Command-Line arguments
db_id = sys.argv[1]             # e.g.: TP_Dpk
synergy_host = sys.argv[2]      # e.g.: dpkw091x.dp.us.conti.de
synergy_db = sys.argv[3]        # e.g.: /appl/ccm/db/TP_Dpk
release_id = sys.argv[4]        # e.g.: ETP_Plus/Base
platform = sys.argv[5]          # e.g.: 'Entry Plus'
target_baseline = sys.argv[6]   # e.g.: ETP_PLUS_V02.09.00
oldest_baseline = sys.argv[7] if len(sys.argv) > 7 else None  # ETP_PLUS_V02.08.02


rel_doc_link_root = r'https://cws3.conti.de/content/11000788/Project%20Documents/Releases/Public/'
insertion_point_section_2 = "<!-- CM_INSERT_POINT_SECTION_2 -->"

# Sanitize inputs
synergy_host = sanitize.sanitizeString(synergy_host)
target_baseline = sanitize.sanitizeString(target_baseline)

if oldest_baseline or oldest_baseline != '':
    oldest_baseline = sanitize.sanitizeString(oldest_baseline)
else:
    oldest_baseline = None

# Start a synergy session if none is available, only one is necessary
with cli_session(synergy_host, synergy_db, db_id) as query_session:
    query_session.start()
    temp_parser = cli_query_parser(query_session)
    target_baseline = "{0}#{1}".format(db_id, target_baseline) if "#" not in target_baseline else target_baseline

    if oldest_baseline:
        oldest_baseline = "{0}#{1}".format(db_id, oldest_baseline) if "#" not in oldest_baseline else oldest_baseline

    util.header("Getting Release")
    release = sanitize.sanitizeString(temp_parser.get_bl_release(target_baseline))
    print("Release ID: {0}".format(release))

    util.header("Getting composing baselines")
    composing_baselines = temp_parser.get_composing_delta_baselines(release, target_baseline, oldest_baseline)

    module_list = []
    delta_baselines = []
    target_baselines = []
    full_oldest_bl_names = []
    full_target_bl_names = []

    print()
    for element in composing_baselines:
        module_name = (element[0].split("/"))[0]
        # This is a workaround for the module name on TP_Dpk DB
        if module_name == "Vehicle_Micro" or module_name == "Tvip_Vuc" or module_name == 'Tvip_Tools':
            module_name = "Tvip"

        if module_name not in module_list:
            print("Adding {0} module".format(module_name))
            module_list.append(module_name)
        else:
            print("Skipping {0} module".format(module_name))

    for element in composing_baselines:
        print("Element:\t", element)

    for composing_release in composing_baselines:
        target_baselines.append(composing_release[2])
        if "#" not in composing_release[1]:
            full_oldest_bl_name = "{0}#{1}".format(db_id, composing_release[1])
        else:
            full_oldest_bl_name = composing_release[1]

        if "#" not in composing_release[2]:
            full_target_bl_name = "{0}#{1}".format(db_id, composing_release[2])
        else:
            full_target_bl_name = composing_release[2]

        full_oldest_bl_names.append(full_oldest_bl_name)
        full_target_bl_names.append(full_target_bl_name)
        delta_baselines.append(cli_query_parser(query_session, full_target_bl_name, composing_release[0]))

    rel_tasks = []
    rel_bl_hist = []
    rel_ftrs = []
    rel_changes = []
    rel_mixchanges = []
    rel_bl_hist_by_component = []
    rel_pr_solved = []

    util.header("get remaining PRs ")
    # TODO: add both ETP and ETP_PLUS, to a list
    remaining = delta_baselines[0].get_remaining_pr(platform, module_list)
    for rem in remaining:
        print(rem)

    # Get problems solved
    util.header("get problems solved")
    solved = []
    for delta_baseline in delta_baselines:
        solved_per_baseline = delta_baseline.get_pr_solved_info(platform, module_list)
        solved.extend(solved_per_baseline)
        for pr_info in solved_per_baseline:
            rel_pr_solved.append(pr_info)
            print(pr_info)

    for i in range(len(delta_baselines)):
        util.header("Get delta task")
        tasks = delta_baselines[i].get_delta_tasks(full_oldest_bl_names[i], True)
        util.header("get baseline names")
        bl_hist = delta_baselines[i].get_delta_baselines_history(full_oldest_bl_names[i])  # get baseline names
        util.header("get delta changes")
        changes = delta_baselines[i].get_delta_changes(full_oldest_bl_names[i])  # get delta CRs
        util.header("get FTRs")
        ftrs = delta_baselines[i].get_ftrs_from_cr_list(changes)  # get ftrs

        util.header("Add ftrs and tasks to each CR")
        for j in range(len(changes)):
            changes[j].set_ftr_from_list(ftrs)
            changes[j].set_task_from_list(tasks)

        # Add each CR to the matching baseline
        for baseline in filter(no_merge, bl_hist):
            print(baseline)
            baseline.set_cr_from_list(changes)
            print()

        # Add missing integration tasks that are not related to any CR
        util.header("get Integration tasks not related to any cr")
        for aTask in tasks:
            for possibleCR in aTask.get_cr():
                if possibleCR == "<void>":
                    first_time_bl = delta_baselines[i].get_task_first_use("{0}".format(aTask.get_display()))
                    for j in range(len(bl_hist)):
                        if bl_hist[j].get_name() == first_time_bl:
                            bl_hist[j].add_cr(synergy_change())
                            bl_hist[j].add_task(aTask)

        # Add baseline results to release
        rel_tasks += tasks
        rel_bl_hist += bl_hist
        rel_bl_hist_by_component.append(bl_hist)
        rel_ftrs += ftrs
        rel_changes += changes
    # end [for i in range(len(delta_baselines))]
# end with session [ Synergy part ]

util.header('Prepare KPI')
kpi_list = []

util.header2('sccd')
release_chop = release_id.split('/')[0].lower()
# For FERMI this will need to be adapted for MODEMAP and EXTAP matches
release_chop = release_chop[:3] if release_chop == 'tvip' else release_chop
server = util.klocwork_projects[release_chop]['server']
project = util.klocwork_projects[release_chop]['project']
if release_chop.lower() == 'etp_plus':
    nad_baseline = ""
    for bl in full_target_bl_names:
        if 'NAD_APP_FRAMEWORK' in bl:
            nad_baseline = bl
    build = nad_baseline.split("#")[-1]
else:
    build = target_baseline.split("#")[-1]

if build:
    kw_querier = KlocworkQuery(project, server, build)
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
                actual += len(report[0])
            comments += r"'{title}',".format(title=title)
            kpi_static = kpi_sccd(actual=actual, comments=comments)
    except urllib.error.HTTPError:
            util.warning("Something happened, please check the below queries")
            kpi_static = kpi_sccd(actual=-1, comments=comments)


    kpi_list.append(kpi_static)
else:
    util.warning('NO KPI information available for build: {build}'.format(build=target_baseline.split("#")[-1]))

#
#  section: Document
#
util.header("GENERATING DOCUMENT")

# Using local template
template_doc = os.path.join(r"cmlib/documents/etp_rn_template.mht")
rn_document = rn_doc(template_doc, target_baseline)
print("INFO Using template: {0}".format(rn_document.iFileTemplate))

# Update link to documentation
# Platform is now "Entry or Entry Plus" also High?
release_id = release_id.split('/')[0]
baseline = target_baseline.split("#")[-1]
rel_link = rel_doc_link_root + release_id.replace("_", " ") + "/" + baseline

print("UPDATE BUILD CONFIGURATION")
build_configuration = parse_build_configuration(release_id)
rn_document.update_build_configuration(build_configuration)

#
# Section 3: UPDATE_REL_LINK
#
util.header2('Section 3')
rn_document.update_rel_link(baseline, rel_link, "<!-- CM_INSERT_POINT_SECTION_3 -->")

#
# Section 2: Plus components
#
if release_chop.lower() == 'etp_plus':
    util.header2('Section 2: Plus components')
    for component in reversed(sorted(plus_components.keys())):
        temp_row = rn_document.get_component_txt(component)
        rn_document.insert_section_txt(temp_row, insertion_point_section_2)

#
# Update date across all document
#
rn_document.update_date()

util.header2('Section 9.1')
for i in range(len(delta_baselines)):
    tasks_names = []
    filtered_rel_bl_hist_by_component = filter(no_merge, rel_bl_hist_by_component[i])
    for published_baseline in filtered_rel_bl_hist_by_component:
        print(published_baseline)
        bl_date = published_baseline.get_date()
        bl_name = published_baseline.get_name()
        for cr in published_baseline.get_cr():
            cr_id = cr.get_db() + "#" + cr.get_number()
            cr_head = cr.get_head()
            ftrs = cr.get_ftr_str()

            # populate CRs
            if cr_id != "<void>#<void>":
                temp_row = rn_document.get_cr_txt(cr_id, cr_head, ftrs, bl_name)
                rn_document.insert_section_txt(temp_row, "<!-- CM_INSERT_POINT_SECTION_9_1 -->")

            # populate tasks
            for a_task in cr.get_task():
                task_db = a_task.get_db()
                task_number = a_task.get_number()
                tasks_names.append("{0}#{1}".format(task_db, task_number))

    #
    # Section 13: Tasks
    #
    if tasks_names:
        util.header2('Section 13')
        temp_section = rn_document.get_task_txt(tasks_names, full_target_bl_names[i])
        rn_document.insert_section_txt(temp_section, "<!-- CM_INSERT_POINT_SECTION_13 -->")

    #
    # Section 2: Identification: composing baselines
    #
    util.header2('Section 2: Identification')
    temp_row = rn_document.get_component_txt(target_baselines[i])
    rn_document.insert_section_txt(temp_row, insertion_point_section_2)


#
# Section 2: Add the release baseline component
#
util.header2('Section 2')
temp_row = rn_document.get_component_txt(target_baseline)
rn_document.insert_section_txt(temp_row, insertion_point_section_2)

#
# Section: 9.2
#
util.header2('Section 9.2')
if rel_pr_solved:
    # for one_rel_pr_solved in rel_pr_solved:
    for one_rel_pr_solved in sorted(rel_pr_solved, key=lambda synergy_obj: synergy_obj.get_display()):
        db_id = one_rel_pr_solved.get_db()
        number = one_rel_pr_solved.get_number()
        head = one_rel_pr_solved.get_head()
        temp_row = rn_document.get_solved_pr_txt(db_id + "#" + number, head, " ")
        rn_document.insert_section_txt(temp_row, "<!-- CM_INSERT_POINT_SECTION_9_2 -->")
else:
    print("No solved PR available")

#
# Section 10: Add remaining PRs info
#
util.header2('Section 10')
# for open_pr in remaining:
for open_pr in sorted(remaining, key=lambda synergy_obj: synergy_obj.get_display()):
    Pr_id = open_pr.get_db() + "#" + open_pr.get_number()
    Pr_head = open_pr.get_head()
    Pr_status = open_pr.get_status()
    Pr_severity = open_pr.get_severity()
    Pr_module = open_pr.get_module()
    temp_row = rn_document.get_remaining_pr_txt(Pr_id, Pr_head, Pr_status, Pr_severity, Pr_module)
    rn_document.insert_section_txt(temp_row, "<!-- CM_INSERT_POINT_SECTION_10 -->")

#
# Section 11: Key Performance Indicators [kpi]
#
util.header2('Section 11')
rn_document.update_kpi(kpi_list)

#
# Print summarized information
#
util.header2("CHANGES")
for change in rel_changes:
    change.print_change_single()

util.header2("FTR")
for ftr in rel_ftrs:
    ftr.print_ftr_single()

util.header2("TASKS")
for task in rel_tasks:
    task.print_task_single()

util.header2("DELTA PUBLISHED BASELINES")
for published_baseline in filter(no_merge, rel_bl_hist):
    published_baseline.print_baseline_single()
    for cr in published_baseline.get_cr():
        cr.print_change_single()
        for ftr in cr.get_ftr():
            ftr.print_ftr_single()
        for task in cr.get_task():
            task.print_task_single()
    print()

util.header2("Solved PRs:")
if rel_pr_solved:
    # for one_rel_pr_solved in rel_pr_solved:
    for one_rel_pr_solved in sorted(rel_pr_solved, key=lambda synergy_obj: synergy_obj.get_display()):
        print(one_rel_pr_solved.get_db() + "#" + one_rel_pr_solved.get_number() + " " + one_rel_pr_solved.get_head())
else:
    print("No PRs solved available")


util.header2("Remaining PRs:")
if remaining:
    for open_pr in remaining:
        print(open_pr)
else:
    print("No PR(s) remaining")  # ha!

util.header("SAVING DOCUMENT")
timestamp = str(int(time.time()))
baseline = target_baseline.split("#")[-1]
baseline_dir = os.path.join(docdir, release_id, baseline)
baseline_dir = sanitize.sanitizePath(baseline_dir)
save_to = os.path.join(baseline_dir, r"{0}_{1}_RN.mht".format(baseline, timestamp))

# TODO replace above code by inheriting from BuildDocument class
if not os.path.exists(baseline_dir):
    print("Creating directory {0}".format(baseline_dir))
    os.mkdir(baseline_dir)

rn_document.save_template(save_to)
