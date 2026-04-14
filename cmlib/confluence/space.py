from cmlib.confluence.generic import Generic


class Space(Generic):
    def __init__(self, attrs):
        self.id = None
        self.key = None
        self.name = None
        self.type = None
        Generic.__init__(self, attrs)