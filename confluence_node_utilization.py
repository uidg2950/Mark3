#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2013-2018 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_node_utilization.py
# *
# * Description: Creates a confluence page with node utilization
# *
# ******************************************************************************
"""
import os
import shutil
import statistics
import sys
from datetime import datetime

import pandas
from matplotlib import pyplot
from pymongo import MongoClient

from cmlib.confluence.util import STATUS_MACRO, write_confluence_with_image
from cmlib.jenkins.node_config import JenkinsNodeConfig, JenkinsLabelConfig
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util import util, encoding

# Prepare environment
from cmlib.util.util import confluence_css_style, end_line, publish_url

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("ERROR: environment not set")


def generate_csv(node_history, results, csv_output_file):
    headers = ['Date'] + node_history
    with open(csv_output_file, 'w') as file:
        file.write(','.join(headers) + end_line)
        # Now it comes the fun
        for date in results:
            line = date
            for node in node_history:
                line += "," + str(results[date].get(node, 0))
            file.write(line + end_line)


def main():
    # Command line arguments
    label = sys.argv[1]
    metric = sys.argv[2]

    # Global variables
    date_format = "%Y-%m-%d"
    today = datetime.now()
    today_str = today.strftime(date_format)
    nodes_map = dict()          # Holds Node configuration data
    results = dict()
    node_history = set()        # Holds history data for existing nodes

    # Main execution
    util.header('Get Jenkins nodes projects')
    jenkins_query = JenkinsAPI(initialize=False)

    # Query for nodes
    jenkins_label = JenkinsLabelConfig(label, jenkins_query)
    jenkins_nodes = jenkins_label.get_description()

    for node in [node['nodeName'] for node in jenkins_nodes['nodes']]:
        nodes_map[node] = JenkinsNodeConfig(node, jenkins_query)

    # Now forge the document to upload
    data = {
        key: config.statistics[metric]['hour']['history'] for key, config in nodes_map.items()
    }
    today_utilization = {today_str: data}

    # Our target
    collection_name = 'node-utilization-{metric}-{label}'.format(metric=metric, label=label)
    csv_output_file = 'node_utilization_{metric}_{label}.csv'.format(metric=metric, label=label)
    png_output_file = 'node_utilization_{metric}_{label}.png'.format(metric=metric, label=label)

    util.header("Upload today's information")
    with MongoClient(util.mongo_server) as client:
        db = client['node_utilization']

        print('Current collections')
        print(db.list_collection_names())

        collection = db[collection_name]
        print('Trying to insert: ', today_utilization)
        rc = collection.insert_one(today_utilization).inserted_id
        print(rc)

        # Get the dates
        for result in collection.find():
            date = sorted(result.keys())[0]  # To the date come first

            # Date is not currently a datetime object somebody would need to cast it
            if today.year != datetime.strptime(date, date_format).year:
                continue

            results.update({date: {}})
            # Iterate per node and normalize with the number of executors
            for node, stats in result[date].items():
                node_history.add(node)                            # Gather all the nodes used so far
                num_executors = nodes_map[node].num_executors if node in nodes_map else 1
                mean_utilization = statistics.mean(map(lambda s: s / num_executors, stats))
                results[date].update({node: mean_utilization})

        node_history = sorted(node_history)
    # with MongoClient

    util.header("Generate graphs")
    generate_csv(node_history, results, csv_output_file)
    pyplot.rcParams['figure.figsize'] = (15, 5)
    fixed_df = pandas.read_csv(csv_output_file, sep=',', encoding=encoding, parse_dates=['Date'], dayfirst=False, index_col='Date')
    print(fixed_df)
    fixed_df.plot()
    pyplot.savefig(png_output_file)

    # Upload the resource
    node_utilization_name = '{}_{}_{}.png'.format(today_str, metric, label)
    node_utilization_path = os.path.join(DOCDIR, 'node_utilization', png_output_file)
    node_utilization_archive_path = os.path.join(DOCDIR, 'node_utilization', node_utilization_name)
    print("Copying from: {} -> {}".format(png_output_file, node_utilization_path))
    shutil.copy(png_output_file, node_utilization_path)
    print("Copying from: {} -> {}".format(png_output_file, node_utilization_archive_path))
    shutil.copy(png_output_file, node_utilization_archive_path)

    # Print all the information
    util.header2('Generate HTML report')
    rows = ""
    html_content = """<div style="width: 100.0%;padding-top: 10.0px;">
                {style}
                <table>
                    <thead>
                      <tr>
                        <th>Node</th>
                        <th>Hour</th>
                        <th>Minute</th>
                        <th>Sec10</th>
                        <th>Assigned Labels</th>
                      </tr>
                    </thead>
                    <tbody>
                        {td_rows}
                    </tbody>
                </table>
            </div>
            <h1>Graph</h1>
            <p>
                <ac:image>
                    <ri:attachment ri:filename="{label}"/>
                </ac:image>
            </p>"""

    # TODO: consume from the mongoDB instead of the freshly created object
    for node in sorted(nodes_map.values(), key=lambda x: statistics.mean(x.statistics[metric]['hour']['history']), reverse=True):
        full_description = node.get_description()
        node_name = node.name
        assigned_labels = [STATUS_MACRO.format(title=d['name']) for d in full_description['assignedLabels']]
        assigned_labels = ' '.join(assigned_labels)

        busy_executors_hour_mean = statistics.mean(node.statistics[metric]['hour']['history'])
        busy_executors_min_mean = statistics.mean(node.statistics[metric]['min']['history'])
        busy_executors_sec10_mean = statistics.mean(node.statistics[metric]['sec10']['history'])

        # print only two decimals
        rows += """
            <tr>
                <td>{name}</td>
                <td>{hour:.2f}</td>
                <td>{min:.2f}</td>
                <td>{sec10:.2f}</td>
                <td>{desc}</td>
            </tr>
        """.format(name=node_name, hour=busy_executors_hour_mean, min=busy_executors_min_mean, sec10=busy_executors_sec10_mean, desc=assigned_labels)
    html_content = html_content.format(td_rows=rows, style=confluence_css_style, label=png_output_file, publish_url=publish_url)
    # End: for

    util.header2('Writing to confluence')
    parent_page = 'Test Nodes Utilization'
    confluence_page = 'Test Nodes Utilization - {} ({})'.format(metric, label)
    write_confluence_with_image(confluence_page, html_content, parent_page, png_output_file)


if __name__ == '__main__':
    main()
