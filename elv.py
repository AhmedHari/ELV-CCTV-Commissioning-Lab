"""Offline CCTV/ELV design and commissioning reconciliation."""
import argparse
import csv
import ipaddress
import json
from pathlib import Path
import math


def analyze(d):
    policy=d["policy"]; devices=d["devices"]; nvr=d["nvr"]
    network=ipaddress.ip_network(d["camera_subnet"])
    switches={s["id"]:s for s in d["switches"]}
    issues=[]
    def positive(x):
        return type(x) in (int,float) and math.isfinite(x) and x>0
    if not (0<=policy["poe_reserve_percent"]<100 and policy["storage_overhead_percent"]>=0 and positive(policy["retention_days"]) and positive(policy["max_permanent_link_m"])):
        raise ValueError("invalid design policy")
    for s in switches.values():
        if not all(positive(s[k]) for k in ("poe_budget_w","per_port_max_w","ports","uplink_mbps")):
            raise ValueError("invalid switch capacity")
    ips={str(ipaddress.ip_address(nvr["ip"]))}
    if ipaddress.ip_address(nvr["ip"]) not in network or ipaddress.ip_address(nvr["ip"]) in (network.network_address,network.broadcast_address):
        issues.append("NVR IP is not usable within camera subnet")
    used_ports=set(); ids=set()
    consumed={key:{"watts":0.0,"mbps":0.0,"ports":0} for key in switches}
    bitrate=0
    for c in devices:
        label=c["id"]
        if label in ids: issues.append(f"{label}: duplicate device ID")
        ids.add(label)
        address=ipaddress.ip_address(c["ip"])
        if address not in network or address in (network.network_address,network.broadcast_address):issues.append(f"{label}: invalid camera subnet address")
        if str(address) in ips:issues.append(f"{label}: duplicate IP")
        ips.add(str(address))
        if not all(positive(c[k]) for k in ("length_m","watts","mbps")):raise ValueError(f"{label}: nonpositive or nonfinite demand")
        if c["length_m"]>policy["max_permanent_link_m"]:issues.append(f"{label}: modeled cable length exceeds limit")
        bitrate+=c["mbps"]
        if c["switch"] not in switches:issues.append(f"{label}: unknown switch");continue
        s=switches[c["switch"]]; port=(c["switch"],c["port"])
        if type(c["port"]) is not int or not 1<=c["port"]<=s["ports"]:issues.append(f"{label}: invalid switch port")
        if port in used_ports:issues.append(f"{label}: duplicate switch port")
        used_ports.add(port)
        if c["watts"]>s["per_port_max_w"]:issues.append(f"{label}: exceeds per-port PoE limit")
        r=consumed[c["switch"]];r["watts"]+=c["watts"];r["mbps"]+=c["mbps"];r["ports"]+=1
    for key,r in consumed.items():
        s=switches[key]
        r["usable_w"]=round(s["poe_budget_w"]*(1-policy["poe_reserve_percent"]/100),3)
        r["free_ports"]=s["ports"]-r["ports"]
        if r["watts"]>r["usable_w"]:issues.append(f"{key}: PoE reserve violated")
        if r["ports"]>s["ports"]:issues.append(f"{key}: insufficient ports")
        if r["mbps"]>s["uplink_mbps"]:issues.append(f"{key}: uplink overloaded")
    if not positive(nvr["usable_tb"]) or not positive(nvr["max_ingest_mbps"]):raise ValueError("invalid NVR capacity")
    storage=bitrate*10**6/8*86400*policy["retention_days"]/10**12*(1+policy["storage_overhead_percent"]/100)
    if bitrate>nvr["max_ingest_mbps"]:issues.append("NVR ingest capacity exceeded")
    if storage>nvr["usable_tb"]:issues.append("NVR usable storage insufficient")
    return {"design_status":"REVIEW" if issues else "PASS","issues":issues,"switch_capacity":consumed,
            "camera_count":len(devices),"total_recording_mbps":bitrate,"required_usable_tb":round(storage,3),
            "nvr_usable_tb":nvr["usable_tb"],"retention_days":policy["retention_days"]}


def commissioning(devices,rows):
    expected={d["id"] for d in devices};observed={};issues=[]
    for row in rows:
        key=row["device"]
        if key not in expected:issues.append(f"{key}: unexpected device");continue
        if key in observed:issues.append(f"{key}: duplicate result");continue
        if row["wiremap"] not in ("PASS","FAIL") or any(row[k] not in ("yes","no") for k in ("link_up","stream_ok","recording_ok")):
            issues.append(f"{key}: invalid result");continue
        if row["wiremap"]!="PASS":cause="Cabling: inspect terminations and retest"
        elif row["link_up"]!="yes":cause="Link: check patching and PoE"
        elif row["stream_ok"]!="yes":cause="Stream: check addressing, VLAN and authorized VMS connection"
        elif row["recording_ok"]!="yes":cause="Recording: check NVR configuration, disk and retention"
        else:cause="PASS"
        observed[key]=cause
        if cause!="PASS":issues.append(f"{key}: {cause}")
    for key in sorted(expected-observed.keys()):issues.append(f"{key}: missing result")
    return {"status":"READY" if not issues else "HOLD","results":observed,"issues":issues,
            "passed":sum(x=="PASS" for x in observed.values()),"expected":len(expected)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--design",default="design.json");p.add_argument("--commissioning",default="commissioning.csv")
    a=p.parse_args()
    d=json.loads(Path(a.design).read_text())
    with open(a.commissioning,newline="") as f: acceptance=commissioning(d["devices"],list(csv.DictReader(f)))
    print(json.dumps({"scope":"fictional design and synthetic commissioning measurements; no physical device tested",
                      "design":analyze(d),"commissioning":acceptance},indent=2))


if __name__=="__main__":main()
