class Generic():
    def __init__(self, attrs):
        for key, value in attrs.items():
            setattr(self, key, value)

    def __str__(self):
        """compute the "informal" string representation of an object.

        :return: str
        """
        header = '-START--{0}:\n'.format(self.__class__)
        string = [None if att.startswith('_') else att for att in dir(self)]
        string = sorted(filter(None, string), key=lambda attr: len(attr))
        string = ['{0}: {1}'.format(att, getattr(self, att)) for att in string]
        trail  = '-END---{0}:\n'.format(self.__class__)

        return header + '\n'.join(string) + '\n' + trail


class Extensions(Generic):
    def __init__(self, attrs):
        Generic.__init__(self, attrs)