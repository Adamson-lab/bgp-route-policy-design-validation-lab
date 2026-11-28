from dataclasses import dataclass
import hashlib
import json
from typing import Any


@dataclass(frozen=True)
class BgpChainRecord:
    seq: int
    prev_hash: str
    event: str
    payload_json: str
    record_hash: str


def compute_bgp_hash(seq: int, prev_hash: str, event: str, payload_json: str) -> str:
    raw = f"{seq}|{prev_hash}|{event}|{payload_json}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class BgpAuditChain:
    def __init__(self) -> None:
        self._records: list[BgpChainRecord] = []

    def append(self, event: str, payload: dict[str, Any]) -> BgpChainRecord:
        seq = len(self._records) + 1
        prev_hash = self._records[-1].record_hash if self._records else "0" * 64
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        record_hash = compute_bgp_hash(seq, prev_hash, event, payload_json)
        rec = BgpChainRecord(
            seq=seq,
            prev_hash=prev_hash,
            event=event,
            payload_json=payload_json,
            record_hash=record_hash,
        )
        self._records.append(rec)
        return rec

    def verify(self) -> tuple[bool, str]:
        prev = "0" * 64
        for idx, rec in enumerate(self._records, start=1):
            if rec.seq != idx:
                return False, f"sequence gap at {idx}"
            if rec.prev_hash != prev:
                return False, f"prev_hash mismatch at seq {rec.seq}"
            expected = compute_bgp_hash(rec.seq, rec.prev_hash, rec.event, rec.payload_json)
            if expected != rec.record_hash:
                return False, f"hash mismatch at seq {rec.seq}"
            prev = rec.record_hash
        return True, "ok"

    def records(self) -> list[BgpChainRecord]:
        return list(self._records)
