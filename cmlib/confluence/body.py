from cmlib.confluence.generic import Generic


class Body(Generic):
    def __init__(self, attrs):
        self.storage = None
        Generic.__init__(self, attrs)

class Storage(Generic):
    def __init__(self, attrs):
        self.value = None
        self.representation = None
        Generic.__init__(self, attrs)