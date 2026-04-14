class Module(object):
    def __init__(self, attrs):
        self.name = attrs["name"]
        self.allowAll = attrs["allowAll"]
        self.paths = attrs["paths"]

    def __str__(self):
        return "Name: {0} \t\t Paths: {2}".format(self.name, self.allowAll, self.paths)

    def __lt__(self, other):
        return self.name < other.name

    def __gt__(self, other):
        return self.name > other.name

    def __eq__(self, other):
        return self.name == other.name

    def __le__(self, other):
        return self.name <= other.name

    def __ge__(self, other):
        return self.name >= other.name

    def __ne__(self, other):
        return self.name != other.name
