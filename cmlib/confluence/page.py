from cmlib.confluence.generic import Generic


class Page(Generic):
    def __init__(self, attrs):
        self.extensions = None
        self.history = None
        self.id = None
        self.space = None
        self.status = None
        self.title = None
        self.type = None
        self.version = None

        Generic.__init__(self, attrs)


class Comment(Generic):
    def __init__(self, attrs):
        self.id = None
        self.type = None
        self.status = None
        self.title = None
        Generic.__init__(self, attrs)