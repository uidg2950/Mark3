#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2014-2019 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     klocwork_report_issues.py
# *
# * Description:
# *
# *****************************************************************************
"""
import re
import sys
import os
import os.path
from collections import Counter

from cmlib.documents.klocwork import KlocworkDocument
from cmlib.documents.package_owner_report import exclude_uuid
from cmlib.gerrit.command import GerritCommand
from cmlib.gerrit.util import get_owners
from cmlib.kw.query import KlocworkQuery
from cmlib.kw.util import filter_open_issues, filter_new_issues, filter_klocwork_modules
from cmlib.util import util
from cmlib.notification.notify import ReportNotification
from cmlib.metrics.util import push_kpi_data

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def main():
    """

    :return:
    """

    # variable declaration
    server = sys.argv[1]         # e.g: zuasxxxx.zu.mx.conti.de:8098
    release_id = sys.argv[2]     # e.g: Tvip/1.0
    baseline = sys.argv[3]       # e.g: BOLERO_PLATFORM_V00.10.06_MERGE06" or CONTI-2.26.4.0
    project = sys.argv[4]        # e.g :ETP_Vehicle_Micro or Training_GDL
    job_base_name = sys.argv[5]  # e.g: TVIP_VUC_MICROSAR_CI
    base = sys.argv[6] if len(sys.argv) > 6 else None

    # parse command line arguments
    queries = list()
    release_id = release_id.split('/')[0]
    build = baseline.strip()  # remove trailing spaces
    klocwork_query = KlocworkQuery(project, server, build, base)
    total_open_issues = 0
    total_module_open_issues = 0
    gerrit_command = GerritCommand()
    total_open_issues_id_list = []
    total_module_issues_id_dic = {}
    total_module_issues_id_list = []
    workspace = os.getcwd()

    # Create the ser of queries to be executed
    queries.append(klocwork_query.get_query('C & C++', all_issues=True))
    queries.append(klocwork_query.get_query('Misra mandatory', all_issues=True))

    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')
    kw_document = KlocworkDocument(template_doc, server, baseline, release_id, project,
                                   klocwork_query.get_project_id())

    util.header("Current modules")
    modules = klocwork_query.current_modules()
    # Filter modules based on Telematics heuristics
    modules = list(filter(filter_klocwork_modules, modules))

    util.header2('Get project id')
    klocwork_project = klocwork_query.get_project_id()

    # ALL
    util.header("ALL")
    global_reports = []  # collection of collections :)

    for category_queries in queries:
        inner_report = list()
        title = category_queries[0]
        inner_report.append(title)
        for query in category_queries[1:]:
            all_issues = klocwork_query.search(query=query)
            inner_report.append(all_issues)
        global_reports.append(inner_report)

        # Compare the difference
        open_issues_list = list(filter(filter_open_issues, inner_report[1]))
        total_open_issues += len(open_issues_list)
        total_open_issues_id_list.extend([issue for issue in open_issues_list])

    modules_to_remove = list()
    for module in filter(filter_kw_report_modules, modules):
        for category_queries in queries:
            inner_report = list()
            title = category_queries[0]
            inner_report.append(title)

            for query in category_queries[1:]:
                mod_query = "module:+'{0}' {1}".format(module.name, query)
                issues_per_module = klocwork_query.search(query=mod_query)
                inner_report.append(issues_per_module)

            open_issues_list = list(filter(filter_open_issues, inner_report[1]))
            total_open_issues -= len(open_issues_list)

        modules_to_remove.append(module)

    for module in modules_to_remove:
        modules.remove(module)

    # Query module issues
    total_modules = len(modules)
    modules = sorted(modules, reverse=True)

    total_new_issues = 0
    for index, module_obj in enumerate(modules):
        package_owners = []
        module_name = module_obj.name
        util.header2("MODULE: {0} [{1}/{2}]".format(module_name, index + 1, total_modules))
        reports = []

        for category_queries in queries:
            inner_report = list()
            title = category_queries[0]
            inner_report.append(title)

            for query in category_queries[1:]:
                mod_query = "module:+'{0}' {1}".format(module_name, query)
                issues_per_module = klocwork_query.search(query=mod_query)
                inner_report.append(issues_per_module)

            open_issues_list = list(filter(filter_open_issues, inner_report[1]))
            total_module_open_issues += len(open_issues_list)

            if module_name in total_module_issues_id_dic:
                total_module_issues_id_dic[module_name].extend(open_issues_list[:])
            else:
                total_module_issues_id_dic.update({module_name: open_issues_list[:]})

            reports.append(inner_report)

        # Save the module information in the parent report
        kw_document.insert_summary(reports, module_name=module_name)

        util.header3("Check for Open issues")
        open_issues_count = 0

        for category_report in reports:
            category_open_issues = list(filter(filter_open_issues, category_report[1]))
            open_issues_count += len(category_open_issues)

        if open_issues_count:
            print("{} [open] issues found for {}".format(open_issues_count, module_name))
            kw_module_document = KlocworkDocument(template_doc, server, baseline, release_id,
                                                  project, klocwork_project)
            kw_module_document.insert_summary(reports, module_name=module_name,
                                              force_header=True, detailed=True)
            kw_module_document.insert_definitions(klocwork_query.project_queries['Misra mandatory'])
            kw_module_document.insert_definitions(klocwork_query.project_queries['C & C++'])
            save_to = kw_module_document.save_template(DOCDIR, module_name=module_name)
        else:
            print('No [open] issues found for {}'.format(module_name))

        util.header3("Check for new issues")
        module_new_issues = 0

        for category_report in reports:
            category_open_issues = list(filter(filter_new_issues, category_report[1]))
            module_new_issues += len(category_open_issues)

        total_new_issues += module_new_issues
        oss_releases_pattern = re.compile(r'otp-(host|oss)')

        if module_new_issues and not oss_releases_pattern.match(release_id):
            print('{} [new] issues present for {}'.format(module_new_issues, module_name))
            build_user = util.email_defaults['build_user']
            build_user_email = util.email_defaults['build_user_email']

            util.header2('Calculate owners')
            if project.startswith('modem_proc'):
                chipset = project.split('_')[-1]
                # This will retrieve multiple repositories, fortunately they share the same
                # owners ;)
                parent_module_name = r'/qcom-.*{}-.*(modem|[\w-\d]+)?'.format(chipset)
            elif "MICROSAR" in klocwork_project:
                tvip_micro = 'microsar' if "_XL" in project else project.split('_')[-1].lower()
                parent_module_name = '/conti-tvip-{}'.format(tvip_micro)
            else:
                # e.g: parent_module_name = '/mms'    # this is to avoid duplicates
                parent_module_name = '/' + module_name.split('--')[0]

            projects = gerrit_command.list_projects(regex=parent_module_name)

            # First result
            try:
                key, value = projects.popitem()
            except KeyError:
                key, value = [], []
                print("ERROR: not able to retrieve projects for '{}'".format(module_name))

            # When projects empty, key and value empty too, package owners will be empty.
            if key or value:
                package_owners = get_owners(gerrit_command, key, exclude_uuid)
            else:
                print('ERROR: not able to calculate owners')

            # There's a DL associated to the module
            send_to = ','.join([owner.email for owner in package_owners])
            send_to += ',07_ww_mg_tp_int,Roberto.Ortega,Eduardo.2.Gonzalez'

            subject = '[{}] - New KW issues found for [{}]'.format(baseline, module_name)
            notification = ReportNotification(build_user, build_user_email, send_to, save_to,
                                              subject)
            print(notification)
            notification.send()
        else:
            print('No [new] issues present for {}'.format(module_name))

    for module_name, issues_per_module in total_module_issues_id_dic.items():
        total_module_issues_id_list.extend(issues_per_module)
    # End Analysis per module

    if total_module_open_issues != total_open_issues:
        warning_message = 'Mismatch between KW count [ modules {} != {} total ]'
        warning_message = warning_message.format(total_module_open_issues, total_open_issues)
        util.warning(warning_message, error=True)

        # print the extras id
        if total_open_issues > total_module_open_issues:
            print('Missing categorized issues found!')
            # diff is a list of int.
            # In order to print something useful search in the overall list
            diff = [d for d in [x._id for x in total_open_issues_id_list] \
                    if d not in [y._id for y in total_module_issues_id_list]]
            for d in diff:
                matches = [_ for _ in total_open_issues_id_list if _._id == d]
                for issue in matches:
                    print(issue)
        else:
            print('Duplicated IDs found!')
            # diff is a list of int.
            # In order to print something useful search in the overall list
            diff = [item for item, count in Counter([x.id for x in total_module_issues_id_list]).items() if count > 1]
            # Search in modules for occurrences of this ids
            for d in diff:
                for module_name, issues in total_module_issues_id_dic.items():
                    matches = [_ for _ in issues if _._id == d]
                    for issue in matches:
                        print(module_name, ":", issue)

    util.header('Adding Klocwork issues to properties file')
    properties_filename = '{}.properties'.format(job_base_name)
    properties_filepath = os.path.abspath(os.path.join(workspace,\
        properties_filename))

    with open(properties_filepath, 'a') as properties_file:
        kw_issues_message = 'KW_ISSUES={}'.format(total_new_issues)
        properties_file.write(kw_issues_message + '\n')
        print('{} written to {}'.format(kw_issues_message, properties_filepath))

    util.header('Generate HTML report')
    kw_document.insert_summary(global_reports)
    # Definitions at footer
    kw_document.insert_definitions(klocwork_query.project_queries['Misra mandatory'])
    kw_document.insert_definitions(klocwork_query.project_queries['C & C++'])
    kw_document.save_template(DOCDIR)

    # Update KPIs database
    simplified_categories = {"Misra mandatory": "misra",
                             "C & C++": "c_c++"}
    scc_data = {"scc": {}}

    for issues_by_category in global_reports:
        kw_category = issues_by_category[0]
        scc_data["scc"].update({simplified_categories[kw_category]: len(issues_by_category[1])})

    push_kpi_data(scc_data, "scc")


def filter_kw_report_modules(module):
    excluded_modules = ['thirdparty']

    return module.name in excluded_modules


if __name__ == '__main__':
    main()
