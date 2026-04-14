#!/usr/bin/python
# *****************************************************************************
# *
# *  (c) 2016-2023 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename: fs_report.py
# *
# *  Description: This class is used to create File System reports
# *
# ******************************************************************************
import re
from datetime import datetime

from cmlib.documents.document import Document
from cmlib.gerrit.util import PAGE_SIZES
from cmlib.util import util
from cmlib.repo.util import parse_git_cmd
from cmlib.util.util import execute_cmd, weight, get_size_multiplier


class FsSize:
    """

    """

    def __init__(self, branch, git_dir, bare=False):
        """

        :param branch:
        :param git_dir:
        :param bare:
        """
        self._branch = branch
        self._git_dir = git_dir

        # Defaults
        self._fs_delta_size = 0
        self._fs_size_bytes = 0
        self._total_compressed_package_size = 0
        self._total_compressed_package_size_test = 0
        self._timestamp = None

        remote = self._branch if bare else 'origin/{}'.format(self._branch)
        if 'imx8' in self.branch:
            fs_files = ['uuu-flash-spinor-emmc.zip']
        else:
            fs_files = ['system.ubifs']

        if "lfs" in git_dir:
            git_fs_size_str = 'git lfs ls-files -s {} -I images/devel/{page_size}/{fs_file}'
            # Expected number of output elements on 'git lfs ls-files -s' command
            expected_elements = 5
        else:
            git_fs_size_str = 'git ls-tree -r -l {} images/devel/{page_size}/{fs_file}'
            # Expected number of output elements on 'git ls-tree -l' command
            expected_elements = 5

        # As long as the fs_files are exclusive there should not be a problem, otherwise report
        # the last element of fs_files
        result = None

        # Size of physical files
        for fs_file in fs_files:
            #Higher size preferred
            for page_size in reversed(PAGE_SIZES):
                GIT_FS_SIZE_CMD = parse_git_cmd(git_fs_size_str.format(remote, page_size=page_size,
                    fs_file=fs_file), git_dir)
                output = execute_cmd(GIT_FS_SIZE_CMD, verbose=True)

                if len(output.split()) == expected_elements:
                    result = output
                    break
                else:
                    print("No FS information found for {}/{}/{}".format(branch, page_size, fs_file))

        if result:
            print("Checking for {}: {}".format(branch, result.strip('\n')))
            self._fs_size_bytes = result.split()[3]
            if "(" in self._fs_size_bytes:
                #Converting file size string to number
                number =  re.sub(r'[()]', '', self._fs_size_bytes)
                unit =  re.sub(r'[()]', '', result.split()[4])
                self._fs_size_bytes = int(number) * get_size_multiplier(unit)
            self._fs_size_bytes = int(self._fs_size_bytes)
            GIT_FS_SIZE_CMD = parse_git_cmd('git log {} -1 --pretty=format:%ci'.format(remote), self._git_dir)
            self._timestamp = execute_cmd(GIT_FS_SIZE_CMD)
            self._fs_delta_size = 0
        else:
            print("No image available for {}".format(branch))

        # Check for metrics
        GIT_LS_TREE_CMD = parse_git_cmd('git ls-tree -r {} metrics/pkg-size.txt --name-only'.format(remote), git_dir)
        ls_tree_exist = execute_cmd(GIT_LS_TREE_CMD)
        if ls_tree_exist:
            GIT_FS_SIZE_CMD = parse_git_cmd('git show {}:metrics/pkg-size.txt'.format(remote), git_dir)
            pkg_size = execute_cmd(GIT_FS_SIZE_CMD)
            matches = re.findall(r'TOTAL COMPRESSED PACKAGE SIZE: (\d+) bytes', pkg_size)
            self._total_compressed_package_size = int(matches[0]) if len(matches) > 0 else 0
            self._total_compressed_package_size_test = int(matches[1]) if len(matches) > 1 else 0
        else:
            print("No pkg-size.txt is available for {}".format(branch))


    @property
    def branch(self):
        return self._branch

    @property
    def fs_size_bytes(self):
        return self._fs_size_bytes

    @property
    def fs_size_mb(self):
        return "{0:.2f}".format(self._fs_size_bytes / (1024 * 1024))

    @property
    def total_compressed_package_size_mb(self):
        return "{0:.2f}".format(self._total_compressed_package_size / (1024 * 1024))

    @property
    def total_compressed_package_size_test_mb(self):
        return "{0:.2f}".format(self._total_compressed_package_size_test / (1024 * 1024))

    @property
    def delta_size(self):
        return self._fs_delta_size

    @delta_size.setter
    def delta_size(self, fs_delta_size):
        self._fs_delta_size = fs_delta_size

    @property
    def delta_percentage(self):
        previous_fs_size = self._fs_size_bytes - self._fs_delta_size
        try:
            percentage = self._fs_delta_size / previous_fs_size
        except ZeroDivisionError:
            percentage = 0

        return "{0:.4f}".format(percentage)

    @property
    def timestamp(self):
        timestamp = "unknown"
        # Matches 2016-02-08 15:46:07 -0500
        if self._timestamp:
            datetime_obj = datetime.strptime(self._timestamp, '%Y-%m-%d %H:%M:%S %z')
            timestamp = datetime_obj.strftime("%c")

        return timestamp

    def getRow(self):
        return [self._branch, self.fs_size_mb, self._fs_size_bytes, self.delta_size, self.delta_percentage, self.timestamp, self.total_compressed_package_size_mb, self.total_compressed_package_size_test_mb]

