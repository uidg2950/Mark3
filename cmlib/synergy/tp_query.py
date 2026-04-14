#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     tp_query.py
# * 
# *   Description:  This python file provides the classes needed ETP's queries at synergy and rational change
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *			 A. Gutierrez     11/12/2014	Init version, created from etp_query.py
# *		     A. Gutierrez	  11/27/2014	added query_task_name_list and get_free_string_list
# *		     A. Gutierrez	  12/01/2014	updated query logic for query_solved_pr and query_open_pr
# *		     A. Gutierrez	  01/05/2015	updated to inherit main query class
# *          A. Gutierrez     01/07/2015    run command to call session handler method instead
# *          A. Gutierrez     01/08/2015    cleaning code
# ******************************************************************************

import shutil
import sys
import cmd
import os
import subprocess
import threading
from cmlib.synergy.synergy_query import *


########################################################################################################
#                                                                                                      #
#	SynergyQueryTPDpk                                                                                  #
#	class for an object to run synergy cli queryies for TP_Dpk                                         #
#                                                                                                      #
########################################################################################################
class SynergyQuery_TP_Dpk(SynergyQuery):
	"""
	class for an object to run synergy cli queryies
	"""

	def __init__(self, aSessionHandler):
		self.iSessionHandler= aSessionHandler


	def run(self, aCommand):
		"""
		run the command by the session handler
		"""

		return self.iSessionHandler.handle_command(aCommand)


	def query_free_string_bl(self, aBaseline):
		"""
		run query for free_string_b where free_string_c matches baseline
		"""

		free_str_cmd= "ccm query \"free_string_c match '*{0}*'\" -u -f \"%displayname || %free_string_a || %free_string_b || %free_string_c\"".format(aBaseline)

		return self.run(free_str_cmd)
