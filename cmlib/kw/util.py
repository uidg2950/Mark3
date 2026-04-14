#
#
# compatibility with linux host
import os

from cmlib.kw.key import Key
from cmlib.kw.report import Report
from cmlib.kw.module import Module
from cmlib.util.util import run_thread

misra_codes = (
    'MISRA.ASSIGN.OVERLAP',
    'MISRA.BASE.VIRTUAL.NOTVIRTUAL',
    'MISRA.BITFIELD.SIGNED',
    'MISRA.BITFIELD.SIGNED.UNNAMED',
    'MISRA.CTOR.DYNAMIC',
    'MISRA.CTOR.TRY.NON_STATIC',
    'MISRA.DECL.EXCPT.SPEC',
    'MISRA.DTOR.DYNAMIC',
    'MISRA.DTOR.THROW',
    'MISRA.FUNC.UNMATCHED.PARAMS',
    'MISRA.SIZEOF.SIDE_EFFECT',
    'MISRA.SPEC.ILL',
    'MISRA.STRINGS.CONCAT',
    'MISRA.TERMINATE',
    'MISRA.THROW.EMPTY',
    'MISRA.THROW.NULL',
    'MISRA.TRY.JUMP',
)

new_issues_raw = '''
            <!-- This section contains the raw information for JIRA tickets -->
            <div>
                <ul>
                    {raw_text}
                </ul>
            </div>
'''


def from_json(json_object):
    if 'rows' in json_object:
        return Report(json_object)
    if 'id' in json_object:
        return Key(json_object)
    if 'paths' in json_object:
        return Module(json_object)
    return json_object


def filter_new_issues(issue):
    return issue if issue.state in ['New'] else None


def filter_open_issues(issue):
    return issue if issue.state in ['New', 'Existing'] else None


def filter_fixed_issues(issue):
    return issue if issue.state in ['Fixed'] else None


def filter_klocwork_modules(module):
    """Telematics heuristics to filter KW modules
    Remove default module
    Remove 'ignore' PT module
    Remove modules using Uppercase

    :param module:
    :return:
    """
    return_value = None

    if module.name in ["*default*", 'ignore']:
        print('Skip {} module'.format(module.name))
    elif any([s.isupper() for s in module.name]):
        print('Skip {} module'.format(module.name))
    else:
        return_value = module

    return return_value


def translate_server(server):
    """ Retrieve the name and port for the server. In case the name is an alias try to get the FQDN

    @param server:
    @return:
    """
    host, port = server.split(":")

    if os.name == 'posix':
        for result in run_thread(['getent hosts {}'.format(host)]):
            _, names = result.strip().split(maxsplit=1)
            host = names.split()[0]

    return host, port