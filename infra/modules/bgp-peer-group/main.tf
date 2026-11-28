output "bgp_peer_binding" {
  value = "${var.policy_id}:asn=${var.peer_asn}:role=${var.peer_role}"
}
