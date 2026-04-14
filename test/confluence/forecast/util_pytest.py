#!/usr/bin/python
"""
# **************************************************************************************************
# *
# * (c) 2021 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     forecast/util_pytest.py
# *
# * Description:
# *     Contains helper functions to parse and analyse Merged/Created Changes
# *
# **************************************************************************************************
"""
import unittest

from cmlib.confluence.forecast.util import plot_me_multiple_bar


class CreateAttachmentTestCase(unittest.TestCase):
    """ Test Cases for plot_me_double_bar """

    def test_plot_me_double_bar(self):
        """ Harness to plot """
        title = "(2021)"
        data = {
            'created_changes': {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0, 10: 39},
            'merged_changes': {1: 9, 2: 14, 3: 8, 4: 9, 5: 11, 6: 11, 7: 18, 8: 19, 9: 11, 10: 8}
        }
        plot_png_file = plot_me_multiple_bar(data, title)

        # Dummy test for str
        self.assertIsInstance(plot_png_file, str)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
