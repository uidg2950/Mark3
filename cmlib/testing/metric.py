import os
import glob
import configparser
import re
from statistics import mean

from cmlib.testing import filter_release_directories, filter_execution_directories
from cmlib.testing import valid_baseline_name, read_success_rate, smoke_and_sanity
from cmlib.util import docdir
from cmlib.util.date import sort_older_timestamp
from cmlib.util.util import publish_url, list_directories


class TestResultMetric:
    """

    """

    def __init__(self, release_directories, acceptance=True, only_release=False):
        """

        :param release_directories: list of possible candidates
        :param acceptance: Only check for Smoke and Sanity builds
        :param only_release: Set a filter to discard daily builds
        """
        self.releases = []
        self.domains = []
        self.release_directories = release_directories
        self.acceptance = acceptance
        self.only_release = only_release

        self.candidates = dict()
        self.test_success_parser = configparser.ConfigParser()
        self.execution_directories = []  # Keeps track of all the paths of the candidates found

    def __enter__(self):
        """

        :return:
        """
        release_directories = filter(filter_release_directories, self.release_directories)
        for release_directory in release_directories:
            release_id = os.path.basename(release_directory)
            print("Checking {}...".format(release_id))

            baseline_name = None

            # Check for the latest non PSV build which has rest results available
            baseline_directories = [_ for _ in os.listdir(release_directory) if os.path.isdir(os.path.join(release_directory, _))]
            baseline_directories = filter(lambda x: valid_baseline_name(x, self.only_release), baseline_directories)
            baseline_directories = [os.path.join(release_directory, _) for _ in baseline_directories]

            # Now we iterate through creation time in from newest and choose the one with at least one test result
            baseline_directories = sorted(baseline_directories, key=lambda directory: sort_older_timestamp(directory), reverse=True)

            for baseline_directory in baseline_directories:
                baseline_name = os.path.basename(baseline_directory)
                print("Checking baseline: {}...".format(baseline_name))

                # Insert release with the creation time of the baseline
                ctime = os.path.getmtime(baseline_directory)

                # Check if a directory test_report exists
                tests_directories = glob.glob(os.path.join(baseline_directory, 'test_reports*'))
                tests_directories = [_ for _ in tests_directories if os.path.isdir(_)]

                if tests_directories:
                    # Candidate found stick to it
                    print('Candidate found ', baseline_name)

                    if release_id not in self.releases:
                        self.releases.append(release_id)

                    if release_id not in self.candidates:
                        self.candidates.update({release_id: {}})
                    self.candidates[release_id].update({baseline_name: dict(updated=ctime)})

                    # With candidates in hand we can retrieve the domains available
                    for domain_directory in tests_directories:
                        domain_name = os.path.basename(domain_directory)
                        print("Checking {}...".format(domain_name))

                        domain = os.path.basename(domain_directory).replace('test_reports_', '')
                        self.candidates[release_id][baseline_name].update({domain: dict()})

                        test_levels_directories = list_directories(domain_directory)
                        if self.acceptance:
                            test_levels_directories = [_ for _ in test_levels_directories if os.path.basename(_) in smoke_and_sanity]
                        else:
                            test_levels_directories = [_ for _ in test_levels_directories if os.path.basename(_) not in smoke_and_sanity]

                        # TODO: check the directories present and filter based on the domains
                        for test_level_dir in test_levels_directories:
                            test_level = os.path.basename(test_level_dir)
                            print("Checking {}...".format(test_level_dir))
                            if os.path.exists(test_level_dir):
                                # Calculate latest execution
                                suite_level_suites = list_directories(test_level_dir)
                                for suite_level_suite in suite_level_suites:
                                    print("Checking suite_level: {}...".format(suite_level_suite))
                                    # Default values
                                    test_success_rate = -1

                                    # To calculate te1st success rate
                                    suite_level_executions = list_directories(suite_level_suite)
                                    suite_level_executions = filter(filter_execution_directories, suite_level_executions)
                                    suite_level_executions = sorted(suite_level_executions, key=lambda directory: sort_older_timestamp(directory), reverse=True)

                                    for suite_level_execution in suite_level_executions:
                                        # Value stored in the dictionary
                                        short_suite_level_suite = suite_level_suite

                                        execution_timestamp = os.path.basename(suite_level_execution)
                                        test_success_rate_file = os.path.join(suite_level_execution, 'test_success_rate.txt')
                                        if os.path.exists(test_success_rate_file):
                                            test_success_rate = read_success_rate(self.test_success_parser, test_success_rate_file)
                                        else:
                                            # Filter those directories starting with OB to give a final try
                                            bands = list(filter(lambda x: re.match(r'OB\d+', os.path.basename(x)), list_directories(suite_level_execution)))
                                            if bands:
                                                total_test_success_rate = []
                                                for band in bands:
                                                    test_success_rate = -1
                                                    band_execution = os.path.join(suite_level_execution, band)
                                                    test_success_rate_file = os.path.join(band_execution, 'test_success_rate.txt')
                                                    if os.path.exists(test_success_rate_file):
                                                        test_success_rate = read_success_rate(self.test_success_parser, test_success_rate_file)

                                                    if int(test_success_rate) > 0:
                                                        total_test_success_rate.append(test_success_rate)
                                                    else:
                                                        # If one failure is found, fail the whole thing
                                                        test_success_rate = -1
                                                        break
                                                else:
                                                    test_success_rate = mean(total_test_success_rate)
                                            else:
                                                print('No results available for: {}'.format(test_success_rate_file))

                                        # Clean trailing name of the suit, e.g.: TP_HIGH_SMOKE_
                                        if len(suite_level_suites) == 1:
                                            short_suite_level_suite = suite_level_suite.split('_', 3)[-1]

                                        # Create level for suite
                                        if short_suite_level_suite not in self.candidates[release_id][baseline_name][domain]:
                                            self.candidates[release_id][baseline_name][domain][short_suite_level_suite] = dict()

                                        # Create level per execution
                                        self.candidates[release_id][baseline_name][domain][short_suite_level_suite][execution_timestamp] = dict()

                                        # Add important values
                                        self.candidates[release_id][baseline_name][domain][short_suite_level_suite][execution_timestamp].update({'test_success_rate': test_success_rate})

                                        # Add the whole path to the results
                                        self.execution_directories.append(suite_level_execution)
                                        self.candidates[release_id][baseline_name][domain][short_suite_level_suite][execution_timestamp].update({'path': suite_level_execution})

                                        # Add url path
                                        trailing = 'documents' + suite_level_execution.replace(docdir, '')
                                        trailing = '/'.join(trailing.split(os.path.sep))  # normalize to url
                                        publish_address = "{publish_url}/{trailing}".format(publish_url=publish_url, trailing=trailing)
                                        self.candidates[release_id][baseline_name][domain][short_suite_level_suite][execution_timestamp].update({'publish_address': publish_address})
                                    # End suite_level_executions

                                    # We only document the domain if there are results available
                                    if (domain, test_level) not in self.domains:
                                        self.domains.append((domain, test_level))
                                    # End suite_level_executions
                                # End suite_level_suites
                            else:
                                print("Test level '{}/{}/{}/{}' does not exist".format(release_id, baseline_name, domain, test_level_dir))
                        # End test_levels_directories
                    break
                    # End candidate found!
                else:
                    print('Skipping candidate ', baseline_name)
            else:
                print('Not suitable candidates found for {}'.format(baseline_name))
            # end baseline_directories
        # end release_directories

        # Clean entries without tests or baselines available
        self.candidates = {key: value for key, value in self.candidates.items() if value is not None}

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """

        :param exc_type:
        :param exc_val:
        :param exc_tb:
        :return:
        """
        return self