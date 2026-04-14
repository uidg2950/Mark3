from time import gmtime, strftime


class Build(object):
    def __init__(self, attrs):
        self.id = None
        self.name = None
        self.date = None
        self.keepit = None

        for key, value in attrs.items():
            setattr(self, key, value)

        self.long_date = self.date

    @property
    def long_date(self):
        return self._long_date

    @long_date.setter
    def long_date(self, value):
        # localtime requires seconds, KW returns milliseconds
        self._long_date = strftime('%A, %d. %B %Y %I:%M%p', gmtime(value/1000.))

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '---{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=lambda attr: len(attr))
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]

        return header + '\n'.join(string) + '\n'
