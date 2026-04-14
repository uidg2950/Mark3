#!/usr/bin/python
'''
# *****************************************************************************
# *
# *  (c) 2020 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:  git_cleanup.py
# *
# *   Description:  deletes lock file of git repository
# *
# ******************************************************************************
'''
import os as _os
import os.path as _path
import sys as _sys

def main():
    '''Tasks to execute before attempting git checkout'''
    workspace = _path.abspath(_sys.argv[1])

    git_index_lock_filepath = _path.join(workspace, '.git', 'index.lock')

    if _path.exists(git_index_lock_filepath):
        try:
            _os.remove(git_index_lock_filepath)
        except OSError:
            print("Error deleting {}".format(git_index_lock_filepath))


if __name__ == '__main__':
    main()
