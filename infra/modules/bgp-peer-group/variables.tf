variable "policy_id" {
  type        = string
  description = "BGP policy identifier"
}

variable "peer_asn" {
  type        = number
  description = "BGP neighbor autonomous system number"
}

variable "peer_role" {
  type        = string
  description = "Peering role (edge-ingress, transit-core, customer-peering)"
}
