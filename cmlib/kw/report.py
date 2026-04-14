import time
import os.path


class Report(object) :
    def __init__(self, attrs):
        self.rows = attrs["rows"]
        self.columns = attrs["columns"]
        self.data = attrs["data"]
        self.warning = attrs["warnings"]
        if self.warning:
            print(self.warning)

    def __str__(self):
        result = ""
        maxRowName = 0
        for r in self.rows :
            maxRowName = max(len(str(r)), maxRowName)
        maxRowName += 1
        header = ' ' * maxRowName
        colPosition = []
        for c in self.columns :
            colPosition.append(len(header) + len(str(r)))
            header += str(c) + ' '

        result += header + '\n'
        for x in range(len(self.rows)):
            rHead = ('%-' + str(maxRowName) + 's') % str(self.rows[x])
            for y in range(len(self.columns)):
               rHead += ('%' + str(len(str(self.columns[y]))) + 's') % str(self.data[x][y]) + ' '
            result += rHead + '\n'
        return result

    def sum_total(self) -> int:
        """sum of all data

        """
        total = 0
        for x in range(len(self.rows)):
            for y in range(len(self.columns)):
                total += int(self.data[x][y])

        return total

    def break_down_totals(self):
        """return the total of incident found along with the break_down info

        The format used is 'TOTAL | [ PART1:N1, PART2:N2]'
        """
        return_value = ""
        total = self.sum_total()
        return_value += " {0} |".format(total)
        if total > 0:
            return_value += " ["
            for x in range(len(self.rows)):
                sum_x = 0
                for y in range(len(self.columns)):
                    sum_x += int(self.data[x][y])
                if sum_x > 0:
                    rows_name = self.rows[x].name
                    return_value += "{0}: {1} ".format(rows_name[:3], sum_x)
            return_value += " ]"

        return return_value