class FsReportDocument(Document):
    '''

    '''

    def __init__(self, aFileTemplate, release, fs_chipsets_data):
        '''

        :param aFileTemplate:
        :param fs_chipsets_data:
        :return:
        '''
        self.release = release
        self.fs_chipset_data = fs_chipsets_data
        self.title = "File system tracking report for {}".format(self.release)
        self.is_odd = False

        self.gerrit_host = util.gerrit_host
        self.base_url = 'http://{}'.format(self.gerrit_host)
        self.html_results = ''

        Document.__init__(self, aFileTemplate, self.title)

    def insert_table(self, image_url=None):
        """

        :param image_url:
        :return:
        """
        columns = [
            'Baseline',
            'fs (MB)',
            'fs (Bytes)',
            'delta (Bytes)',
            'delta (%)',
            'Created',
            'total compressed package size (MB)',
            'total compressed package size test (MB)',
        ]

        html_toInsert = '''<ac:layout>
  <ac:layout-section ac:type="two_equal">
    <ac:layout-cell>
      <div style="width: 100.0%;padding-top: 10.0px;">
        {content}
      </div>
    </ac:layout-cell>
    <ac:layout-cell>
      <p>
        {image}
      </p>
    </ac:layout-cell>
  </ac:layout-section>
</ac:layout>
'''

        if image_url:
            image = '''<ac:image>
          <ri:url ri:value="{}"/>
        </ac:image>'''.format(image_url)
        else:
            image = ''

        html_table_template = '''
            <table>
                <thead>
                  <tr>
                    {th_rows}
                  </tr>
                </thead>
                <tbody>
                    {td_rows}
                </tbody>
            </table>'''

        th_rows = '\n'.join('<th style="color: white;">{}</th>'.format(c) for c in columns)

        row = r'''
            <tr class="{odd}">
                {td}
            </tr>'''
        td = '<td>{}</td>'
        td_rows = ''
        # Show from new to old
        for _, fs_object in sorted(self.fs_chipset_data, key=lambda x: util.weight(x[0]), reverse=True):
            row_branch = fs_object.getRow()
            is_odd = self.switch_odd()
            td_line = ''
            for col in row_branch:
                td_line += td.format(col)
            td_rows += row.format(td=td_line, odd=is_odd)
        html_table = html_table_template.format(chipset_table=self.release, td_rows=td_rows, th_rows=th_rows)
        self.html_results = html_toInsert.format(content=html_table, image=image)
        self.insert_text(self.table_insert_point, self.html_results)

    def get_witkitext(self, sortable=False):
        '''

        :param sortable:
        :return:
        '''

        end_line = '\n'
        sortable = 'table_start_sortable' if sortable else 'table_start'
        style_center = 'style="text-align:center"'

        # Easy use of dict
        tr = self.wiki_symbols['tr']
        td = self.wiki_symbols['td']
        th = self.wiki_symbols['th']

        # Table caption
        caption_text = 'Filesystem tracking for {chipset_table} chipset'
        table_caption = self.wiki_symbols['caption'] + caption_text
        bottom_text = 'Created using p1/project/otp/release-{chipset}.git:images/devel/2K/system.ubifs'

        # Table headers
        columns = ['Baseline', 'fs (MB)', 'fs (Bytes)', 'deltas (Bytes)', 'delta (%)', "Created"]
        table_headers = tr
        for header in columns:
            header = '\n' + th + 'style="background-color:navajowhite" | ' + header
            table_headers += header

        # Table rows

        wiki_text = ''
        for chipset, value in sorted(self.fs_chipset_data.items(), reverse=True):
            table_rows = ''
            for _, fs_object in sorted(value, key=lambda x: weight(x[-1]._branch), reverse=True):
                row_data = ' ' + td + ' {} |'.format(style_center)
                for field in fs_object.getRow():
                    row_data += ' {} || {style} |'.format(field, style=style_center)
                row_data = '||'.join(row_data.split('||')[:-1]).strip()
                table_rows += tr + end_line + row_data + end_line

           # Format output

            wiki_text += self.wiki_symbols[sortable] + end_line
            wiki_text += table_caption.format(chipset_table=chipset) + end_line
            wiki_text += table_headers + end_line
            wiki_text += table_rows + end_line
            wiki_text += self.wiki_symbols['table_end'] + end_line
            wiki_text += bottom_text.format(chipset=chipset) + end_line
        return wiki_text

    def switch_odd(self) -> str:
        '''

        :return:
        '''
        is_odd = "odd" if self.is_odd else ""
        self.is_odd = not self.is_odd
        return is_odd
