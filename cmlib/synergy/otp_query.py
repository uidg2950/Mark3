#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2014 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     otp_query.py
# * 
# *   Description:  This python file provides the classes needed OTP's queries at synergy and rational change
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Gutierrez     09/30/2014    Init version
# ******************************************************************************

import shutil
import sys
import cmd
import os
import subprocess
import threading
from cmlib.synergy.synergy_query import *


########################################################################################################
# #
#   SynergyQueryOTPDpk                                                                                 #
#   class for an object to run synergy cli queries for OTP_Dpk                                        #
#                                                                                                      #
########################################################################################################
class SynergyQuery_OTP_Dpk(SynergyQuery):
    """
    class for an object to run synergy cli queryies
    """

    def __init__(self, aSessionHandler):
        self.iSessionHandler = aSessionHandler

    def run(self, aCommand):
        """
        run the command by the session handler
        """
        return self.iSessionHandler.handle_command(aCommand)

    def query_free_string_bl(self, aBaseline):
        """
        run query for free_string_b where free_string_c matches baseline
        """
        free_str_cmd = r"""ccm query "free_string_c match '*{0}*'" -u -f "%displayname || %free_string_a || %free_string_b || %free_string_c" """.format(
            aBaseline)
        return self.run(free_str_cmd)
