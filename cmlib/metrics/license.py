import os
import re
from datetime import datetime

from cmlib.util.date import creation_date


class LicenseMetric():
    """Converts from lmstat to objects definitions

    """

    def __init__(self, filename):
        """

        :param filename:
        """
        self.filename = os.path.realpath(filename)
        self.creation_date = None
        self.users = []
        self.feature = None

        remove_me = False

        if os.path.exists(filename):
            self.creation_date = creation_date(filename)
            with open(filename) as license_stats:
                content = license_stats.read()
                if re.search(r'Total of [1-9]\d* licenses in use', content):
                    # Check for features
                    # FIXME: if multiple features are used this might fail
                    match = re.search('Users of (\w+):', content)
                    if match:
                        feature = match.groups()
                        self.feature = feature[0]

                    users = re.findall('.*start.*', content)
                    for user in users:
                        license_user = LicenseUser(user)
                        self.users.append(license_user)
                else:
                    print('No usage found for {}, removing...'.format(filename))
                    remove_me = True
        else:
            raise BaseException("{} does not exist".format(filename))

        # There's no use for the file
        if remove_me:
            # FIXME: try-except
            os.remove(filename)

class LicenseUser():
    def __init__(self, line):
        """

        :param line: uidj5481 TMDZ809G TMDZ809G (v5.0201411) (RBVS127A/30119 9961), start Mon 10/30 7:58
        """
        # Sanitize
        line = line.strip()
        user_info = re.split(r'[\s,;]+', line, maxsplit=6)

        self.user = user_info[0]  # User name.
        self.user_host = user_info[1]  # Host where user is running.
        self.display = user_info[2]  # Display where user is running.
        self.version = user_info[3]  # Version of feature
        self.server_host = user_info[4]  # Host where license server system is running.
        self.port = user_info[4]  # TCP/IP port on server_host where license server system is running.
        self.handle = user_info[5]  # License handle.
        self.checkout_time = user_info[6]  # Time that this license was checked out.

        # Remove first token 'start'
        year = " {}".format(datetime.now().year)
        self.checkout_time = ' '.join(self.checkout_time.split()[1:])
        self.checkout_time = datetime.strptime(self.checkout_time + year, '%a %m/%d %H:%M %Y')
