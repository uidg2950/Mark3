from cmlib.documents.metrics.metrics import MetricsDocument
from cmlib.util.time import milliseconds_to_str


class OTPMetricsDocument(MetricsDocument):
    def __init__(self, aFileTemplate, aRelease, aBaseline, build_log, a_title=None, aInsertFooter=False, aInsertSignature=False):
        super(OTPMetricsDocument, self).__init__(aFileTemplate, aRelease, aBaseline, build_log, a_title, aInsertFooter, aInsertSignature)
        self.fill_build_info()
        self.fill_stage_view()

    def fill_build_info(self):
        if self.build_info:
            list_elements = []
            unsorted_list_template = """<br />
                <ul style="list-style-type:none">
                    {list_elements}
                </ul>"""
            list_element_template = '<li> <img src="{image}" /> {} </li>'

            # Build starter
            try:
                build_starter = self.build_info['actions'][0]['causes'][0]['shortDescription']
            except KeyError:
                build_starter = 'Unknown'
            list_elements.append(list_element_template.format(build_starter, image=self.images['clock']))
            # END: build starter

            if self.build_estimated_time > -1:
                s_build_time = milliseconds_to_str(self.build_estimated_time)
                s_build_time = "Build average time: " + s_build_time
            else:
                s_build_time = 'N/A'
            list_elements.append(list_element_template.format(s_build_time, image=self.images['clock']))

            # Form the final list
            list_elements_str = '\n'.join(list_elements)
            inject_text = unsorted_list_template.format(list_elements=list_elements_str)
            self.insert_text(self.insertion_point, inject_text)
        else:
            print('No build_info available')

    def fill_stage_view(self):
        """Fetches a view with the stages steps

        :return:
        """
        job_config = self.job_config
        build_stages = job_config.get_build_stages(build_number=self.build_number)

        if build_stages:
            total_stages = len(build_stages)
            # We need to extract three pieces of information
            #  1) id
            #  2) name
            #  3) duration
            stage_ids = [s['id'] for s in build_stages]
            stage_names = [s['displayName'] for s in build_stages]
            stage_results = [s['result'] for s in build_stages]
            stage_durations = [milliseconds_to_str(int(s['durationInMillis']), display_in_minutes=True) for s in build_stages]

            overall_result = 'FAILED' if any(result == 'FAILED' for result in stage_results) else 'SUCCESS'
            columns_group = '<col class="stage-group">' * total_stages
            # Remove the bg to skip the generic template CSS
            columns_name = ''.join("""<th style="background-color:rgba(0,0,0,0);text-align: center;">{}</th>\n""".format(name) for name in stage_names)

            cell_duration_template = """<td class="stage-cell {0}"><div class="cell-color"><div class="stage-wrapper"><div class="duration"><span>{1}</span></div></div></div></td>\n"""
            cell_duration = ''.join(cell_duration_template.format(result, duration) for (result, duration) in zip(stage_results, stage_durations))

            stage_view_template = """
                <div id="main-panel" class="fullscreen">
                    <div class="pipeline-staged" style="padding: 0 0 0 0;">
                        <div id="pipeline-box">
                            <div class="table-box">
                                <div class="table-viewPort">
                                    <table class="jobsTable">
                                        <!-- This colgroup will help us with the even/odd colours -->
                                        <colgroup>
                                            {columns_group}
                                        </colgroup>
                                        <thead>
                                            <!-- Insert headers here -->
                                            <tr class="header">
                                                {columns_name}
                                            </tr>
                                        </thead>
                                        <tbody class="jobsTable">
                                            <tr class="job {overall_result}">
                                                {cell_duration}
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>"""
            stage_view_text = stage_view_template.format(columns_group=columns_group, columns_name=columns_name, cell_duration=cell_duration, overall_result=overall_result)
            self.insert_text(self.insertion_point, stage_view_text)
        else:
            print('No build_stages available')