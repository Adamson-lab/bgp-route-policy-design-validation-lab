package bgp.policy

import rego.v1

default allow := false

allow if {
	input.peer_role in {"edge-ingress", "transit-core", "customer-peering"}
	input.policy_action in {"permit-local-pref", "prepend-as-path", "deny-bogon"}
	input.peer_asn >= 1
	input.peer_asn <= 4294967294
	input.local_pref >= 10
	input.local_pref <= 500
	input.med >= 0
	input.med <= 4294967295
}
