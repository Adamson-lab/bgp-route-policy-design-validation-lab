terraform {
  required_version = ">= 1.6.0"
}

module "peer" {
  source    = "../../modules/bgp-peer-group"
  policy_id = "pol-los-edge-65101"
  peer_asn  = 65101
  peer_role = "edge-ingress"
}

module "filter" {
  source        = "../../modules/route-filter-policy"
  policy_action = "permit-local-pref"
  local_pref    = 200
  med           = 50
}

output "bgp_policy_lab_summary" {
  value = "${module.peer.bgp_peer_binding} | ${module.filter.bgp_attribute_binding}"
}
