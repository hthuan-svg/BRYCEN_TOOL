package analytics

import rego.v1

import data.utils

# input: {
#     "scope": <"view"> or null,
#     "auth": {
#         "user": {
#             "id": <num>,
#             "privilege": <"admin"|"user"|"worker"> or null,
#             "has_analytics_access": <true|false>
#         },
#         "organization": {
#             "id": <num>,
#             "owner": {
#                 "id": <num>
#             },
#             "user": {
#                 "role": <"owner"|"maintainer"|"supervisor"|"worker"> or null
#             }
#         } or null,
#     },
# }

default allow := false

# Company policy: analytics is open to superusers (privilege "admin") and to
# any user with the "Has access to analytics" profile flag.
allow if {
    input.auth.user.privilege == "admin"
}

allow if {
    input.auth.user.has_analytics_access
}
