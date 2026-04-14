import os
import re

from cmlib.documents.metrics.metrics import MetricsDocument
from cmlib.metrics.metrics import Metrics
from cmlib.util import sanitize


class ETPMetricsDocument(MetricsDocument):
    def __init__(self, aFileTemplate, aRelease, aBaseline, build_log, aPreviousBaseline=None, a_title=None,
                 aInsertFooter=False, aInsertSignature=False):
        super(ETPMetricsDocument, self).__init__(aFileTemplate, aRelease, aBaseline, build_log, a_title, aInsertFooter,
                                                 aInsertSignature)

        self.iPreviousBaseline = aPreviousBaseline
        self.iMetricsResult = self.load_metrics()

        if self.iPreviousBaseline and self.iMetricsResult:
            self.load_previous_memory_usage()

        self.fill_memory_usage()
        self.inject_memory_usage()

    def load_metrics(self):
        results = []
        metrics_result = None
        buildloglines = self.build_log.splitlines()
        for n, line in enumerate(buildloglines):
            if re.search('Total RAM:\s+\d+', line):
                ram = sanitize.sanitizeString(buildloglines[n].split(':')[-1])
                flash = sanitize.sanitizeString(buildloglines[n + 1].split(':')[-1])
                results.append([ram, flash])
                print("APPENDING: [ram: {0} flash: {1}]".format(ram, flash))

        if results:
            boot_ram, boot_flash = results[0]
            result_ram, result_flash = results[-1]
            metrics_result = Metrics(result_ram, result_flash, boot_ram, boot_flash)

        return metrics_result

    def load_previous_memory_usage(self):
        baseline = self.iPreviousBaseline
        dic_previous = dict()
        metrics_result = self.iMetricsResult
        previous_metrics_file = os.path.join(self.base_doc_dir(baseline), r"{0}_METRICS.html".format(baseline))
        try:
            with open(previous_metrics_file) as previous_metrics:
                previous_metrics_text = previous_metrics.read()
                previous_metrics_lines = previous_metrics_text.splitlines()
                for n, line in enumerate(previous_metrics_lines):
                    re_search = re.search("<!-- (\w+)=(\d+) -->", line)
                    if re_search:
                        var_name = re_search.group(1)
                        var_value = int(re_search.group(2))
                        dic_previous.update({var_name: var_value})
        except FileNotFoundError as fnfe:
            print(fnfe)

        metrics_result.set_delta(dic_previous)

    def fill_memory_usage(self):
        """

        :type self: None
        """
        metrics_text = "No metrics found"
        metrics_result = self.iMetricsResult

        if metrics_result:
            metrics_text = r"""
            <div>
                <div style="float: left;">
                    <table style="width: 400px">
                        <thead style="color:white">
                            <tr>
                                <th colspan="2">BUILD METRICS [{baseline}]</th>
                            </tr>
                        </thead>
                        <tbody>
                                {0}
                        </tbody>
                    </table>
                </div>
                    <br/>
                <div style="float: right;">
                    <table style="width: 400px">
                        <thead style="color:white">
                            <tr>
                                <th colspan="2">BOOT BUILD METRICS [{baseline}]</th>
                            </tr>
                        </thead>
                        <tbody>
                                {1}
                        </tbody>
                    </table>
                </div>
            </div>
            """

            row_boot = """
                <tr class="odd" style="text-align:center"><td colspan="2">RAM</td></tr>
                <tr><td>App RAM</td>        <td>{boot_ram}</td></tr>
                <tr><td>RAM % Free</td>     <td>{boot_ram_free}</td></tr>

                <tr class="odd" style="text-align:center"><td colspan="2">FLASH</td></tr>
                <tr><td>App Flash</td>      <td>{boot_flash}</td></tr>
                <tr><td>Flash % Free</td>   <td>{boot_flash_free}</td></tr>
             """

            row = """
                <tr class="odd" style="text-align:center"><td colspan="2">RAM</td></tr>
                <tr><td>App RAM</td>            <td>{ram}</td></tr>
                <tr><td>Stack RAM</td>          <td>{stack_size}</td></tr>
                <tr><td>Total RAM</td>          <td>{total_ram}</td></tr>
                <tr><td>RAM % Free</td>         <td>{ram_free}</td></tr>

                <tr class="odd" style="text-align:center"><td colspan="2">FLASH</td></tr>
                <tr><td>App Flash</td>          <td>{flash}</td></tr>
                <tr><td>FBL Flash</td>          <td>{fbl_flash}</td></tr>
                <tr><td>HW Test Code Flash</td> <td>{hw_test_code_flash}</td></tr>
                <tr><td>Total Flash</td>        <td>{total_flash}</td></tr>
                <tr><td>Flash % Free</td>       <td>{flash_free}</td></tr>
            """

            row_boot = row_boot.format(boot_ram=metrics_result.boot_ram,
                                       boot_ram_free=metrics_result.boot_ram_free,
                                       boot_flash=metrics_result.boot_flash,
                                       boot_flash_free=metrics_result.boot_flash_free)

            row_boot = row_boot.replace('<!-- BOOT_RAM_ARROW -->', self.get_arrow(metrics_result.delta_boot_ram))
            row_boot = row_boot.replace('<!-- BOOT_FLASH_ARROW -->', self.get_arrow(metrics_result.delta_boot_flash))

            row_result = row.format(ram=metrics_result.ram, stack_size=metrics_result.stack_size,
                                    total_ram=metrics_result.total_ram, ram_free=metrics_result.ram_free,
                                    flash=metrics_result.flash, fbl_flash=metrics_result.fbl_flash,
                                    hw_test_code_flash=metrics_result.hw_test_code_flash,
                                    total_flash=metrics_result.total_flash, flash_free=metrics_result.flash_free)

            row_result = row_result.replace('<!-- RAM_ARROW -->', self.get_arrow(metrics_result.delta_ram))
            row_result = row_result.replace('<!-- FLASH_ARROW -->', self.get_arrow(metrics_result.delta_flash))

            metrics_text = metrics_text.format(row_result, row_boot, baseline=self.iBaseline)

        self.insert_text(self.insertion_point, metrics_text)

    def inject_memory_usage(self):
        # Como se calculi el delta
        metrics_result = self.iMetricsResult
        comment_tag = '<!-- {tag}={value} -->\r\n'
        if metrics_result:
            dict_values = metrics_result.get_as_dict()
            inject_text = ''.join(comment_tag.format(tag=tag, value=value) for tag, value in dict_values.items())
            self.insert_text(self.insertion_point, inject_text)