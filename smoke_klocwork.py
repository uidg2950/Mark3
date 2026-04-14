#!/usr/bin/python
"""
# *****************************************************************************
# *
# * (c) 2016-2020 Continental Automotive Systems, Inc., all rights reserved
# *
# * All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# * Any reproduction of this material without written consent from
# * Continental Automotive Systems, Inc. is strictly forbidden.
# *
# * Filename: smoke_klocwork.py
# *
# * Description: Smoke test to communicate with Klocwork
# *
# *****************************************************************************
"""
import sys

from cmlib.kw.query import KlocworkQuery


def main():
    """ Entry Point """
    project = sys.argv[1]

    with KlocworkQuery(project) as query:
        for module in query.current_modules():
            print(module)


if __name__ == '__main__':
    main()
