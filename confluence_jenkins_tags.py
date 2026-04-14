#!/usr/bin/python
"""
# ******************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: confluence_jenkins_tags.py
# *
# * Description: Creates a confluence page with node label used in the platform
# *
# ******************************************************************************
"""
from functools import reduce

from cmlib.confluence.jenkins_tags import HEADER, ROW_TEMPLATE, LABEL_TAG
from cmlib.confluence.util import write_artifactory
from cmlib.jenkins.node_config import JenkinsLabelConfig, JenkinsNodeConfig
from cmlib.jenkins.query import JenkinsAPI
from cmlib.util.util import header, html_template, confluence_css_style


def get_labels(root: str, labels: dict, node_config_cache: dict, query: JenkinsAPI = None):
    """ Queries Jenkins to get the list of tags and its nodes

    @param root: The initial tag to look upon
    @param labels: Cache for Labels already registered, this to avoid a loop.
    @param node_config_cache: Cache for Nodes already consulted, this to avoid a loop.
    @param query: Jenkins handler to query the server.
    @return: None
    """
    if not query:
        query = JenkinsAPI(initialize=False)

    # Register the label as covered
    if root not in labels:
        labels[root] = list()

    label_config = JenkinsLabelConfig(root, query)
    label_nodes = set(n['nodeName'] for n in label_config.get_nodes())

    # Reduce all entries in the dictionary to a list
    covered_nodes = set(reduce(lambda l, x: l + x, labels.values()))

    # for node_name in filter(lambda n: n not in covered_nodes, label_nodes):
    for node_name in label_nodes:
        if node_name not in covered_nodes:
            # Register the node as covered
            labels[root].append(node_name)

            # Query about labels
            if node_name not in node_config_cache:
                node_config_cache[node_name] = JenkinsNodeConfig(node_name, query)
            node_config = node_config_cache.get(node_name)
            node_labels = node_config.assigned_labels

            # Filter based on caching and label matching the node names
            f_labels = filter(lambda l: l in covered_nodes or l not in labels, node_labels)
            for label in f_labels:
                get_labels(label, labels, node_config_cache, query)
        else:
            labels[root].append(node_name)


def main():
    """ Entry point """

    # Document generation
    tr_lines = ""  # Table Rows
    page_name = 'Jenkins Node Labels'

    header('Get Jenkins nodes projects')
    root = 'telplat_node'   # We to start searching from a point
    covered_labels = dict()
    node_config_cache = dict()
    jenkins_query = JenkinsAPI(initialize=False)
    get_labels(root, covered_labels, node_config_cache, jenkins_query)

    # Convert Data to Pages
    for label, nodes in sorted(covered_labels.items(), key=lambda kv: len(kv[1]), reverse=True):
        # Filter labels which only contain themselves
        if all(label == node for node in nodes):
            continue

        # Generate the ROW
        count = len(nodes)
        nodes_str = ' '.join(LABEL_TAG.format(title=node, color='BLUE') for node in nodes)
        content_wrapper = ''.join(['<div class="content-wrapper">', nodes_str, '</div>'])
        args = dict(jenkins=jenkins_query.base_url, label=label, count=count, nodes=content_wrapper)
        tr_lines += ROW_TEMPLATE.format(**args)

    # Write confluence
    html_content = html_template.format(header=HEADER, rows=tr_lines, style=confluence_css_style)
    write_artifactory(page_name, html_content)


if __name__ == '__main__':
    main()
