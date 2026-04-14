class Report:
    """

    """

    def __init__(self, attrs):
        """

        :param attrs:
        """

        self.rows = attrs["rows"]
        self.columns = attrs["columns"]
        self.data = attrs["data"]

    def __str__(self):
        result = ""
        maxRowName = 0
        for r in self.rows:
            maxRowName = max(len(str(r)), maxRowName)
        maxRowName += 1
        header = ' ' * maxRowName
        colPosition = []
        for c in self.columns:
            colPosition.append(len(header) + len(str(r)))
            header += str(c) + ' '

        result += header + '\n'
        for release_id in self.rows:
            rHead = ('%-' + str(maxRowName) + 's') % release_id
            for domain, level in self.columns:
                data = ''
                suite = ''
                if release_id in self.data:
                    baseline_name = list(self.data[release_id].keys())[0]
                    if domain in self.data[release_id][baseline_name]:
                        for suite, test_result in self.data[release_id][baseline_name][domain].items():
                            data += suite + ':' + str(test_result) + ';'
                    else:
                        data = 'NA'
                else:
                    data = 'NA'
                rHead += ('%' + str(len(suite)) + 's') % data + ' '
            result += rHead + '\n'
        return result
