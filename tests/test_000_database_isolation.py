"""Discovery bootstrap: keep test state out of the local Veyro database.

``unittest discover -s tests`` imports matching modules in lexical order.
This module runs first, before application modules import and initialize the
database, so rate-limit counters and immutable audit records are fresh for
each suite invocation.
"""

from tests._database_isolation import activate_test_database


activate_test_database()
