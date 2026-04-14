def milliseconds_to_str(milliseconds, display_in_minutes=False):
    seconds = milliseconds / 1000  # we lost milliseconds... who cares?

    if display_in_minutes:
        display_in_minutes = int(seconds // 60)
        s_minutes = "{} minutes(s)".format(display_in_minutes) if display_in_minutes > 0 else "< 0 minute(s)"
        return_value = "{}".format(s_minutes)
    else:
        hours = int(seconds // 3600)
        display_in_minutes = int((seconds - (hours * 3600)) // 60)
        seconds = int(seconds % (hours * 3600) % 60) if hours else int(seconds % 60)

        s_hours = "{} hour(s)".format(hours) if hours > 0 else ""
        s_minutes = "{} minutes(s)".format(display_in_minutes) if display_in_minutes > 0 else ""
        s_seconds = "{} second(s)".format(seconds) if seconds > 0 else ""
        return_value = "{} {} {}".format(s_hours, s_minutes, s_seconds)

    return return_value