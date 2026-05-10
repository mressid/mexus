import re
_tools = []

def regex(text: str, pattern: str, flags: int):
    """
    Tool to run regular experssion on string or text aka html for scraping for exmaple
    """
    pattern_object = re.compile(pattern, flags)
    return re.findall(pattern_object, text)


def get_tools():
    _tools.append(regex)
    return _tools;