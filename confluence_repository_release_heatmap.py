#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     confluence_repository_release_heatmap.py
# *
# * Description: Represents how many releases are applicable to a project/branch
# *
# *****************************************************************************
"""
from functools import reduce

from cmlib.confluence.heatmap import HEADER, ROW_TEMPLATE
from cmlib.confluence.util import write_artifactory
from cmlib.django.query import DjangoQuery
from cmlib.util.util import html_template, confluence_css_style, COMMIT_HASH_PATTERN


def main():
    """ Entry Point """
    page_name = "Repository Heatmap"

    heatmap = dict()        # Store the results
    tr_lines = ""           # Table Rows

    with DjangoQuery() as query:
        entries = query.send_get()

    releases = [entry.releases for entry in entries]
    releases = set(reduce(lambda l, x: l + x, releases))
    releases_len = len(releases)

    # Iterate based in the number of releases
    for entry in sorted(entries, key=lambda e: len(e.releases), reverse=True):
        name = entry.project
        revision = entry.revision
        used_count = len(entry.releases)

        if COMMIT_HASH_PATTERN.match(revision) or 'refs/tags' in revision or not used_count:
            print('Filtering: p:{} r:{} c:{}'.format(name, revision, used_count))
            continue

        if name not in heatmap:
            heatmap.update({name: dict()})

        ratio = used_count/releases_len

        args = dict(project=name, revision=revision, count=used_count, ratio=ratio)
        tr_lines += ROW_TEMPLATE.format(**args)

    html_content = html_template.format(header=HEADER, rows=tr_lines, style=confluence_css_style)
    write_artifactory(page_name, html_content)


if __name__ == '__main__':  # pragma: no cover
    main()
