#!/usr/bin/python
"""
# *****************************************************************************
# *
# *  (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *  Any reproduction of this material without written consent from
# *  Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *  Filename:  documents/document_pytest.py
# *
# *  Description:
# *
# ******************************************************************************
"""
import unittest
from unittest import mock

from cmlib.documents.document import Document


class DocumentTestCase(unittest.TestCase):
    """ Test the Document class and its static functions """
    def setUp(self) -> None:
        self.file_template = None

    def test_document_default_constructor(self, get_template_txt=None):
        """ Check default constructor """
        with mock.patch('cmlib.documents.document.Document.get_template_txt') as f_mock:
            document = Document(self.file_template)

        self.assertTrue(f_mock.called)


if __name__ == '__main__':  # pragma: no cover
    unittest.main()
