class JobConfigBranches(object):
    def __init__(self, revisions=[]):
        self.revisions = revisions

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=lambda attr: len(attr))
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'