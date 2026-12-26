"""Raft مبسّط: انتخاب قائد + replication للـ log + commit بالأغلبية."""
import heapq
import random


class Bus:
    """شبكة فيها تأخير وضياع للرسائل (لنختبر الحالات الصعبة)."""

    def __init__(self, rng, drop=0.0, min_delay=0.02, max_delay=0.08):
        self.rng = rng
        self.drop = drop
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.queue = []
        self.seq = 0
        self.sent = 0
        self.dropped = 0

    def send(self, msg, now):
        self.sent += 1
        if self.rng.random() < self.drop:
            self.dropped += 1
            return
        delay = self.rng.uniform(self.min_delay, self.max_delay)
        heapq.heappush(self.queue, (now + delay, self.seq, msg))
        self.seq += 1

    def deliver(self, now):
        while self.queue and self.queue[0][0] <= now:
            _, _, msg = heapq.heappop(self.queue)
            yield msg


class Node:
    def __init__(self, node_id, peers, bus, rng, verbose=True):
        self.id = node_id
        self.peers = [p for p in peers if p != node_id]
        self.bus = bus
        self.rng = rng
        self.applied = []                     # الأوامر التي طُبّقت في هذه العقدة
        self.verbose = verbose
        self.next_heartbeat = 0.0
        self.term = 0
        self.voted_for = None
        self.state = "follower"
        self.log = []                         # [{"term": t, "command": cmd}]
        self.commit_index = -1
        self.next_index = {}
        self.match_index = {}
        self.votes = set()
        self.deadline = 0
        self.reset_timer(0)

    def say(self, text):
        if self.verbose:
            print(f"  [node{self.id}] {text}")

    def reset_timer(self, now):
        self.deadline = now + self.rng.uniform(0.30, 0.60)

    def last_log_term(self):
        return self.log[-1]["term"] if self.log else 0

    # ---------- tick ----------
    def tick(self, now):
        if self.state == "leader":
            if now >= self.next_heartbeat:    # heartbeat حتى لا يبدأ التابعون انتخابًا
                self.next_heartbeat = now + 0.08
                self.broadcast_append(now)
        elif now >= self.deadline:
            self.start_election(now)

    def start_election(self, now):
        self.state = "candidate"
        self.term += 1
        self.voted_for = self.id
        self.votes = {self.id}
        self.reset_timer(now)
        self.say(f"بدأ انتخاب term={self.term}")
        for peer in self.peers:
            self.bus.send({"type": "RequestVote", "from": self.id, "to": peer,
                           "term": self.term, "last_index": len(self.log) - 1,
                           "last_term": self.last_log_term()}, now)

    def become_follower(self, term, now):
        if term > self.term:
            self.term = term
            self.voted_for = None
        self.state = "follower"
        self.reset_timer(now)

    def become_leader(self, now):
        self.state = "leader"
        self.next_heartbeat = now + 0.05
        self.say(f"أصبح قائدًا term={self.term}")
        for peer in self.peers:
            self.next_index[peer] = len(self.log)
            self.match_index[peer] = -1
        self.broadcast_append(now)

    # ---------- leader ----------
    def broadcast_append(self, now):
        for peer in self.peers:
            prev_index = self.next_index[peer] - 1
            prev_term = self.log[prev_index]["term"] if prev_index >= 0 else 0
            entries = self.log[self.next_index[peer]:]
            self.bus.send({"type": "AppendEntries", "from": self.id, "to": peer,
                           "term": self.term, "prev_index": prev_index,
                           "prev_term": prev_term, "entries": entries,
                           "leader_commit": self.commit_index}, now)

    def submit(self, command, now):
        if self.state != "leader":
            return False
        self.log.append({"term": self.term, "command": command})
        self.say(f"أضاف command {command} في index {len(self.log) - 1}")
        self.broadcast_append(now)
        return True

    def advance_commit(self):
        for index in range(len(self.log) - 1, self.commit_index, -1):
            if self.log[index]["term"] != self.term:
                continue                      # لا نأتمن entries من terms قديمة
            replicated = 1 + sum(1 for p in self.peers if self.match_index.get(p, -1) >= index)
            if replicated > (len(self.peers) + 1) // 2:
                for i in range(self.commit_index + 1, index + 1):
                    self.applied.append(self.log[i]["command"])
                    self.say(f"commit index={i} {self.log[i]['command']}")
                self.commit_index = index
                break

    # ---------- receive ----------
    def receive(self, msg, now):
        if msg["term"] > self.term:
            self.become_follower(msg["term"], now)

        if msg["type"] == "RequestVote":
            up_to_date = (msg["last_term"], msg["last_index"]) >= (self.last_log_term(), len(self.log) - 1)
            granted = msg["term"] == self.term and self.voted_for in (None, msg["from"]) and up_to_date
            if granted:
                self.voted_for = msg["from"]
                self.reset_timer(now)
            self.bus.send({"type": "VoteReply", "from": self.id, "to": msg["from"],
                           "term": self.term, "granted": granted}, now)

        elif msg["type"] == "VoteReply":
            if self.state == "candidate" and msg["term"] == self.term and msg["granted"]:
                self.votes.add(msg["from"])
                if len(self.votes) > (len(self.peers) + 1) // 2:
                    self.become_leader(now)

        elif msg["type"] == "AppendEntries":
            if msg["term"] < self.term:
                self.bus.send({"type": "AppendReply", "from": self.id, "to": msg["from"],
                               "term": self.term, "success": False, "match_index": -1}, now)
                return
            self.state = "follower"
            self.reset_timer(now)
            prev_index = msg["prev_index"]
            if prev_index >= 0 and (prev_index >= len(self.log)
                                    or self.log[prev_index]["term"] != msg["prev_term"]):
                self.bus.send({"type": "AppendReply", "from": self.id, "to": msg["from"],
                               "term": self.term, "success": False,
                               "match_index": prev_index - 1}, now)
                return
            for offset, entry in enumerate(msg["entries"]):
                index = prev_index + 1 + offset
                if index < len(self.log) and self.log[index]["term"] != entry["term"]:
                    self.log = self.log[:index]        # تعارض: نحذف ما بعده
                if index >= len(self.log):
                    self.log.append(entry)
            if msg["leader_commit"] > self.commit_index:
                new_commit = min(msg["leader_commit"], len(self.log) - 1)
                for i in range(self.commit_index + 1, new_commit + 1):
                    self.applied.append(self.log[i]["command"])
                    self.say(f"commit index={i} {self.log[i]['command']}")
                self.commit_index = new_commit
            self.bus.send({"type": "AppendReply", "from": self.id, "to": msg["from"],
                           "term": self.term, "success": True,
                           "match_index": len(self.log) - 1}, now)

        elif msg["type"] == "AppendReply":
            if self.state != "leader" or msg["term"] != self.term:
                return
            peer = msg["from"]
            if msg["success"]:
                self.match_index[peer] = msg["match_index"]
                self.next_index[peer] = msg["match_index"] + 1
                self.advance_commit()
            else:
                self.next_index[peer] = max(0, msg["match_index"] + 1)
                prev_index = self.next_index[peer] - 1
                prev_term = self.log[prev_index]["term"] if prev_index >= 0 else 0
                self.bus.send({"type": "AppendEntries", "from": self.id, "to": peer,
                               "term": self.term, "prev_index": prev_index,
                               "prev_term": prev_term,
                               "entries": self.log[self.next_index[peer]:],
                               "leader_commit": self.commit_index}, now)


class Cluster:
    def __init__(self, size=5, drop=0.0, seed=7, verbose=True):
        self.rng = random.Random(seed)
        self.bus = Bus(self.rng, drop=drop)
        self.nodes = {i: Node(i, list(range(size)), self.bus, self.rng, verbose)
                      for i in range(size)}
        self.now = 0.0
        self.alive = set(self.nodes)

    def leader(self):
        leaders = [nid for nid in self.alive if self.nodes[nid].state == "leader"]
        return leaders[0] if len(leaders) == 1 else None

    def run_for(self, seconds, step=0.02):
        end = self.now + seconds
        while self.now < end:
            self.now += step
            for node in self.alive:
                self.nodes[node].tick(self.now)
            for msg in self.bus.deliver(self.now):
                if msg["to"] in self.alive and msg["from"] in self.alive:
                    self.nodes[msg["to"]].receive(msg, self.now)

    def submit(self, command):
        lead = self.leader()
        if lead is None:
            return False
        ok = self.nodes[lead].submit(command, self.now)
        self.run_for(0.3)
        return ok
