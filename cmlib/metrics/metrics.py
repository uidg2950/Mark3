#!/usr/bin/python
# ******************************************************************************
# * 
# *   (c) 2013-2015 Continental Automotive Systems, Inc., all rights reserved
# * 
# *   All material contained herein is CONTINENTAL CONFIDENTIAL and PROPRIETARY.
# *   Any reproduction of this material without written consent from 
# *   Continental Automotive Systems, Inc. is strictly forbidden.                                  
# *   
# *   Filename:     metrics.py
# * 
# *   Description:  This file provides the basic class definition for the metrics objects
# *
# *   Revision History:
# * 
# *   CQ#    Author           Date          Description of Change(s)
# *   -----  -------------    ----------    ------------------------------------------
# *         A. Quintero      04/14/2015     init version
# ******************************************************************************
from cmlib.util import util
from cmlib.util.util import warning

class Metrics(object):

    def __init__(self, ram, flash, boot_ram, boot_flash):
        # defaults
        self.delta_ram = None          # Related to total ram
        self.delta_flash = None        # Related to total flash
        self.delta_boot_ram = None     # Related to boot_ram
        self.delta_boot_flash = None   # Related to boot_flash

        # Parse input
        self.ram = int(ram)
        self.flash = int(flash)
        self.boot_ram = int(boot_ram)
        self.boot_flash = int(boot_flash)

        # Load from the util file
        self.max_ram = util.metrics_usage['max_ram']
        self.max_flash = util.metrics_usage['max_flash']
        self.fbl_flash = util.metrics_usage['fbl_flash']
        self.stack_size = util.metrics_usage['stack_size']
        self.hw_test_code_flash = util.metrics_usage['hw_test_code_flash']

    @property
    def total_ram(self):
        return self.ram + self.stack_size

    @property
    def total_flash(self):
        return self.flash + self.fbl_flash + self.hw_test_code_flash

    @property
    def ram_free(self):
        if self.delta_ram is not None and self.delta_ram != 0:
            return "{0:.2f}% <!-- RAM_ARROW --> [{1:+.2f}%]".format(self.calculate_ram_free(self.total_ram), self.delta_ram)
        else:
            return "{0:.2f}%".format(self.calculate_ram_free(self.total_ram))

    @property
    def flash_free(self):
        if self.delta_flash is not None and self.delta_flash != 0:
            return "{0:.2f}% <!-- FLASH_ARROW --> [{1:+.2f}%]".format(self.calculate_flash_free(self.total_flash), self.delta_flash)
        else:
            return "{0:.2f}%".format(self.calculate_flash_free(self.total_flash))

    @property
    def boot_ram_free(self):
        if self.delta_boot_ram is not None and self.delta_boot_ram != 0:
            return "{0:.2f}% <!-- BOOT_RAM_ARROW --> [{1:+.2f}%]".format(self.calculate_boot_ram_free(self.boot_ram), self.delta_boot_ram)
        else:
            return "{0:.2f}%".format(self.calculate_boot_ram_free(self.boot_ram))

    @property
    def boot_flash_free(self):
        if self.delta_boot_flash is not None and self.delta_boot_flash:
            return "{0:.2f}% <!-- BOOT_FLASH_ARROW --> [{1:+.2f}%]".format(self.calculate_boot_flash_free(self.boot_flash), self.delta_boot_flash)
        else:
            return "{0:.2f}%".format(self.calculate_boot_flash_free(self.boot_flash))

    def calculate_ram_free(self, ram):
        if self.max_ram > 0:
            return (self.max_ram - ram) / self.max_ram * 100
        else:
            warning("ram is currently set to 0")
            return -1

    def calculate_flash_free(self, flash):
        if self.max_flash > 0:
            return (self.max_flash - flash) / self.max_flash * 100
        else:
            warning("flash is currently set to 0")
            return -1

    def calculate_boot_ram_free(self, boot_ram):
        if self.max_ram > 0:
            return (self.max_ram - self.stack_size - boot_ram) / self.max_ram * 100
        else:
            warning("max_ram is currently set to 0")
            return -1

    def calculate_boot_flash_free(self, boot_flash):
        if self.fbl_flash > 0:
            return(self.fbl_flash - boot_flash) / self.fbl_flash * 100
        else:
            warning("fbl_flash is currently set to 0")
            return -1

    def get_as_dict(self):
        return dict(total_ram=self.total_ram, total_flash=self.total_flash,
                    boot_ram=self.boot_ram, boot_flash=self.boot_flash)

    def set_delta(self, previous_values: dict):
        try:
            previous_boot_ram = previous_values['boot_ram']
            previous_boot_flash = previous_values['boot_flash']
            previous_total_ram = previous_values['total_ram']
            previous_total_flash = previous_values['total_flash']

            self.delta_ram = self.calculate_ram_free(self.total_ram) - self.calculate_ram_free(previous_total_ram)
            self.delta_flash = self.calculate_flash_free(self.total_flash) - self.calculate_flash_free(previous_total_flash)

            self.delta_boot_ram = self.calculate_boot_ram_free(self.boot_ram) - self.calculate_boot_ram_free(previous_boot_ram)
            self.delta_boot_flash = self.calculate_boot_flash_free(self.boot_flash) - self.calculate_boot_flash_free(previous_boot_flash)
        except KeyError:
            warning("Not previous information found")
            self.delta_ram = 0
            self.delta_flash = 0
            self.delta_boot_ram = 0
            self.delta_boot_flash = 0
