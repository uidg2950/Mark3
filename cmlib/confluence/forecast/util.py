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
# * Filename:    forecast/util.py
# *
# * Description: Utilities for CI tracing
# *
# ******************************************************************************
"""
import operator
import os
import re
from collections import namedtuple
from datetime import datetime, date, timedelta
from functools import reduce

import numpy as np
from matplotlib import pyplot as plt

from pymongo import MongoClient

from cmlib.confluence.change_merged.util import get_year_range
from cmlib.django import REVISIONS_DB_URL
from cmlib.django.query import DjangoQuery

from cmlib.util.util import mongo_server


Axes = namedtuple('Axes', ['xlabel', 'ylabel'])


def get_page_parameters(event_type=None, iso_day=None):
    """Based on a year and a calendar week calculates the start and end day

    @param event_type: Type of hook being addressed
    @param iso_day: Tuple returned by isocalendar
    @return: A String with the page title
    """
    event_type = re.sub('_', ' ', event_type)
    event_type = event_type.capitalize()
    year, _, _ = iso_day

    # Calculate data range to present
    year_start, days_in_year = get_year_range(year)
    year_end = year_start + timedelta(days=days_in_year)

    parent_page = event_type
    page_name = "{parent} {year}".format(parent=parent_page, year=str(year))

    return parent_page, page_name, year_start, year_end


def retrieve_data_documents(collection, year_start: date, year_end: date, projection=None):
    """ Queries for documents withing a time range

    @param collection: Indicates the type name of the collection to query
    @param year_start: Date range
    @param year_end: Date range
    @param projection:
    @return: A dictionary holding as keys the collections and values with the documents
    """
    if not projection:
        projection = {'_id': False}

    executions = {collection: list()}

    # Cast to datetime
    year_start = datetime(year_start.year, year_start.month, year_start.day)
    year_end = datetime(year_end.year, year_end.month, year_end.day)

    # Gather the information for merged/created reviews
    with MongoClient(mongo_server) as client:
        records = client[collection]['changes']
        for record in records.find({"date": {"$gte": year_start, "$lte": year_end}}, projection):
            executions[collection].append(record)

    return executions


def retrieve_applicable_releases():
    """ Retrieves the total number of release lines and a map of project to release relationship

    @return: A tuple of release, relationships
    """
    with DjangoQuery(url=REVISIONS_DB_URL) as query:
        projects = query.send_get()

    # Total number of releases
    releases = set(reduce(lambda l, x: l + x, [entry.releases for entry in projects]))

    # Map of project/revision to release. Summarize the entry point in a big dictionary
    applicable = dict()
    for project in projects:
        name = project.project
        revision = project.revision

        if name not in applicable:
            applicable.update({name: dict()})

        # Only record how many lines are affected. At this point we don't care about contents
        applicable[name].update({revision: len(project.releases)})

    return releases, applicable


def expected_executions(parallelism, executions, applicable_releases):
    """ Based on the execution map check the number of execution required to cover all lines

    @param parallelism: number of jobs to be be executed
    @param executions: recorded ci executions
    @param applicable_releases: relation of project/releases
    @return:
    """
    expected = 0

    # Iterate all matches
    for result in executions:
        project = result['project']
        revision = result['branch']

        if project not in applicable_releases or revision not in applicable_releases[project]:
            continue

        # Sort by project priority
        releases = applicable_releases[project][revision]
        expected += min(parallelism, releases)

    return expected


def autolabel(rectangles, axis):
    """Attach a text label above each bar in *rectangles*, displaying its height."""
    for rect in rectangles:
        height = rect.get_height()
        point = (rect.get_x() + rect.get_width() / 2, height)
        # 3 points vertical offset
        axis.annotate(str(height), xy=point, xytext=(0, 3),
                      textcoords="offset points", ha='center', va='bottom')


def autolabel_horizontal(rectangles, axis):
    """Attach a text label above each bar in *rectangles*, displaying its height."""
    xloc = 20
    align = 'right'
    clr = 'black'
    for rect in rectangles:
        yloc = rect.get_y() + rect.get_height() / 2
        width = int(rect.get_width())
        axis.annotate(
            str(width), xy=(width, yloc), xytext=(xloc, 0),
            textcoords="offset points",
            horizontalalignment=align, verticalalignment='center',
            color=clr, weight='bold', clip_on=True)

        # height = rect.get_height()
        # point = (rect.get_x() + rect.get_width() / 2, height)
        # # 3 points vertical offset
        # axis.annotate(str(height), xy=point, xytext=(0, 3),
        #               textcoords="offset points", ha='center', va='bottom')


def plot_me(data, title, change_type, axes_labels: Axes = None):
    """ Plot and save png

    @param data:
    @param title:
    @param change_type:
    @param axes_labels: Axes labels
    @return:
    """
    if not axes_labels:
        axes_labels = Axes(xlabel='Parallelism', ylabel='Jobs')

    names = list(data.keys())
    values = list(data.values())

    x_axis_labels = np.arange(len(names))  # the label locations
    width = 0.5  # the width of the bars

    plt.rcParams['figure.figsize'] = (15, 5)
    fig, axes = plt.subplots()
    bars = axes.bar(x_axis_labels, values, width, label='Executions')

    # Add some text for labels, title and custom x-axis tick labels, etc.
    axes.set_xlabel(axes_labels.xlabel)
    axes.set_ylabel(axes_labels.ylabel)
    axes.set_title(title)
    axes.set_xticks(x_axis_labels)
    axes.set_xticklabels(names)
    axes.legend()
    autolabel(bars, axes)
    fig.tight_layout()

    # Save locally for encoding
    plot_name = change_type + '.png'
    plt.savefig(plot_name)

    return plot_name


def plot_me_horizontal_bar(data, title, change_type, axes_labels: Axes = None):
    """ Plot and save png

    @param data:
    @param title:
    @param change_type:
    @param axes_labels: Axes labels
    @return:
    """

    if not axes_labels:
        axes_labels = Axes(xlabel='Executions', ylabel='Project')

    # Sort the dictionary by value
    data = sorted(data.items(), key=operator.itemgetter(1))

    names = [os.path.basename(p) for p, _ in data]
    values = [v for _, v in data]

    y_axis_labels = np.arange(len(names))

    plt.rcParams['figure.figsize'] = (15, 25)
    _, axes = plt.subplots()
    bars = axes.barh(y_axis_labels, values, align='center', label="Executions")

    # Add some text for labels, title and custom y-axis tick labels, etc.
    axes.set_xlabel(axes_labels.xlabel)
    axes.set_title(title)
    axes.set_yticks(y_axis_labels)
    axes.set_yticklabels(names)
    axes.legend()
    autolabel_horizontal(bars, axes)

    # Save locally for encoding
    plot_name = change_type + '.png'
    plt.savefig(plot_name)

    return plot_name


def generate_rectangles(categories, values: dict, axes, x_axis_labels):
    """ Generate the bar array

    @param categories: dictionary of keys for each bar category
    @param values: values for the categories
    @param axes: AxesSubplot container
    @param x_axis_labels: Names for each column
    @return:
    """
    width = 0.2
    rectangles = []
    for index, category in enumerate(categories):
        height = values[category]
        offset = width * -1 if index % 2 else width
        rectangles.append(axes.bar(x_axis_labels + offset / 2, height, width, label=category))

    return rectangles


def plot_me_multiple_bar(data, title, axes_labels: Axes = None):
    """ Plot and save png

    @param data:
    @param title:
    @param axes_labels: Axes labels
    @return:
    """

    if not axes_labels:
        axes_labels = Axes(xlabel='Calendar Week', ylabel='Triggers')

    categories = data.keys()
    names = set(reduce(lambda l, x: l + x, [list(data[category]) for category in categories]))
    x_axis_labels = np.arange(len(names))  # the label locations

    values = dict()
    for category in categories:
        values.update({category: list(data[category].get(name, 0) for name in names)})

    plt.rcParams['figure.figsize'] = (15, 5)
    fig, axes = plt.subplots()

    rectangles = generate_rectangles(categories, values, axes, x_axis_labels)

    # Add some text for labels, title and custom x-axis tick labels, etc.
    axes.set_xlabel(axes_labels.xlabel)
    axes.set_ylabel(axes_labels.ylabel)
    axes.set_title(title)
    axes.set_xticks(x_axis_labels)
    axes.set_xticklabels(names)
    axes.legend()
    for rectangle in rectangles:
        autolabel(rectangle, axes)
    fig.tight_layout()

    # Save locally for encoding
    plot_name = '_'.join(str(category) for category in categories) + '.png'
    plt.savefig(plot_name)

    return plot_name


def calculate_execution_date_range(executions):
    """ Get the first and last date of the date

    @param executions: List of documents in dict format
    @return:
    """
    first_occurrence = min(change.get('date') for change in executions)
    last_occurrence = max(change.get('date') for change in executions)

    return first_occurrence, last_occurrence
