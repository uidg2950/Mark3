#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename:     email/util_pytest.py
# *
# * Description:
# *
# *****************************************************************************
"""
import unittest

from cmlib.notification.util import map_images


class MapImagesTestCase(unittest.TestCase):
    """ Test Cases for map_images """

    def test_map_images(self):
        """ Check default behavior for map_images returning a dictionary """
        self.assertIsInstance(map_images(""), dict)

    def test_map_images_single(self):
        """ Send a single image reference """
        tests = [
            '<img src="image.png">',
            '<img src="image.png"/>',
            '<img src="url" alt="alternatetext">',
            '<img src="url" alt="alternatetext"/>',
            r'<img src="/u01/app/jenkins/documents\images\title.png" alt="Jenkins Disclaimer" />'
        ]
        for index, test in enumerate(tests):
            with self.subTest(index):
                result = map_images(test)

                # Check a dictionary is returned
                self.assertIsInstance(result, dict)

                # only one match per test
                self.assertEqual(1, len(result))

    def test_map_images_double_repeated(self):
        """ Send a double image reference """
        tests = [
            '<img src="image.png"> <img src="image.png">',
            '<img src="image.png"/> <img src="image.png">',
            '<img src="image.png"> <img src="image.png"/>',
            '<img src="image.png"/> <img src="image.png"/>',
            '<img src="url" alt="alternatetext"> <img src="url" alt="alternatetext">',
            '<img src="url" alt="alternatetext"/> <img src="url" alt="alternatetext">',
            '<img src="url" alt="alternatetext"> <img src="url" alt="alternatetext"/>',
            '<img src="url" alt="alternatetext"/> <img src="url" alt="alternatetext"/>',
        ]
        for index, test in enumerate(tests):
            with self.subTest(index):
                result = map_images(test)

                # Check a dictionary is returned
                self.assertIsInstance(result, dict)

                # only one match per test
                self.assertEqual(1, len(result))

    def test_map_images_double_not_repeated(self):
        """ Send a double image reference """
        tests = [
            '<img src="image.png"> <img src="image1.png">',
            '<img src="image1.png"/> <img src="image.png">',
            '<img src="image.png"> <img src="image1.png"/>',
            '<img src="image1.png"/> <img src="image.png"/>',
            '<img src="url" alt="alternatetext"> <img src="url1" alt="alternatetext">',
            '<img src="url1" alt="alternatetext"/> <img src="url" alt="alternatetext">',
            '<img src="url" alt="alternatetext"> <img src="url1" alt="alternatetext"/>',
            '<img src="url1" alt="alternatetext"/> <img src="url" alt="alternatetext"/>',
        ]
        for index, test in enumerate(tests):
            with self.subTest(index):
                result = map_images(test)

                # Check a dictionary is returned
                self.assertIsInstance(result, dict)

                # only one match per test
                self.assertEqual(2, len(result))


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
