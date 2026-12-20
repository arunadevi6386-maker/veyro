"""Bounded process-local idempotency for local chat submissions.

Scope is account + client UUID + payload digest. In-progress entries are never
evicted; completed receipts expire after 15 minutes. No user content is logged.
"""
import threading
import time


class RequestReceipts:
    def __init__(self, limit=256, ttl=900, clock=time.monotonic):
        self.limit, self.ttl, self.clock = limit, ttl, clock
        self.entries = {}
        self.lock = threading.Lock()

    def begin(self, owner, request_id, digest):
        key = (owner, request_id)
        with self.lock:
            now = self.clock()
            self.entries = {k: v for k, v in self.entries.items() if v[2] is None or now-v[0] < self.ttl}
            prior = self.entries.get(key)
            if prior:
                if prior[1] != digest: raise ValueError('This request identifier was already used for different input.')
                return False, prior[2]
            if len(self.entries) >= self.limit:
                done = [k for k, v in self.entries.items() if v[2] is not None]
                if not done: raise ValueError('Too many requests are in progress. Please wait.')
                del self.entries[done[0]]
            self.entries[key] = (now, digest, None)
            return True, None

    def finish(self, key, result=None):
        with self.lock:
            prior = self.entries.get(key)
            if prior:
                if result is None: self.entries.pop(key, None)
                else: self.entries[key] = (self.clock(), prior[1], result)


receipts = RequestReceipts()
