from cmlib.documents.metrics.metrics_otp import OTPMetricsDocument


class CTPMetricsDocument(OTPMetricsDocument):
    def __init__(self, file_template, release_id, baseline, build_log, title=None, insert_footer=False, insert_signature=False):
        super(CTPMetricsDocument, self).__init__(file_template, release_id, baseline, build_log, title, insert_footer, insert_signature)