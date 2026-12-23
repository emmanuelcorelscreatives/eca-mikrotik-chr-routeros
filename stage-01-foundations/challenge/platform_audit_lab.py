#!/usr/bin/env python3
"""
Emmanuel Corels Academy — MikroTik CHR & RouterOS (Stage 1 Finale Lab)
Hardware Family (RB / CRS / CCR / CHR) & License Tier Architecture Auditor
"""
import argparse
import json
import sys

# Real-world MikroTik platform profiles (25 IP filter rules / 512-byte realistic L3 routing)
PLATFORMS = {
    "hEX-S": {
        "family": "RB (RouterBOARD)",
        "role": "SOHO / Branch Router",
        "l2_wire_gbps": 5.0,
        "l3_routed_mbps": 450,
        "license_included": "RouterOS L4",
        "unit_usd": 69,
    },
    "RB5009UG+S+IN": {
        "family": "RB (RouterBOARD)",
        "role": "Prosumer / Heavy Branch Router",
        "l2_wire_gbps": 18.0,
        "l3_routed_mbps": 2400,
        "license_included": "RouterOS L5",
        "unit_usd": 219,
    },
    "CRS326-24G-2S+": {
        "family": "CRS (Cloud Router Switch)",
        "role": "Layer 2 Wire-Speed Switch (24x1G + 2x10G SFP+)",
        "l2_wire_gbps": 44.0,
        "l3_routed_mbps": 260,   # CPU-routed 25 filter rules realistic ceiling
        "license_included": "RouterOS L5",
        "unit_usd": 209,
    },
    "CCR2004-16G-2S+": {
        "family": "CCR (Cloud Core Router)",
        "role": "Enterprise / ISP Layer 3 Core Router",
        "l2_wire_gbps": 36.0,
        "l3_routed_mbps": 6400,
        "license_included": "RouterOS L6",
        "unit_usd": 465,
    },
    "CHR": {
        "family": "CHR (Cloud Hosted Router)",
        "role": "64-bit Virtual RouterOS (KVM / QEMU / Cloud)",
        "l2_wire_gbps": 100.0,
        "l3_routed_mbps": 40000, # Depends on host vCPU & license cap
        "license_included": "Per-Interface Cap",
        "unit_usd": 0,
    },
}

CHR_LICENSES = {
    "Free":        {"cap_mbps": 1,      "usd": 0,   "features": "100% Unlocked"},
    "P1":          {"cap_mbps": 1000,   "usd": 45,  "features": "100% Unlocked"},
    "P10":         {"cap_mbps": 10000,  "usd": 95,  "features": "100% Unlocked"},
    "P-Unlimited": {"cap_mbps": 100000, "usd": 250, "features": "100% Unlocked"},
}


def audit_site(site):
    name = site["site"]
    model = site["platform"]
    role = site["workload"]
    req_l2_gbps = float(site.get("required_l2_gbps", 0))
    req_l3_mbps = float(site.get("required_l3_mbps", 0))
    chr_tier = site.get("chr_license")

    prof = PLATFORMS[model]
    issues = []

    effective_l3 = prof["l3_routed_mbps"]
    lic_label = prof["license_included"]
    cost = prof["unit_usd"]

    if model == "CHR":
        if chr_tier not in CHR_LICENSES:
            issues.append(f"Unknown CHR license tier: {chr_tier}")
        else:
            lic = CHR_LICENSES[chr_tier]
            effective_l3 = min(effective_l3, lic["cap_mbps"])
            lic_label = f"CHR {chr_tier} (Cap: {lic['cap_mbps']} Mbps/iface)"
            cost = lic["usd"]
            if req_l3_mbps > lic["cap_mbps"]:
                throttled = 100.0 * (1.0 - lic["cap_mbps"] / req_l3_mbps)
                issues.append(
                    f"LICENSE CAP HIT: CHR {chr_tier} caps each interface at {lic['cap_mbps']} Mbps "
                    f"(need {req_l3_mbps:.0f} Mbps -> {throttled:.2f}% throttled)"
                )

    if req_l2_gbps > prof["l2_wire_gbps"]:
        issues.append(
            f"L2 SWITCH CAPACITY EXCEEDED: need {req_l2_gbps:.1f} Gbps > {prof['l2_wire_gbps']:.1f} Gbps"
        )

    if model != "CHR" and req_l3_mbps > effective_l3:
        ratio = req_l3_mbps / effective_l3
        issues.append(
            f"CPU ROUTING BOTTLENECK: {model} realistic L3 ceiling is {effective_l3} Mbps "
            f"(need {req_l3_mbps:.0f} Mbps -> {ratio:.1f}x overloaded, CPU pegged at 100%)"
        )

    cpu_est = min(100, int(round((req_l3_mbps / max(1, effective_l3)) * 100))) if req_l3_mbps > 0 else 6
    status = "PASS" if not issues else "FAIL"
    return {
        "site": name,
        "platform": model,
        "family": prof["family"],
        "workload": role,
        "license": lic_label,
        "req_l2_gbps": req_l2_gbps,
        "req_l3_mbps": req_l3_mbps,
        "effective_l3_mbps": effective_l3,
        "cpu_est_pct": cpu_est,
        "cost_usd": cost,
        "status": status,
        "issues": issues,
    }


def main():
    ap = argparse.ArgumentParser(description="MikroTik Platform & License Auditor")
    ap.add_argument("--config", required=True, help="Path to topology JSON")
    args = ap.parse_args()

    data = json.load(open(args.config))
    print("=" * 76)
    print(f"  EMMANUEL CORELS ACADEMY | MIKROTIK PLATFORM AUDIT: {data['topology_name']}")
    print("=" * 76)

    failed = 0
    total_cost = 0
    for s in data["sites"]:
        r = audit_site(s)
        total_cost += r["cost_usd"]
        badge = "[PASS]" if r["status"] == "PASS" else "[FAIL]"
        print(f"\n{badge} {r['site']}  ({r['workload']})")
        print(f"  Platform : {r['platform']}  |  Family : {r['family']}")
        print(f"  License  : {r['license']}  |  Est. Cost : ${r['cost_usd']}")
        print(f"  Demand   : L2={r['req_l2_gbps']:.1f} Gbps  |  L3 Routed={r['req_l3_mbps']:.0f} Mbps")
        print(f"  Capacity : Effective L3={r['effective_l3_mbps']} Mbps  |  Est. CPU={r['cpu_est_pct']}%")
        for iss in r["issues"]:
            print(f"  >>> ERROR: {iss}")
        if r["status"] == "FAIL":
            failed += 1

    print("\n" + "-" * 76)
    if failed:
        print(f"AUDIT RESULT: FAILED ({failed}/{len(data['sites'])} sites have critical bottlenecks) | Total: ${total_cost}")
        sys.exit(1)
    else:
        print(f"AUDIT RESULT: ALL {len(data['sites'])} SITES PASSED | Total Hardware + License Cost: ${total_cost}")
        sys.exit(0)


if __name__ == "__main__":
    main()
