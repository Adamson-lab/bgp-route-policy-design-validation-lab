output "bgp_attribute_binding" {
  value = "${var.policy_action}:local_pref=${var.local_pref}:med=${var.med}"
}
