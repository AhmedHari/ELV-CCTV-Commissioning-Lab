# ELV / CCTV Infrastructure Commissioning Lab

A planning and acceptance exercise for a fictional office network: check cable schedules, PoE capacity, IP addressing, recorder ingest and storage before commissioning a small IP-camera system. The tool reconciles design with synthetic field-test results; it never connects to a camera or captures images.

```mermaid
flowchart LR
    C[Six authorized training cameras] -->|Cat6 / PoE links| S[8-port PoE switch · VLAN 40]
    S --> N[NVR · 8 TB usable]
    S --> M[Authorized management segment via policy]
    N --> V[Authorized viewing clients]
```

## Execute

```bash
python3 -m unittest -v
python3 elv.py --design design.json --commissioning commissioning.csv
```

| Parameter | Modeled baseline |
| --- | ---: |
| Camera count | 6 |
| Switch demand | 70 W |
| Budget after 20% reserve | 96 W |
| Continuous ingest | 28 Mb/s |
| Fourteen-day estimated storage incl. 15% overhead | 4.869 TB |
| Recorder usable storage | 8 TB |
| Commissioning evidence | 4 pass, 2 hold |

Storage uses decimal TB and a constant bitrate: Mbps × 1,000,000 ÷ 8 × seconds × overhead ÷ 1,000,000,000,000. The cable-length limit, reserve and storage overhead are configurable training design assumptions, not claims of regulatory or standards certification. Actual camera peak/current draw, PoE negotiation/class, recording settings, disk redundancy, VMS and cable certification need vendor and site verification.

## Commissioning package

- `design.json`: original fictional IP plan, cable schedule and equipment capacity.
- `commissioning.csv`: mock wiremap, link, stream and recorder observations.
- `demo-result.json`: design check, acceptance hold and next checks.
- `evidence.txt`: locally executed tests and sample calculation.

### Site acceptance case ELV-001

CAM-03 fails synthetic wiremap/link tests; CAM-04 has a healthy stream but recording failure. Trace from the earliest failing layer rather than replacing recording equipment blindly. After an authorized technician checks the cable and recorder, document real retests and close the snag list only when all required checks pass.

Workplace exercise: add a fictitious high-power camera, change the cable route and verify capacity constraints; update the mock test records to mimic a successful retest. Create a clean as-built schedule and explain why bandwidth, storage and physical certification must be checked independently.

## Scope

No actual CCTV installation, camera stream, cable tester, privacy audit or site certification has been performed. This is a synthetic office design and local calculation/test exercise. Real installation requires proper consent, purpose limitation, signage, retention and access policies, manufacturer specifications, approved site designs, qualified technicians, and relevant local rules. No camera positions for a real property, personal recordings or credentials are included. AI-assisted lab; independently validate the calculations and acceptance process.
