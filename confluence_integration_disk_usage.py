#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2023 - 2025 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_integration_disk_usage.py
# *
# * Description: Creates a page to track integration machine disk usage
# *
# ******************************************************************************
"""

from math import floor, log
import datetime
import numpy as np
import pandas as pd
from matplotlib import pyplot
from cmlib.util import util
from cmlib.confluence.util import write_confluence_with_image
from cmlib.util.util import header, html_template, confluence_css_style, publish_url
from cmlib.jira.query import Query
from cmlib.notification.notify import ReportNotification


TRACKED_HEADER = """
            <tr>
                <th>Dev</th>
                <th>Size</th>
                <th>Size (In KB)</th>
                <th>Path to workspace</th>
                <th>Open issues</th>
            </tr>
            """

TRACKED_ROW_TEMPLATE = """
            <tr>
                <td><ac:link><ri:user ri:username="{user}"/></ac:link></td>
                <td>{size}</td>
                <td>{size_kb}</td>
                <td>{path}</td>
                <td>{issues}</td>
            </tr>
            """

UNTRACKED_HEADER = """
            <tr>
                <th>Name</th>
                <th>Size</th>
                <th>Size (In KB)</th>
                <th>Path</th>
            </tr>
            """

UNTRACKED_ROW_TEMPLATE = """
            <tr>
                <td>{user}</td>
                <td>{size}</td>
                <td>{size_kb}</td>
                <td>{path}</td>
            </tr>
            """
WARNING_MACRO = """
            <ac:structured-macro ac:macro-id="946473ba-f807-4488-b6a5-1958c9c9b0cc"
            ac:name="warning" ac:schema-version="1">
            <ac:rich-text-body>
            <p>{warning}</p>
            </ac:rich-text-body>
            </ac:structured-macro>
            """

JIRA_MACRO_TEMPLATE = """
            <p>
                <ac:structured-macro ac:macro-id="c1401726-9e93-4f83-9525-f7bcc418f336"
                ac:name="jira" ac:schema-version="1">
                <ac:parameter ac:name="server">JIRA IX</ac:parameter>
                <ac:parameter ac:name="serverId">bbdfb756-8a0c-3d56-8bc3-063a849d949e</ac:parameter>
                <ac:parameter ac:name="key">{issue}</ac:parameter>
                </ac:structured-macro>
            </p>
            """

PLOT_HTML_TEMPLATE = """
            <h1>Disk Usage Graph</h1>
            <p>
                <ac:image>
                    <ri:attachment ri:filename="{label}"/>
                </ac:image>
            </p>
            """

WARNING_STRING = "If your workspace appears here, move it inside a folder named with your " \
                 "uid in the workspaces root directory or rename it with your uid"

DEV_EMAILS = {
    'uidm9706': 'julio.manuel.reyes.valeria',
    'uib15876': 'maria.fernanda.barron.casanova',
    'uic53275': 'nataly.janeth.contreras.ramirez',
    'uig15882': 'sonu.sharma',
    'uif23615': 'miguel.angel.alaniz.palomera',
    'uidn5249': 'Angel.Garcia',
    'uidp9671': 'jose.de.la.fuente'
}

PARENT_PAGE = 'TP - Integromata Team'
PAGE_NAME = 'Integration Machine Disk Usage'
EMAIL_DOMAIN = '@continental-corporation.com'
TRACKED_DATA = dict()
UNTRACKED_DATA = dict()
SPACE_LIMIT = 200000000
USAGE_PERIOD = 48
TRACKED_HOURS = 120
CSV_PATH = '/u01/app/jenkins/scripts/tracker/'
CSV_FILENAME = "tracker.csv"
CSV_FILE = CSV_PATH + CSV_FILENAME
PLOT_PATH = '/u01/app/jenkins/documents/tracker/'
PLOT_FILENAME = "tracker.png"
PLOT_FILE = PLOT_PATH + PLOT_FILENAME
INTEGRATION_MACHINE_HOST = 'qhvhu0006.qh.us.int.automotive-wan.com'
INTEGRATION_MACHINE_PORT = '34701'
CONTAINER_BASENAME = 'nat_glib_rust'


def get_container_port():
    """
    Get the port number of the container to be used

    @return: string with the port to be used
    """
    my_cmd = "ssh -t -i /home/uidg4627/.ssh/id_rsa uidg4627@{host} " \
                 "'docker ps --format \"table {{{{.Names}}}}\\t{{{{.Ports}}}}\" " \
                 "| grep {cont}'".format(
                     host=INTEGRATION_MACHINE_HOST, cont=CONTAINER_BASENAME)
    du_output = util.execute_cmd(my_cmd).strip()
    output = du_output.split('\n')
    print("Command_response: {}".format(output))
    if not output:
        print("Not able to find {}. Using default {}".format(CONTAINER_BASENAME,
                                                             INTEGRATION_MACHINE_PORT))
        return INTEGRATION_MACHINE_PORT

    for line in output:
        port = line.split(":")[-1].split("-")[0]
        print("Port found: {}".format(port))
        return port

def convert_size(size_bytes):
    """ Converts a number of bytes to a SI multiple

    @param size_bytes: number of bytes
    @return: string with bytes converted in the adequate SI unit
    """
    if size_bytes == 0:
        return '0B'
    magnitude = ('B', 'KB', 'MB', 'GB', 'TB')
    index = int(floor(log(size_bytes, 1000)))
    power = pow(1000, index)
    size = round(size_bytes / power, 2)
    return "{}{}".format(size, magnitude[index])


def get_issues(user):
    """ Queries jira for working/veryfing tickets for user

    @param user: uid of user
    @return: string with all the corresponding ticket keys separated with a space
    """
    issues_string = ''
    jira_querier = Query()
    if jira_querier.client:
        search = "assignee={} AND (status = \"In Progress\" OR status = Approval)".format(user)
        issues = jira_querier.client.search_issues(jql_str=search, startAt=0, maxResults=10)
        for issue in issues:
            issues_string += str(issue.key) + " "
    return issues_string.strip()


def get_space(port):
    """ Logs into integration machine, gets disk usage of workspace folder and
    	formats it into a dictionary for easy access
    @param: port: port number to be used on remote machine
    @return: string the output of du command
    """
    my_cmd = "ssh -t -i /home/uidg4627/.ssh/id_rsa uidg4627@{} -p {} " \
                 "'sudo du /u01/app/jenkins/workspace/ --max-depth=1'".format(
                     INTEGRATION_MACHINE_HOST, port)
    du_output = util.execute_cmd(my_cmd).strip()
    output = du_output.split('\n')
    del output[-1]
    for line in output:
        [size, path] = line.split("\t")
        dev = path.split('/')[-1]
        if dev in DEV_EMAILS.keys():
            TRACKED_DATA[dev] = dict()
            TRACKED_DATA[dev]['size_bytes'] = size
            TRACKED_DATA[dev]['size_format'] = convert_size(int(size) * 1000)
            TRACKED_DATA[dev]['path'] = path
            TRACKED_DATA[dev]['mail'] = DEV_EMAILS[dev]
            TRACKED_DATA[dev]['issues'] = get_issues(dev)
        else:
            UNTRACKED_DATA[dev] = dict()
            UNTRACKED_DATA[dev]['size_bytes'] = size
            UNTRACKED_DATA[dev]['size_format'] = convert_size(int(size) * 1000)
            UNTRACKED_DATA[dev]['path'] = path
    return du_output


def get_historical():
    """ Reads a csv containing historical data regarding disk usage for the integration machine
    @param:
    @return: panda dataframe of csv
    """
    try:
        csv_df = pd.read_csv(CSV_FILE)
        keys = csv_df.columns.values.tolist()
        if len(csv_df.index) < TRACKED_HOURS:
            print("Adding missing datapoints")
            missing = np.zeros(TRACKED_HOURS - len(csv_df.index), len(csv_df. columns))
            csv_df = pd.concat(missing, csv_df, ignore_index=True)
        for dev in DEV_EMAILS:
            if dev not in keys:
                print("{} data is not found, creating blank history".format(dev))
                csv_df[dev] = np.zeros(TRACKED_HOURS, dtype=int)
    except ValueError:
        columns = DEV_EMAILS.keys()
        csv_df = pd.DataFrame(0, index=np.arange(TRACKED_HOURS), columns=columns)
    return csv_df


def notify_space(send_to, avg_size):
    """ Sends an email to a dev to warn of high disk usage
    @param send_to: Dev email
    @param avg_size: average size used by dev in !usage_period! hours
    @return:
    """
    util.header2('Report unmatched revision')
    build_user = util.email_defaults['build_user']
    build_user_email = util.email_defaults['build_user_email']
    subject = "WARNING: High Disk Usage"
    report_path = "space_report.txt"
    with open(report_path, 'w') as report:
        report.write('High Disk Usage!!!!!\n\n')
        size = convert_size(avg_size)
        report.write('You been using {} in your workspace for  more than 48 hours\n\n'.format(size))
        report.write('--------------------\n\n')
        report.write('Remember to clean your workspace!')
    notification = ReportNotification(build_user, build_user_email, send_to, report_path, subject)
    print(notification)
    notification.send()

def send_notification_emails(csv_df):
    """
    Verifies if space used by a developer exceeds allowed space; if so, an email is sent
    to that developer.
    @param csv_df: panda dataframe with historical data regarding disk usage
    @return:
    """
    header('Sending notification emails')
    for dev in csv_df.columns.values.tolist():
        average = csv_df[dev].tolist()[-(USAGE_PERIOD+1):-1]
        try:
            average = sum(average) / len(average)
        except ValueError:
            average = 0
        if average > SPACE_LIMIT and csv_df[dev].tolist()[-1] > average/2:
            if datetime.datetime.now().hour % 4 == 0:
                email = DEV_EMAILS[dev]
                if '@' not in email:
                    #Domain missing in email
                    email += EMAIL_DOMAIN
                notify_space(email, average)


def main():
    """ Main func
    @param:
    @return:
    """
    header('Recolecting workspace usage information')
    #machine_port = get_container_port()
    get_space(get_container_port())
    csv_df = get_historical()
    new_row = dict()
    for dev in csv_df.columns.values.tolist():
        if dev in TRACKED_DATA.keys():
            new_row[dev] = int(TRACKED_DATA[dev]['size_bytes'])
        else:
            new_row[dev] = 0
    csv_df = csv_df.append(new_row, ignore_index=True)
    csv_df.drop(index=csv_df.index[0], axis=0, inplace=True)
    csv_df.to_csv(CSV_FILE, index=False)

    send_notification_emails(csv_df)


    header('Generating plot')
    pyplot.rcParams['figure.figsize'] = (15, 5)
    csv_df.plot()
    pyplot.savefig(PLOT_FILE)

    header('Generating HTML content')
    tracked_lines = ''
    for dev in TRACKED_DATA:
        size_format = TRACKED_DATA[dev]['size_format']
        size_bytes = TRACKED_DATA[dev]['size_bytes']
        path = TRACKED_DATA[dev]['path']
        issues = TRACKED_DATA[dev]['issues'].split(' ')
        issue_html = ''
        for issue in issues:
            issue_html += JIRA_MACRO_TEMPLATE.format(issue=issue)
        args = dict(user=dev, size=size_format, size_kb=size_bytes, path=path, issues=issue_html)
        tracked_lines += TRACKED_ROW_TEMPLATE.format(**args)
    untracked_lines = ''
    for dev in UNTRACKED_DATA:
        size_format = UNTRACKED_DATA[dev]['size_format']
        size_bytes = UNTRACKED_DATA[dev]['size_bytes']
        path = UNTRACKED_DATA[dev]['path']
        args = dict(user=dev, size=size_format, size_kb=size_bytes, path=path)
        untracked_lines += UNTRACKED_ROW_TEMPLATE.format(**args)
    html_content = "<h1 class=\"auto-cursor-target\">Tracked workspaces</h1>"
    html_content += html_template.format(header=TRACKED_HEADER, rows=tracked_lines,
                                         style=confluence_css_style)
    html_content += PLOT_HTML_TEMPLATE.format(label=PLOT_FILENAME, publish_url=publish_url)
    html_content += "<h1 class=\"auto-cursor-target\">Untracked workspaces</h1>"
    html_content += WARNING_MACRO.format(warning=WARNING_STRING)
    html_content += html_template.format(header=UNTRACKED_HEADER, rows=untracked_lines,
                                         style=confluence_css_style)

    header('Writing to confluence')
    write_confluence_with_image(PAGE_NAME, html_content, PARENT_PAGE, PLOT_FILE)


if __name__ == '__main__':
    main()
