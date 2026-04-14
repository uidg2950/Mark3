#!/usr/bin/python
# ****************************************************************************
# *
# *  (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *  All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY
# *  Any reproduction of this material without written consent from 
# *  Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *  
# *  Filename:          session.py
# *
# *  Description:       This python file provides the basic connectivity to
# *                     the Synergy Database
# *
# *  Revision History:
# *
# *  CQ#    Author           Date          Description of Change(s)
# *  -----  -------------    ----------    -----------------------------------
# *      A. Quintero      11/12/2014    init version, imported from history.py
# *      A. Quintero      31/12/2014    Adding support for unix terminals
# *      A. Gutierrez     01/08/2015    cleaning code
# *      A. Quintero      02/20/2015    Adding hostname property and iSynergy_id property
# *      A. Quintero      05/04/2015    Adding set_ccm_home method
# *      A. Quintero      08/06/2015    Updating paths, now on Tlajomulco de Zuniga
# *****************************************************************************
from cmlib.synergy.query import *


class cli_session:
    """
    class for obtaining a synergy cli cli_session
    """

    def __init__(self, aSynergy_host, aSynergy_db, aDb_id):
        """
        __init__
           initialize cli_session object
        """
        self.iDb_id = aDb_id
        self.iHostName = os.getenv('HOSTNAME')
        self.iSynergy_db = aSynergy_db
        self.iSynergy_host = aSynergy_host
        self.iSynergy_id = "Command Interface" if os.name == 'posix' else "Classic Command Interface"
        self.iSynergy_command = synergy_commands(aDb_id, self.iSynergy_id)

        # Set the CCM_HOME variable in order to DB hosted in other locations different than DP
        self.set_ccm_home()

    def start(self):
        """
        starts a synergy cli_session
        :rtype : None
        """

        if self.is_session_on():
            print("Synergy cli_session: it's ON!")
        else:
            print("No synergy cli cli_session found, ...starting Synergy session")
            self.iSynergy_command.session_start(self.iSynergy_host, self.iSynergy_db)

    def stop(self):
        """
        stops the current cli_session
        """
        self.iSynergy_command.session_stop()

    def get_db_id(self):
        """
        returns session db id
        """
        return self.iDb_id

    def __enter__(self):
        return self

    def __exit__(self, type, value, traceback):
        """
        finalize cli_session object on exit
        """
        self.stop()

    def set_ccm_home(self):
        host = self.iSynergy_host.split('.')[0]
        trail = '.lxcl' if os.name == 'posix' else ''
        host_server = "V7.2.1L.{host}{trail}".format(host=host, trail=trail)

        ccm_home = "/PROJ/cis/rad/tools/continuus" if os.name == 'posix' else r"\\zufs01p2.automotive-wan.com\cax_data\scc\cm_syn"
        ccm_home = os.path.join(ccm_home, host_server)
        os.environ['CCM_HOME'] = ccm_home
        print("CCM_HOME={0}".format(os.environ['CCM_HOME']))

    def is_session_on(self):
        """
        returns status of the cli_session
            Linux:   Command Interface
            Windows: Classic Command Interface
        """

        status = self.iSynergy_command.query_session_status()
        status_lines = status.splitlines()
        # Browse status for cli cli_session
        for line in status_lines:
            session_info = line.split(" @ ")  # Command Interface @ HOSTNAME:PORT:IP_ADDRESS
            if len(session_info) == 2:
                session_type = session_info[0]  # Command Interface
                session_host = session_info[1].split(':')[0]  # HOSTNAME:PORT:IP_ADDRESS
                if session_type == self.iSynergy_id and session_host == self.iHostName:
                    cli_session_status_index = status_lines.index(line)
                    cli_session_db_index = cli_session_status_index + 1
                    db_string = "Database: " + self.iSynergy_db
                    if os.name == 'posix':
                        db_string += "/db"

                    if status_lines[cli_session_db_index] == db_string:
                        return True
        return False
