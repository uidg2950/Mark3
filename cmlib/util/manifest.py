import os
from cmlib.util.git import clone, update_remote


class Repository:

    def __init__(self, folder, name):
        workspace = os.path.realpath('.')

        self.folder = folder
        self.name = name
        self.url = ':'.join(['buic-scm', name])
        self.git_dir = os.path.join(workspace, folder, '.git')

    def download_manifest(self):
        clone(self.git_dir, self.folder, self.url)
        update_remote(self.git_dir)
