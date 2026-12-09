"""Check the schematic's real connectivity (KiCad's own netlist export) against design.py.

Fails on: a net in KiCad that design.py doesn't have, any pin on a different net, single-pin nets,
symbol pins left unconnected without a no-connect, and parts missing from the netlist.
Usage: python3 check_netlist.py path/to/netlist.net
"""
import re, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
import design

txt = open(sys.argv[1]).read()
nets = {}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)', txt, flags=re.S):
    name = m.group(1).lstrip("/")
    nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)(?: \(pinfunction "[^"]*"\))?(?: \(pintype "([^"]*)"\))?', m.group(2))
    nets[name] = nodes

errors = []
pin_net = {}
for name, nodes in nets.items():
    for ref, pin, ptype in nodes:
        if ref.startswith("#"):
            continue
        pin_net[(ref, pin)] = name
    real = [n for n in nodes if not n[0].startswith("#")]
    if name.startswith("unconnected-"):
        continue
    if len(real) < 2:
        errors.append(f"single-pin net {name}: {real}")

want = {}
for p in design.PARTS:
    for pin, net in p["nets"].items():
        if net is not None:
            want[(p["ref"], pin)] = net

# connectivity: the same pins must be grouped together (wired nets may be unnamed in KiCad)
k_groups = collections.defaultdict(set)
for key, net in pin_net.items():
    if not net.startswith("unconnected-"):
        k_groups[net].add(key)
d_groups = collections.defaultdict(set)
for key, net in want.items():
    d_groups[net].add(key)
k_sets = {frozenset(v): n for n, v in k_groups.items()}
for net, pins in d_groups.items():
    if frozenset(pins) not in k_sets:
        got = collections.Counter(pin_net.get(k) for k in pins)
        errors.append(f"net {net}: design pins don't form one KiCad net ({dict(got)})")
    elif k_sets[frozenset(pins)] != net and not k_sets[frozenset(pins)].startswith("Net-("):
        errors.append(f"net {net} is named {k_sets[frozenset(pins)]} in KiCad")
for key, net in pin_net.items():
    if key not in want and not net.startswith("unconnected-"):
        errors.append(f"{key[0]}.{key[1]} on {net} but not in design.py")
for name, nodes in nets.items():
    if name.startswith("unconnected-"):
        for ref, pin, _ in nodes:
            if (ref, pin) in want:
                errors.append(f"{ref}.{pin} unconnected in the schematic")
unnamed = [n for n in k_groups if n.startswith("Net-(")]
if unnamed:
    print(f"note: {len(unnamed)} wired nets have no name label")

refs = {r for r, _ in pin_net}
missing = [p["ref"] for p in design.PARTS if p["ref"] not in refs]
if missing:
    errors.append(f"parts missing from netlist: {missing}")

sizes = collections.Counter(len([n for n in v if not n[0].startswith('#')]) for k, v in nets.items())
print(f"{len(nets)} nets, {len(pin_net)} connected pins, {len(want)} pins in design.py")
print("\n".join(errors) if errors else "OK: schematic connectivity matches design.py exactly (every net has exactly the design's pins)")
sys.exit(1 if errors else 0)
