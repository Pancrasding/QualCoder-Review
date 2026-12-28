"""Public Review release. Upstream project and database versions are independent."""
import re

VERSION = "1.1.2"
TAG = "v" + VERSION
TITLE = "QualCoder Review " + VERSION
REPOSITORY = "Pancrasding/QualCoder-Review"


def release_number(tag):
    """Compare integer parts, ignoring tags from the legacy upstream-based scheme."""
    if not re.fullmatch(r"v[0-9]+\.[0-9]+(?:\.[0-9]+)?", tag):
        return None
    parts = tuple(map(int, tag[1:].split(".")))
    return parts + (0,) * (3 - len(parts))


if __name__ == "__main__":
    print(TAG)
