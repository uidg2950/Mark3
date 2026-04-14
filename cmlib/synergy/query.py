#!/usr/bin/python
# ******************************************************************************
# *
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# *
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from
# *   Continental Automotive Systems, Inc. is strictly forbidden.
# *
# *   Filename:     query.py
# *
# *   Description:  This python file provides the classes needed query synergy and rational change
# *
# *   Revision History:
# *
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     05/19/2014    init version
# *          A. Gutierrez     05/30/2014    restructuring the code to split libraries
# *          A. Gutierrez     05/30/2014    adding threading object capabilities
# *          A. Gutierrez     06/05/2014    fixing query to get solved&remaining problems
# *          A. Gutierrez     07/11/2014    added support for monthly PR effort metrics
# *          A. Gutierrez     07/28/2014    added area=code for remaining open PRs
# *          A. Gutierrez     08/06/2014    added query for finding objects differences between baselines
# *          A. Gutierrez     08/11/2014    added query for finding objects id(s)
# *          A. Gutierrez     08/12/2014    added query for finding objects id's usage
# *          A. Gutierrez     09/03/2014    update to include component changed in merger tracker
# *          A. Gutierrez     09/03/2014    update for the move form generator
# *          A. Gutierrez     09/30/2014    migrating ETP queries to its own class
# *          A. Gutierrez     11/04/2014    added functionality to query_user_workload
# *          A. Gutierrez     11/06/2014    added functionality to query_released_history
# *          A. Gutierrez     11/27/2014    added query_task_name_list and get_free_string_list
# *          A. Gutierrez     01/07/2015    Dummy run method. Will use the one provided by a session handler
# *          A. Gutierrez     01/08/2015    cleaning code
# *          A. Gutierrez     04/22/2015    Adding CSP, NAD class
# ******************************************************************************

import os
import subprocess

from cmlib.util.util import cs_ccm_dpk_port


class synergy_commands:
    """
    class for an object to handle synergy cli queries and obtain synergy and change synergy data
    """

    def __init__(self, aDb_id, aSynergy_id):
        self.iDb_id = aDb_id
        self.iSynergy_id = aSynergy_id
        print("Setting queries for {0}".format(aDb_id))

        query_class_name = "cmlib.synergy.query.SynergyQuery_{0}".format(aDb_id)
        class_name_elements = query_class_name.split('.')
        module_name = ".".join(class_name_elements[:-1])
        query_class = __import__(module_name)
        for component in class_name_elements[1:]:
            query_class = getattr(query_class, component)

        self.project_queries = query_class(self)

        home = os.path.expanduser("~")
        self.ccmrc = os.path.join(home, '.ccmrc')
        self.ccmrc_bk = self.ccmrc + '_bk'
        self.restricted_hosts_dbs = ['wetp051x.we.de.conti.de', 'wetp052x.we.de.conti.de', 'wetp055x.we.de.conti.de']

    def handle_command(self, aCommand):
        """
        handles the execution of a command or a query in synergy
        """

        cmd_output = ""
        try:
            print("-> QUERY: " + aCommand)
            cmd_output = subprocess.check_output(aCommand, shell=True, universal_newlines=True)
        except:
            print("\t...command <" + aCommand + "> returned status different to 0.")
        return cmd_output

    def query_session_status(self):
        """
        returns the status of the synergy sessions or the command only
        """

        cmd = "ccm status"
        return self.handle_command(cmd)

    def rename_ccmrc(self):
        if os.path.exists(self.ccmrc) and self.iSynergy_host not in self.restricted_hosts_dbs:
            print("ccmrc file exists, renaming...")
            os.rename(self.ccmrc, self.ccmrc_bk)

    def rollback_ccmrc(self):
        if os.path.exists(self.ccmrc_bk) and self.iSynergy_host not in self.restricted_hosts_dbs:
            print("ccmrc_bk file exists, renaming...")
            os.rename(self.ccmrc_bk, self.ccmrc)

    def session_start(self, aSynergy_host, aSynergy_db):
        """
        returns the status of the synergy sessions
        """

        self.iSynergy_db = aSynergy_db
        self.iSynergy_host = aSynergy_host
        self.rename_ccmrc()

        cmd = "ccm start -nogui -s http://" + aSynergy_host + ":" + str(cs_ccm_dpk_port) + " -d " + aSynergy_db
        self.handle_command(cmd)

    def session_stop(self):
        """
        stops the synergy sessions
        """

        self.rollback_ccmrc()
        cmd = "ccm stop"
        return_value = self.handle_command(cmd)
        return return_value

    def __getattr__(self, name):
        """
        redirect the function call to the project_query object method
        """

        func = getattr(self.project_queries, name)

        #		def method(*args):
        #			argument_list=[]
        #			if (args):
        #				print(str(args))
        return func
