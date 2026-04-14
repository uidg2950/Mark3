class Key(object):
    def __init__(self, attrs) :
        self.id = attrs["id"]
        self.name = attrs["name"]

    def __str__(self):
        return "ID: {0:30} \t Name: {1}".format(self.id, self.name)