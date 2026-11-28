variable "policy_action" {
  type        = string
  description = "Policy action (permit-local-pref, prepend-as-path, deny-bogon)"
}

variable "local_pref" {
  type        = number
  description = "BGP LOCAL_PREF attribute (10..500)"
}

variable "med" {
  type        = number
  description = "BGP MULTI_EXIT_DISC metric"
}
