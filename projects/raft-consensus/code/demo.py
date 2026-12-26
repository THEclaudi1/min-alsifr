"""خمس عقد: انتخاب، وأوامر، وسقوط القائد، وانتخاب جديد، والتحقق من الـ log."""
from raft import Cluster

print("=== cluster من خمس عقد، و10% من الرسائل تضيع ===")
c = Cluster(size=5, drop=0.1, seed=11)
c.run_for(1.5)
lead = c.leader()
print(f"\nالقائد: node{lead} | term={c.nodes[lead].term}")

print("\n=== نرسل ثلاثة أوامر ===")
for cmd in ["set x=1", "set y=2", "delete z"]:
    c.submit(cmd)
    print(f"submit {cmd} -> leader node{c.leader()}")

print("\nlog كل عقدة:")
for nid, node in c.nodes.items():
    print(f"  node{nid}: term={node.term} log={[e['command'] for e in node.log]} commit={node.commit_index}")

print("\nالأوامر المطبقة عند كل عقدة:", {nid: n.applied for nid, n in c.nodes.items()})

print(f"\n=== نُسقط القائد node{lead} ===")
c.alive.discard(lead)
c.run_for(2.0)
new_lead = c.leader()
print(f"القائد الجديد: node{new_lead} | term={c.nodes[new_lead].term}")
c.submit("set w=3")
c.run_for(0.5)

print("\nlog العقد الباقية:")
for nid in sorted(c.alive):
    node = c.nodes[nid]
    print(f"  node{nid}: log={[e['command'] for e in node.log]} commit={node.commit_index}")

logs = [tuple(e["command"] for e in c.nodes[nid].log) for nid in sorted(c.alive)]
print("\nهل الـ logs متطابقة؟", "نعم" if len(set(logs)) == 1 else f"لا: {set(logs)}")
print("الأوامر المطبقة النهائية:", {nid: c.nodes[nid].applied for nid in sorted(c.alive)})
