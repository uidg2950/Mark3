#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     Ford_query.py
# * 
# *   Description:  This python file provides the classes needed Ford's queries at synergy and rational change
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *          A. Quintero      04/22/2014    Init version
# ******************************************************************************

from cmlib.synergy.synergy_query import *


########################################################################################################
# #
#   SynergyQueryCSPDpk                                                                                 #
#   class for an object to run synergy cli queries for Ford_Dpk                                        #
#                                                                                                      #
########################################################################################################
class SynergyQuery_Ford_Dpk(SynergyQuery):
    """
    class for an object to run synergy cli queries
    """

    def __init__(self, aSessionHandler):
        self.iSessionHandler = aSessionHandler

    def run(self, aCommand):
        """
        run the command by the session handler
        """
        return self.iSessionHandler.handle_command(aCommand)

