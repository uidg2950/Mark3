import os
import platform

def creation_date(path_to_file):
    """
    Try to get the date that a file was created, falling back to when it was
    last modified if that isn't possible.
    See http://stackoverflow.com/a/39501288/1709587 for explanation.
    """
    if platform.system() == 'Windows':
        return os.path.getctime(path_to_file)
    else:
        stat = os.stat(path_to_file)
        try:
            return stat.st_birthtime
        except AttributeError:
            # We're probably on Linux. No easy way to get creation dates here,
            # so we'll settle for when its content was last modified.
            return stat.st_mtime


def sort_older_timestamp(directory):
    """

    :return:
    :param directory:
    :return:
    """
    try:
        older = min([creation_date(os.path.join(directory, _)) for _ in os.listdir(directory) if not os.path.isdir(os.path.join(directory, _))])
    except ValueError:
        # no items found, retrieve the timestamp of the directory
        older = creation_date(directory)

    return older
