#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2013-2019 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:
# *           confluence_fs_tracking.py
# *
# * Description:
# *
# *****************************************************************************
"""
import os
import re
import shutil
import sys
from datetime import datetime

from cmlib.util import util
from cmlib.confluence.util import write_confluence
from cmlib.documents.fs_report import FsSize, FsReportDocument
from cmlib.repo.util import filter_stable_refs, filter_per_release, parse_git_cmd
from cmlib.util import encoding

try:
    BUIDIR = os.environ['BUIDIR']
    SCRDIR = os.environ['SCRDIR']
    DOCDIR = os.environ['DOCDIR']
except KeyError:
    raise BaseException("Environment not set")


def main():
    """

    :return:
    """

    # Command-Line arguments
    project = sys.argv[1]

    # Function vars
    bare = True
    fs_chipset_dict = dict()
    previous_fs_size = 0
    template_doc = util.find_path(util.cmlib_dir, 'generic_template.html')

    # Main execution
    for release_id, chipset in util.release_to_chipset.items():
        release_url = 'buic-scm:/p1/project/{}/release-{}'.format(project, chipset)
        release_dir = 'release-{}'.format(chipset)
        release_dir = '{}.git'.format(release_dir) if bare else os.path.join(release_dir, '.git')

        util.header2('Display remote references')
        baselines = util.execute_cmd("git ls-remote --heads {}".format(release_url), verbose=True)

        # clone repo if not available
        if not os.path.exists(release_dir):
            print('Git dir does not exists, cloning...')
            git_clone_bare_cmd = 'git clone {} {}'.format('--bare' if bare else '', release_url)
            util.execute_cmd(git_clone_bare_cmd, verbose=True)
        else:
            util.header2('Update remote references')
            git_fetch_cmd = 'git fetch origin +refs/heads/*:refs/heads/* --prune'
            git_fetch_cmd = parse_git_cmd(git_fetch_cmd, release_dir)
            util.execute_cmd(git_fetch_cmd, verbose=True)

        baselines = baselines.replace(r'refs/heads/', '')
        baselines = [(None, re.split(r'\s+', baseline)[-1]) for baseline in baselines.splitlines()]
        baselines = list(filter(filter_stable_refs, baselines))

        # Filter based on release id, Now we generate one page per release instead of chipset
        baselines = [baseline for baseline in baselines if filter_per_release(baseline, release_id)]
        baselines = sorted(baselines, key=lambda x: util.weight(x[-1]))

        util.header3('get FS size')
        fs_branches_list = []
        for _, branch in baselines:
            fs_object = FsSize(branch, release_dir, bare)
            if fs_branches_list and previous_fs_size:
                fs_object.delta_size = fs_object.fs_size_bytes - previous_fs_size
            previous_fs_size = fs_object.fs_size_bytes
            fs_branches_list.append([branch, fs_object])

        fs_chipset_dict[release_id] = fs_branches_list

    util.header("Generate graphs")
    try:
        import pandas as pd
        import matplotlib.pyplot as plt

        for release, baselines in fs_chipset_dict.items():
            today = datetime.now().strftime("%Y-%m-%d")
            csv_output_file = 'file_system_size_{release}.csv'.format(release=release)
            png_output_file = 'file_system_size_{release}.png'.format(release=release)

            # Generate CSV
            # Nor print the final csv
            sorted_baselines = [baseline[0] for baseline in baselines]
            sorted_baselines = sorted(sorted_baselines, key=util.weight)

            if not sorted_baselines:
                continue

            headers = ['Baseline', 'fs (MB)']
            data = {baseline[0]: baseline[-1].fs_size_mb for baseline in baselines}
            with open(csv_output_file, 'w') as file:
                file.write(','.join(headers) + util.end_line)
                # Now it comes the fun
                for baseline in sorted_baselines:
                    line = baseline
                    line += "," + str(data.get(baseline, 0))
                    file.write(line + util.end_line)

            # Generate graph
            plt.rcParams['figure.figsize'] = (30, 10)
            fixed_df = pd.read_csv(csv_output_file, sep=',', encoding=encoding, index_col='Baseline')
            print(fixed_df)

            fixed_df.plot()
            plt.savefig(png_output_file)

            # Upload the resource
            node_utilization_file = '{}_{}.png'.format(today, release)
            node_utilization_path = os.path.join(DOCDIR, 'fs_report', png_output_file)
            node_utilization_archive_path = os.path.join(DOCDIR, 'fs_report', node_utilization_file)
            print("Copying from: {} -> {}".format(png_output_file, node_utilization_path))
            shutil.copy(png_output_file, node_utilization_path)
            print("Copying from: {} -> {}".format(png_output_file, node_utilization_archive_path))
            shutil.copy(png_output_file, node_utilization_archive_path)
        # end: for

    except ImportError as import_error:
        util.debug("Error {}".format(import_error))
        util.warning('Unable to save generate Panda')


    image_url_template = '{publish_url}/documents/fs_report/file_system_size_{release}.png'
    for release, baselines in fs_chipset_dict.items():
        util.header2('Generate HTML report')
        report_document = FsReportDocument(template_doc, release, baselines)
        image_url = image_url_template.format(publish_url=util.publish_url, release=release)
        report_document.insert_table(image_url=image_url)
        html_content = report_document.html_results

        # Save Document
        filename = 'fs_report_{release}_{0}.html'
        filename = filename.format(datetime.now().strftime('%y_%m_%d'), release=release)
        save_to = os.path.join(DOCDIR, 'fs_report', filename)
        report_document.save_template(save_to)

        #
        # Confluence connection
        #
        util.header2('Writing to confluence')
        parent_page = 'File System Size'
        confluence_page = 'File System Size ({})'.format(release)
        write_confluence(confluence_page, html_content, parent_page)

if __name__ == '__main__':
    main()
