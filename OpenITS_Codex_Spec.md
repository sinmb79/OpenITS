# OpenITS — Open Intelligent Traffic System
## Codex-Ready Full Specification v1.0

**Project:** OpenITS (Open Intelligent Traffic System)  
**Organization:** 22B Labs / The 4th Path  
**Repository:** sinmb79/OpenITS  
**License:** MIT  
**Date:** 2026-04-07  
**Status:** Phase 0 — Architecture & Specification

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [System Architecture Overview](#3-system-architecture-overview)
4. [Tier System — Deployment Levels](#4-tier-system)
5. [Module Specifications](#5-module-specifications)
6. [Implementation Diagrams](#6-implementation-diagrams)
7. [Bird's Eye Views — Intersection Layouts](#7-birds-eye-views)
8. [Wiring Diagrams](#8-wiring-diagrams)
9. [Bill of Materials (BOM)](#9-bill-of-materials)
10. [Korean Equipment Compatibility](#10-korean-equipment-compatibility)
11. [Security Architecture](#11-security-architecture)
12. [Communication Protocols](#12-communication-protocols)
13. [Software Stack](#13-software-stack)
14. [Phase 0 Implementation Plan](#14-phase-0-implementation-plan)
15. [Glossary](#15-glossary)

---

## 1. Executive Summary

OpenITS is an open-source, full-stack intelligent traffic signal management system designed to be deployed at zero hardware cost on existing infrastructure. It targets small-to-mid-size cities with limited budgets, providing city-wide adaptive signal control, emergency vehicle preemption, protected zone management, and unsignalized intersection safety — all without requiring proprietary hardware or cloud subscriptions.

### Core Philosophy

- **Zero New Hardware Required**: Runs on existing signal controllers + existing detectors
- **Software-First**: A Raspberry Pi (or equivalent SBC) per intersection is the maximum hardware addition
- **Graceful Degradation**: If the system fails, signals revert to their existing fixed-time plans
- **AI is Optional**: Classical traffic engineering algorithms (Webster, Max-Pressure) as default; ML/RL modules available for cities that want them
- **Open Source, Open Standard**: MIT license, BYOK for optional AI APIs

### Key Differentiators vs. Commercial Systems

| Feature | SCATS/SCOOT | InSync | OpenITS |
|---------|-------------|--------|---------|
| Cost per intersection | $20K–$80K | $15K–$40K | $0–$200 (SW only) |
| Vendor lock-in | Yes | Yes | No (MIT) |
| Emergency Vehicle Preemption | Separate product | Separate product | Built-in (GPS-based) |
| Unsignalized intersection support | No | No | Yes (standalone safety module) |
| School/Elderly zone special logic | Manual config | Manual config | Auto-detect + auto-adapt |
| Korean controller compatibility | No | No | Yes (KPA 2010 standard) |

---

## 2. Problem Statement

### 2.1 The Budget Gap

Commercial adaptive traffic systems cost $20K–$115K per intersection. Small Korean cities (population < 100K) typically have 50–200 signalized intersections. Full deployment would require $1M–$23M — an impossible budget for municipalities struggling with population decline and fiscal constraints.

### 2.2 The Infrastructure Gap

Korean patent KR20090132200A explicitly documents: "Real-time traffic signal control systems require expensive communication network construction, so only large cities with abundant budgets can implement them. Small and mid-size cities cannot deploy these systems due to budget constraints."

### 2.3 The Safety Gap

- School zones and elderly protection zones need adaptive signal timing, but most have fixed-time signals or only flashing yellow
- Emergency vehicle preemption (EVP) exists at only ~55 intersections nationwide (CW-TPS system), leaving 99%+ of intersections without EVP
- Unsignalized intersections and crosswalks in rural/suburban areas have zero smart protection

### 2.4 The Compatibility Gap

- Korean signal controllers follow KPA (경찰청) 2010 Standard, with older 2004–2009 controllers still in service
- No open-source system supports Korean controller protocols
- Existing open-source projects (SUMO, CityFlow, openTLC) are either simulation-only or single-intersection

---

## 3. System Architecture Overview

### 3.1 Three-Layer Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    LAYER 3: CITY DASHBOARD                   │
│  Web UI (Next.js) — Real-time map, alerts, analytics, logs  │
│  Accessible from any browser, no client install required     │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST API / WebSocket
┌──────────────────────────┴──────────────────────────────────┐
│                 LAYER 2: COORDINATION ENGINE                 │
│  City Server (Python/Rust) — Runs on a single workstation   │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Adaptive  │ │ Green    │ │ EVP      │ │ Protected     │  │
│  │ Signal    │ │ Wave     │ │ Manager  │ │ Zone Manager  │  │
│  │ Optimizer │ │ Planner  │ │          │ │               │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Incident  │ │ Data     │ │ Security │ │ AI Engine     │  │
│  │ Detector  │ │ Logger   │ │ Gateway  │ │ (Optional)    │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
└──────────────────────────┬──────────────────────────────────┘
                           │ Encrypted TCP/MQTT
┌──────────────────────────┴──────────────────────────────────┐
│                LAYER 1: INTERSECTION EDGE                    │
│  Per-intersection unit (Raspberry Pi or existing controller) │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Controller│ │ Detector │ │ Safety   │ │ Local         │  │
│  │ Adapter   │ │ Reader   │ │ Monitor  │ │ Fallback      │  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 Data Flow

```
Detector (loop/video/radar)
  → Edge Unit reads detector state every 1 second
    → Edge Unit sends aggregated data to City Server every 5 seconds
      → Coordination Engine computes optimal timing
        → New timing plan sent to Edge Unit
          → Edge Unit issues command to Controller via KPA protocol
            → Controller changes signal phase
              → Safety Monitor verifies correct execution
```

### 3.3 Offline / Disconnected Operation

If the City Server connection is lost:
1. Edge Unit continues with last-known timing plan for 5 minutes
2. After 5 minutes, Edge Unit falls back to time-of-day (TOD) plan stored locally
3. After 30 minutes, Edge Unit signals the controller to revert to its built-in fixed-time plan
4. At no point does the system fail to a dangerous state — the controller's own safety hardware (conflict monitor) is always the final authority

---

## 4. Tier System

### Tier 0 — Zero Cost Entry (Software Only)

**Target:** Any city with existing online signal controllers  
**Hardware addition:** None (software runs on existing center PC)  
**Capabilities:**
- Collect and visualize detector data from existing controllers
- TOD plan optimization using Webster formula
- Performance dashboard (queue length, delay, throughput)
- Alert on detector failure or anomalous traffic patterns

**Effort:** 1 traffic engineer, 1 week to configure

### Tier 1 — Edge Intelligence

**Target:** Cities willing to add a $50–$200 SBC per intersection  
**Hardware addition:** Raspberry Pi 4/5 or Orange Pi 5 per intersection  
**Additional capabilities over Tier 0:**
- Real-time adaptive signal control (Max-Pressure algorithm)
- Emergency Vehicle Preemption via GPS (software EVP)
- School zone / Elderly zone auto-adaptation
- Pedestrian crossing time extension (with existing push buttons or CCTV)

### Tier 2 — City-Wide Coordination

**Target:** Cities with fiber or LTE connectivity to intersections  
**Hardware addition:** Same as Tier 1 + reliable network  
**Additional capabilities over Tier 1:**
- Green Wave corridor optimization
- Network-wide incident detection and rerouting
- Multi-intersection coordination (subsystem grouping)
- UTIS/UTIC data integration

### Tier 3 — AI-Powered (Optional)

**Target:** Cities with budget for AI and advanced analytics  
**Hardware addition:** GPU workstation at center (or BYOK cloud API)  
**Additional capabilities over Tier 2:**
- Reinforcement Learning-based signal optimization
- CCTV-based vehicle/pedestrian counting via YOLO
- Predictive congestion modeling
- Automated signal plan generation

---

## 5. Module Specifications

### 5.1 Module A: Adaptive Signal Optimizer

**Purpose:** Compute optimal signal timing for each intersection based on real-time demand.

**Default Algorithm (No AI):**
- Webster's Optimal Cycle Length: C₀ = (1.5L + 5) / (1 - Σyᵢ)
- Equisaturation split allocation
- Max-Pressure for network-level coordination

**Input:** Detector occupancy, queue count, phase state  
**Output:** Cycle length, phase splits, offset for each intersection  
**Update frequency:** Every cycle (60–120 seconds)

### 5.2 Module B: Green Wave Planner

**Purpose:** Coordinate signal timing along arterial corridors to create progression bands.

**Algorithm:**
- MAXBAND-based bandwidth maximization
- Offset optimization using link travel time estimation
- Bi-directional green band calculation with asymmetric weighting

**Input:** Corridor definition (ordered list of intersections), link distances, speed limits  
**Output:** Offsets for each intersection in the corridor

### 5.3 Module C: Emergency Vehicle Preemption (EVP) Manager

**Purpose:** Provide green path for emergency vehicles without dedicated hardware.

**How It Works:**
1. Fire/EMS/Police dispatch system (CAD) sends vehicle GPS coordinates via API
2. EVP Manager computes vehicle route and ETA to each intersection
3. When ETA < threshold (configurable, default 30 seconds), preemption request is sent to Edge Unit
4. Edge Unit transitions signal to green on the approaching direction
5. After vehicle passes (detected by GPS leaving intersection zone), signal returns to normal coordination

**Authentication:** Each emergency vehicle has a signed certificate. Preemption requests must be cryptographically signed. Unsigned requests are rejected.

**No Hardware Required on Vehicle:** Uses existing GPS from dispatch tablet/radio. No Opticom emitter, no 900MHz radio.

**No Hardware Required at Intersection:** Uses existing controller's preemption input (KPA standard controllers have preemption ports) or phase-force command via protocol.

### 5.4 Module D: Protected Zone Manager

**Purpose:** Special signal control logic for school zones, elderly protection zones, and other designated areas.

**Sub-modules:**

**D1 — School Zone Controller:**
- Input: School schedule (bell times), calendar (holidays, weekends)
- Behavior: During school arrival/dismissal (configurable, default 08:00–09:00, 14:00–16:00):
  - Extend pedestrian green by 30–50%
  - Reduce cycle length to minimize pedestrian wait
  - Activate flashing speed advisory (if VMS connected)
  - Enable all-red pedestrian phase (Barnes Dance) if configured

**D2 — Elderly Zone Controller:**
- Input: Zone designation, pedestrian push button data or CCTV pedestrian detection
- Behavior:
  - Detect slow-walking pedestrian (still on crosswalk when countdown expires)
  - Auto-extend green by 5-second increments (max 3 extensions)
  - Increase default pedestrian crossing time by 20% over standard
  - Audio announcement support (connect to existing speakers): "보행자가 건너고 있습니다"

**D3 — Flashing Signal Auto-Promotion:**
- Input: Detector data at intersections currently operating in yellow flash mode
- Behavior:
  - Analyze hourly traffic volume patterns over 2+ weeks
  - When volume exceeds threshold (configurable), recommend promotion from flashing to full signal operation
  - During high-volume hours, automatically switch from flash to actuated signal mode (requires controller capability)
  - During low-volume hours, revert to flash

**D4 — Unsignalized Intersection Safety Module:**
- Input: Low-cost radar sensor (< $30) or PIR sensor
- Behavior:
  - Detect approaching vehicle speed
  - If speed > zone limit, activate solar-powered warning beacon at crosswalk
  - Log all speed data for analysis
  - Send alert to dashboard if repeated speeding detected
  - No signal controller required — fully standalone unit

### 5.5 Module E: Sensor & Detector Adapter

**Purpose:** Normalize data from heterogeneous detector types into a unified format.

**Supported Detectors:**
- Inductive loop (most common in Korea): Read via controller's detector card (KPA standard)
- Video Detection System (VDS): RTSP stream + optional YOLO inference
- Radar detector: Serial/Ethernet data interface
- Ultrasonic detector: Serial interface
- Pedestrian push button: Digital input via controller
- CCTV reuse: Existing security CCTV → RTSP → lightweight pedestrian/vehicle counting

**Output Format (Unified):**
```json
{
  "intersection_id": "ICN-0042",
  "timestamp": "2026-04-07T14:30:00+09:00",
  "detectors": [
    {
      "id": "D1-NB",
      "type": "loop",
      "lane": "NB-through-1",
      "occupancy": 0.35,
      "volume": 12,
      "speed_kmh": null,
      "pedestrian_present": false
    }
  ]
}
```

### 5.6 Module F: Security & Audit

**Purpose:** Protect signal control infrastructure from unauthorized access and provide complete audit trail.

**F1 — Network Isolation:**
- Signal control network MUST be physically or logically separated from the internet
- Dashboard access goes through a one-way data diode (control commands go IN to the signal network, raw data comes OUT)
- If using shared LTE: mandatory VPN tunnel with mutual TLS authentication

**F2 — Command Signing:**
- Every signal change command includes: timestamp, issuer ID, target intersection, new phase plan, HMAC-SHA256 signature
- Edge Unit verifies signature before executing any command
- Commands older than 30 seconds are rejected (replay protection)

**F3 — Safety Fallback:**
- If Edge Unit receives conflicting phase commands (e.g., green for both N-S and E-W), it REJECTS the command and logs a security alert
- Controller's hardware conflict monitor (MMU/CMU) is NEVER bypassed — it is the final safety net
- System is designed so that even a fully compromised Edge Unit cannot create a dangerous signal state, because the controller's own hardware prevents conflicting greens

**F4 — Audit Log:**
- Every command, every state change, every detector reading is logged with timestamp and hash chain
- Logs are append-only, tamper-evident (hash of previous entry included in each new entry)
- Retention: minimum 1 year, configurable

**F5 — Role-Based Access:**
- Level 0: View-only (dashboard, analytics)
- Level 1: Configuration (timing plans, zone settings)
- Level 2: Control (manual signal override, EVP management)
- Level 3: Admin (user management, system configuration)
- EVP requests require a separate certificate chain (emergency services only)

---

## 6. Implementation Diagrams

### 6.1 Diagram A: Single Intersection — Tier 1 Deployment

This diagram describes the physical arrangement of equipment at one intersection with a Tier 1 (Edge Intelligence) deployment.

**Physical Layout Description:**

At the intersection, there is an existing signal controller cabinet, typically a gray metal enclosure mounted on a concrete pad near one corner of the intersection. Inside this cabinet:

- **Existing Equipment (Untouched):**
  - Signal Controller Unit (경찰청 2010 Standard): VME-bus based, with CPU card, detector input cards, signal output cards, modem card
  - Conflict Monitor Unit (CMU): Hardware safety device that cuts power to signal heads if conflicting greens are detected
  - UPS (Uninterruptible Power Supply): Battery backup, typically 30–60 minutes
  - Terminal block: Where detector cables and signal head cables connect
  - Communication modem: ADSL or LTE modem connecting to the traffic center

- **Added Equipment (OpenITS):**
  - One Raspberry Pi 5 (8GB) in a DIN-rail mountable case, installed inside the existing cabinet
  - Connected to the controller's communication port (RS-232 or Ethernet, depending on controller model) via a standard cable
  - Connected to the existing cabinet's Ethernet switch or directly to the LTE modem for uplink to City Server
  - Powered from the cabinet's 220V AC via a USB-C power adapter (5V/3A)
  - Optionally: A small USB GPS dongle if the intersection needs to be a reference point for EVP calculations

**No External Changes:** From the outside, the intersection looks exactly the same. No new poles, no new cameras, no new sensors. All changes are inside the existing cabinet.

### 6.2 Diagram B: City-Wide Tier 2 Deployment

**Physical Layout Description:**

At the Traffic Management Center (TMC), which is typically a room in the city hall or police station:

- **Existing Equipment:**
  - Traffic information center PC(s) running proprietary UTIS/TCS software
  - Wall-mounted display showing CCTV feeds
  - Communication rack connecting to field controllers via fiber/ADSL/LTE

- **Added Equipment (OpenITS):**
  - One workstation PC (can be a standard desktop, minimum spec: 8-core CPU, 16GB RAM, 512GB SSD)
  - Running OpenITS City Server (Docker containers)
  - Connected to the same network that reaches the field controllers
  - Running the OpenITS Dashboard on a second monitor or the wall display (web browser)
  - Optionally: Connected to the fire department's CAD system via LAN for EVP integration

**Network Topology:**

```
[City Server PC] ──── LAN ──── [Existing TMC Network Switch]
                                        │
                    ┌───────────────┬────┴────┬──────────────┐
                    │               │         │              │
              [Fiber/LTE]    [Fiber/LTE] [Fiber/LTE]   [Fiber/LTE]
                    │               │         │              │
              [Intersection 1] [Int. 2]  [Int. 3]  ... [Int. N]
              [Edge Unit]    [Edge]     [Edge]       [Edge]
              [Controller]   [Ctrl]     [Ctrl]       [Ctrl]
```

### 6.3 Diagram C: Unsignalized Intersection — Standalone Safety Unit

**Physical Layout Description:**

At an unsignalized crosswalk (e.g., rural road near a school or senior center):

- **Standalone Unit (Solar-Powered):**
  - A small weatherproof enclosure (IP67, approximately 200mm × 150mm × 100mm) mounted on an existing pole (street light, utility pole, or dedicated short pole)
  - Inside the enclosure:
    - Microcontroller (ESP32 or similar, < $5)
    - Compact radar sensor module (e.g., HLK-LD2410, < $3) facing the approaching traffic lane
    - LoRa radio module for optional data upload to City Server
    - Solar charge controller + 18650 lithium battery (2-cell)
  - On top of the enclosure:
    - Small solar panel (5W, approximately 200mm × 250mm)
  - Connected to the enclosure by cable:
    - LED warning beacon (amber flashing, mounted at crosswalk level, facing drivers)
    - Optional: Speaker module for audio alert

**Operation:**
- Radar detects approaching vehicle and estimates speed
- If speed exceeds zone limit (e.g., 30 km/h in school zone):
  - Amber beacon starts flashing
  - Optional audio: "과속 차량이 접근하고 있습니다. 보행자 주의." (Speeding vehicle approaching. Pedestrians take caution.)
- All events logged to local flash storage
- If LoRa connected: data synced to City Server for analytics

### 6.4 Diagram D: EVP (Emergency Vehicle Preemption) Flow

**Physical Layout Description:**

No new physical equipment is installed at any intersection for EVP. The entire system is software-based.

**Sequence of Events:**

1. Emergency call received at 119 dispatch center
2. Dispatch system assigns ambulance unit A-15 to the call
3. Ambulance A-15's onboard GPS (existing dispatch tablet) begins reporting position every 1 second to the dispatch CAD system
4. Dispatch CAD system forwards GPS stream to OpenITS EVP Manager via REST API (pre-configured integration)
5. EVP Manager calculates:
   - Current position of A-15: 36.3501°N, 127.3845°E
   - Heading: Northeast at 65 km/h
   - Route to destination (using road network graph)
   - Next intersection on route: ICN-0042, ETA 28 seconds
6. EVP Manager sends preemption request to ICN-0042's Edge Unit:
   - "Grant green to NE approach within 20 seconds, hold for 15 seconds"
   - Request is signed with EVP certificate
7. Edge Unit at ICN-0042 receives request, verifies signature, and:
   - If current phase can safely transition: begins early termination of current green, inserts all-red clearance, then activates green for NE approach
   - If current phase cannot safely transition (e.g., pedestrians crossing): waits for safe gap, then transitions
8. Ambulance passes through intersection on green
9. GPS shows A-15 has exited intersection zone
10. Edge Unit returns intersection to normal coordination
11. Entire event logged with timestamps for audit

---

## 7. Bird's Eye Views

### 7.1 Standard 4-Leg Intersection — Tier 1 Deployment

**Description (View from directly above):**

Imagine looking down at a standard 4-way intersection where a north-south road crosses an east-west road. Each road has 2 lanes in each direction (total 4 lanes per road).

- **Northwest Corner:** Signal controller cabinet is located here, on the sidewalk behind the curb. This is where the Edge Unit (Raspberry Pi) is installed inside the existing cabinet. From above, you would see only the gray cabinet — no external change.

- **Signal Heads:** Four signal heads are mounted on mast arms extending over the roadway from poles at each corner. Each signal head has 3 sections (red, yellow, green) for through traffic, plus a left-turn arrow section. Pedestrian signal heads are mounted on the same poles, facing each crosswalk.

- **Detectors (Existing):** Inductive loop detectors are embedded in the pavement. Typically:
  - 2 loops per approach (one at the stop line for presence detection, one 50m upstream for advance detection)
  - Total: 8 loop detectors for a 4-leg intersection
  - Loop detector cables run underground to the controller cabinet

- **Crosswalks:** Four crosswalks, one on each leg. Each crosswalk has a pedestrian push button on the near-right pole.

- **Communications:** A cable (fiber or telephone line) runs underground from the cabinet to the nearest communication node, connecting to the city's traffic network.

**What OpenITS Changes (Visible From Above):** Nothing. All changes are inside the cabinet.

### 7.2 School Zone Intersection — Protected Zone Deployment

**Description (View from directly above):**

Same as 7.1, but with additional context:

- **School Building:** Located 100m to the east of the intersection
- **School Zone Marking:** Yellow zigzag lines on the pavement within 300m radius of the school. "어린이보호구역" (School Zone) signs on poles at the zone entry points.
- **Speed Limit:** 30 km/h within the zone (standard Korean school zone limit)

**Existing Equipment in School Zone:**
- Speed enforcement camera on one pole (if present)
- Yellow flashing beacon at zone entry (if present)
- LED floor lights at crosswalk (if present — newer installations)

**What OpenITS Adds (Logically, Not Physically):**
- The Edge Unit at this intersection is configured with Module D1 (School Zone Controller)
- School schedule is programmed: arrival 08:20–08:50, dismissal 14:30–15:30 (configurable per school)
- During these windows, the Edge Unit automatically:
  - Increases pedestrian green time from 20s to 30s
  - Reduces cycle length from 120s to 80s
  - If VMS (Variable Message Sign) is connected: displays "등하교 시간 — 서행" (School hours — Slow down)
- Outside school hours: intersection operates normally

### 7.3 Unsignalized Rural Crosswalk — Standalone Safety Unit

**Description (View from directly above):**

A 2-lane rural road (one lane each direction, no center divider). A crosswalk is painted across the road near a village senior center.

- **No Traffic Signal:** This crosswalk has no signal. Vehicles are supposed to yield to pedestrians, but compliance is low, especially at night.

- **Existing Infrastructure:**
  - One street light pole on the east side of the road, 5m from the crosswalk
  - Crosswalk markings (white zebra stripes)
  - A pedestrian crossing sign on each approach

- **OpenITS Standalone Safety Unit:**
  - Mounted on the existing street light pole at 3m height
  - Solar panel (5W) on top, facing south
  - Radar sensor facing northbound traffic (the approach with less visibility due to a curve)
  - Amber LED beacon mounted at 2.5m height, facing northbound drivers
  - Optional: Second unit on opposite side for southbound traffic

- **From Above, You Would See:**
  - The small solar panel (dark blue rectangle, ~20cm × 25cm) on top of the street light pole
  - The amber beacon (small dome, ~10cm diameter) below it
  - Wires running along the pole (secured with cable ties)
  - The crosswalk markings unchanged
  - No new poles, no ground excavation

### 7.4 Arterial Corridor — Green Wave Deployment

**Description:**

A north-south arterial road passing through a town center with 6 signalized intersections spaced approximately 300–500m apart.

```
[Int. 1] ─── 350m ─── [Int. 2] ─── 450m ─── [Int. 3]
                                                  │
                                                300m
                                                  │
[Int. 6] ─── 400m ─── [Int. 5] ─── 380m ─── [Int. 4]
```

- All 6 intersections have OpenITS Edge Units (Tier 1)
- City Server runs Green Wave Planner (Module B)
- The planner calculates offsets so that a vehicle traveling northbound at 50 km/h (the speed limit) will arrive at each intersection just as it turns green
- For southbound, a secondary green band is calculated (typically narrower, as perfect bidirectional green wave is geometrically impossible with unequal intersection spacing)
- During morning rush (07:30–09:00), northbound band is prioritized (commuters entering town)
- During evening rush (17:30–19:00), southbound band is prioritized (commuters leaving town)
- Between rushes: symmetric optimization

---

## 8. Wiring Diagrams

### 8.1 Edge Unit to Controller — KPA 2010 Standard Controller

**Connection Description:**

The Korean Police Agency (KPA) 2010 Standard signal controller has the following relevant ports:

- **COM1 (RS-232):** Primary communication port for center-to-controller data exchange. This is typically used by the existing TMC connection.
- **COM2 (RS-232):** Secondary communication port. Often unused in small cities. This is where the Edge Unit connects.
- **Ethernet Port (RJ-45):** Available on newer controllers. If COM2 is unavailable, Ethernet can be used.
- **VME Bus:** Internal bus where detector cards, signal output cards, and option cards plug in. The Edge Unit does NOT connect to the VME bus — it communicates only through the external communication ports.

**Wiring (COM2 / RS-232):**

```
Edge Unit (Raspberry Pi)          Controller (KPA 2010)
┌──────────────────┐              ┌──────────────────┐
│                  │              │                  │
│  USB-to-RS232    ├──── TxD ────┤ COM2 Pin 2 (RxD) │
│  Adapter         ├──── RxD ────┤ COM2 Pin 3 (TxD) │
│                  ├──── GND ────┤ COM2 Pin 5 (GND) │
│                  │              │                  │
└──────────────────┘              └──────────────────┘

Cable: Standard DB-9 serial cable (straight-through), max 15m
Baud rate: 9600 bps (KPA standard) or 19200 bps (newer controllers)
Protocol: KPA proprietary packet protocol (see Section 12)
```

**Wiring (Ethernet, if available):**

```
Edge Unit (Raspberry Pi)          Controller (KPA 2010+)
┌──────────────────┐              ┌──────────────────┐
│                  │              │                  │
│  Ethernet Port   ├─── RJ-45 ───┤ Ethernet Port    │
│  (eth0)          │   Cat5e     │                  │
│                  │              │                  │
└──────────────────┘              └──────────────────┘

Cable: Standard Cat5e Ethernet cable, max 100m
IP: Edge Unit 192.168.1.10, Controller 192.168.1.1 (configurable)
Protocol: TCP, KPA packet protocol encapsulated
```

**Power:**

```
Cabinet AC Power (220V)
         │
    ┌────┴────┐
    │ USB-C   │
    │ Adapter │  (5V / 3A, 15W)
    │ (wall)  │
    └────┬────┘
         │ USB-C cable
    ┌────┴────────────┐
    │ Raspberry Pi 5  │
    │ (Edge Unit)     │
    └─────────────────┘
```

### 8.2 Edge Unit to Uplink — City Server Connection

**Option A: Via Existing Cabinet Modem (Most Common)**

```
Edge Unit (RPi)                     Existing Modem              City Server
┌────────────┐                    ┌──────────────┐           ┌────────────┐
│ eth0 or    ├──── Ethernet ──────┤ LTE/ADSL     ├─── WAN ──┤ eth0       │
│ wlan0      │    (Cat5e)         │ Modem/Router │           │            │
└────────────┘                    └──────────────┘           └────────────┘

Note: Edge Unit uses existing modem. No new SIM card or line needed.
VPN tunnel (WireGuard) established between Edge Unit and City Server.
```

**Option B: Dedicated LTE (If no existing connectivity)**

```
Edge Unit (RPi)                    USB LTE Dongle              City Server
┌────────────┐                    ┌──────────────┐           ┌────────────┐
│ USB port   ├──── USB ───────────┤ 4G LTE       ├─── WAN ──┤ eth0       │
│            │                    │ Dongle       │           │            │
└────────────┘                    │ (with SIM)   │           └────────────┘
                                  └──────────────┘

Estimated data usage: ~50 MB/month per intersection
(5-second heartbeat + detector data + occasional command)
```

### 8.3 Standalone Safety Unit — Wiring

**Internal Wiring of the Solar-Powered Safety Unit:**

```
Solar Panel (5W, 6V)
         │
    ┌────┴────────┐
    │ Charge       │
    │ Controller   │──── 18650 Battery Pack (2S1P, 7.4V, 3000mAh)
    │ (TP4056+)   │
    └────┬────────┘
         │ Regulated 3.3V
    ┌────┴────────────────┐
    │ ESP32 Microcontroller│
    │                      │
    │  GPIO 4 ────────────┼──── Radar Module (HLK-LD2410)
    │  GPIO 5 ────────────┼──── Amber LED Beacon (via MOSFET driver, 12V boost)
    │  GPIO 16/17 ────────┼──── LoRa Module (SX1276, optional)
    │  GPIO 25 ───────────┼──── Speaker/Buzzer (via amplifier, optional)
    │                      │
    └──────────────────────┘

Total idle power: ~0.1W
Total active power: ~1.5W (radar scanning + beacon flashing)
Solar panel provides ~15Wh/day in Korean winter → sufficient for 24/7 operation
Battery provides ~3 days backup in zero-sun conditions
```

### 8.4 EVP Integration — Fire Station to City Server

**Wiring Description:**

No physical wiring between fire station and intersections. Integration is purely software via existing networks.

```
Fire Station                     City Network                 City Server
┌─────────────────┐            ┌──────────────┐           ┌────────────┐
│ CAD System      │            │              │           │ OpenITS    │
│ (Dispatch PC)   ├── LAN ────┤ City Intranet├── LAN ────┤ EVP Module │
│                  │            │              │           │            │
│ Vehicle GPS     │            │              │           │            │
│ (Tablet/MDT)    ├── LTE ────┤ Internet/VPN ├──────────→│            │
└─────────────────┘            └──────────────┘           └────────────┘

API Endpoint: POST https://openits.city.local/api/v1/evp/position
Payload: { "vehicle_id": "A-15", "lat": 36.3501, "lon": 127.3845,
           "speed_kmh": 65, "heading_deg": 45, "priority": "emergency",
           "signature": "..." }
Update rate: 1 Hz (every 1 second while en route)
```

---

## 9. Bill of Materials (BOM)

### 9.1 Tier 0 — Software Only

| Item | Quantity | Unit Cost | Total | Notes |
|------|----------|-----------|-------|-------|
| OpenITS Software | 1 | $0 | $0 | MIT license |
| Existing TMC PC | 1 | $0 | $0 | Uses existing hardware |
| **Total** | | | **$0** | |

### 9.2 Tier 1 — Per Intersection Edge Unit

| Item | Qty | Unit Cost (USD) | Unit Cost (KRW) | Notes |
|------|-----|-----------------|-----------------|-------|
| Raspberry Pi 5 (8GB) | 1 | $80 | ₩110,000 | Main compute unit |
| DIN-rail case for RPi | 1 | $15 | ₩20,000 | Cabinet mounting |
| USB-C power adapter (5V/3A) | 1 | $10 | ₩14,000 | Powers RPi from cabinet AC |
| USB-to-RS232 adapter | 1 | $8 | ₩11,000 | For KPA controller connection |
| DB-9 serial cable (2m) | 1 | $5 | ₩7,000 | Connects to controller COM2 |
| Cat5e Ethernet cable (3m) | 1 | $3 | ₩4,000 | For uplink via existing modem |
| 32GB microSD card (industrial) | 1 | $15 | ₩20,000 | OS + OpenITS Edge software |
| USB GPS dongle (optional) | 1 | $12 | ₩16,000 | Only if needed for EVP reference |
| **Total per intersection** | | **$148** | **₩202,000** | |
| **Total for 100 intersections** | | **$14,800** | **₩20,200,000** | |

### 9.3 Tier 2 — City Server (One-Time)

| Item | Qty | Unit Cost (USD) | Unit Cost (KRW) | Notes |
|------|-----|-----------------|-----------------|-------|
| Workstation PC | 1 | $800 | ₩1,100,000 | 8-core, 16GB RAM, 512GB SSD |
| Monitor (24") | 1 | $200 | ₩270,000 | Dashboard display |
| UPS (600VA) | 1 | $80 | ₩110,000 | Power backup for server |
| Ethernet switch (16-port) | 1 | $50 | ₩68,000 | If needed for TMC LAN |
| **Total (one-time)** | | **$1,130** | **₩1,548,000** | |

### 9.4 Tier 3 — AI Add-On (Optional)

| Item | Qty | Unit Cost (USD) | Unit Cost (KRW) | Notes |
|------|-----|-----------------|-----------------|-------|
| GPU (RTX 4060 or better) | 1 | $300 | ₩410,000 | For local YOLO inference |
| Additional RAM (32GB total) | 1 | $60 | ₩82,000 | For ML model training |
| **Total** | | **$360** | **₩492,000** | |

### 9.5 Standalone Safety Unit — Per Unit

| Item | Qty | Unit Cost (USD) | Unit Cost (KRW) | Notes |
|------|-----|-----------------|-----------------|-------|
| ESP32 development board | 1 | $4 | ₩5,500 | Microcontroller |
| HLK-LD2410 radar module | 1 | $3 | ₩4,000 | Vehicle speed detection |
| 5W solar panel (6V) | 1 | $8 | ₩11,000 | Power source |
| TP4056 charge controller | 1 | $1 | ₩1,400 | Battery management |
| 18650 battery (2-cell) | 1 | $6 | ₩8,000 | Energy storage |
| Amber LED beacon module | 1 | $5 | ₩7,000 | Warning light |
| MOSFET driver board | 1 | $1 | ₩1,400 | LED power switching |
| LoRa SX1276 module (optional) | 1 | $5 | ₩7,000 | Data upload to server |
| IP67 enclosure | 1 | $8 | ₩11,000 | Weatherproof housing |
| Mounting hardware + cables | 1 | $5 | ₩7,000 | Pole mounting kit |
| **Total per unit** | | **$46** | **₩63,300** | |
| **Total for 20 crosswalks** | | **$920** | **₩1,266,000** | |

### 9.6 Total City Deployment Cost Estimate

**Example: Small Korean city, 80 signalized intersections, 20 unsignalized danger spots**

| Component | Cost (KRW) |
|-----------|-----------|
| Tier 1 Edge Units × 80 | ₩16,160,000 |
| Tier 2 City Server × 1 | ₩1,548,000 |
| Standalone Safety × 20 | ₩1,266,000 |
| Installation labor (estimated) | ₩5,000,000 |
| **Grand Total** | **₩23,974,000** |
| **≈ USD $17,500** | |

**Comparison:** A single SCATS intersection costs $20K–$80K. OpenITS equips an entire city for the cost of one SCATS intersection.

---

## 10. Korean Equipment Compatibility

### 10.1 Signal Controller Compatibility Matrix

| Controller Standard | Years | Status | OpenITS Support |
|-------------------|-------|--------|-----------------|
| KPA Pre-2004 | ~1995–2003 | Rare, being phased out | Basic monitoring only (read-only adapter) |
| KPA 2004–2009 | 2004–2009 | Still in service in small cities | Full support via RS-232 legacy adapter |
| KPA 2010 (Current) | 2010–present | Standard for all new installations | Full support (primary target) |

### 10.2 KPA 2010 Protocol Summary

- Transport: RS-232 (9600/19200 baud) or TCP/IP
- Frame format: STX (0x02) + Length (2 bytes) + Command (1 byte) + Data (variable) + Checksum (1 byte) + ETX (0x03)
- Key commands:
  - 0x01: Status request (detector states, current phase, timing)
  - 0x02: Status response
  - 0x10: Timing plan upload
  - 0x11: Phase force command
  - 0x12: Preemption activation
  - 0x20: Detector data report
  - 0xF0: Emergency stop (all-red)

### 10.3 Detector Compatibility

| Detector Type | Interface | OpenITS Adapter |
|--------------|-----------|-----------------|
| Inductive Loop (대부분의 교차로) | Via controller detector card | Read through controller protocol |
| Video Detection System (VDS) | RTSP / proprietary | RTSP adapter + optional YOLO |
| Radar (마이크로웨이브) | RS-485 / Ethernet | Serial/TCP adapter |
| Ultrasonic | RS-485 | Serial adapter |
| Pedestrian push button | Controller digital input | Read through controller protocol |

### 10.4 Center System Integration

| System | Integration Method |
|--------|-------------------|
| UTIS (경찰청 교통정보시스템) | Read UTIC Open Data API (TOD, SignalMap) |
| TCS (교통경찰업무관리시스템) | Read incident/construction data via API |
| UTIC Open Data | REST API, JSON format, daily sync |
| 119 Dispatch (소방) | REST API webhook for EVP GPS stream |
| C-ITS (차세대 ITS) | V2X message adapter (future) |

---

## 11. Security Architecture

### 11.1 Threat Model

| Threat | Impact | Mitigation |
|--------|--------|-----------|
| Unauthorized signal change | Fatal accidents | Command signing + controller CMU |
| Network interception | Data leak, replay attack | VPN + TLS + timestamp validation |
| Edge Unit compromise | Rogue commands to controller | Controller rejects unsigned commands; CMU prevents dangerous states |
| Denial of service | System unavailability | Graceful fallback to fixed-time plans |
| Insider threat | Unauthorized timing changes | Role-based access + audit log |
| Supply chain attack | Compromised software | Open source code review + signed releases |

### 11.2 Defense-in-Depth Layers

```
Layer 1: Network Isolation (VPN / air gap)
  Layer 2: TLS Mutual Authentication (client + server certs)
    Layer 3: Command Signing (HMAC-SHA256 per command)
      Layer 4: Edge Unit Validation (reject invalid commands)
        Layer 5: Controller Protocol Safety (built-in limits)
          Layer 6: Hardware Conflict Monitor (CMU — cannot be bypassed by software)
```

Even if Layers 1–5 are ALL compromised, Layer 6 (hardware CMU) physically prevents conflicting green signals. This is a safety-critical design principle: **software bugs or security breaches cannot cause dangerous signal states.**

---

## 12. Communication Protocols

### 12.1 Edge Unit ↔ Controller (KPA Protocol)

- Bidirectional, half-duplex
- Poll-response model: Edge Unit polls controller every 1 second
- Controller responds with current state within 200ms
- Commands (timing changes, preemption) are sent as separate transactions with ACK/NACK

### 12.2 Edge Unit ↔ City Server (OpenITS Protocol)

- MQTT over TLS for real-time data (detector readings, status updates)
- REST API over HTTPS for configuration and commands
- WebSocket for dashboard live updates
- Topics:
  - `openits/{city_id}/{intersection_id}/status` — published by Edge Unit every 5 seconds
  - `openits/{city_id}/{intersection_id}/command` — published by City Server as needed
  - `openits/{city_id}/evp/position` — published by EVP Manager for vehicle tracking
  - `openits/{city_id}/alert` — published by any component for anomaly notification

### 12.3 EVP API

- REST endpoint: `POST /api/v1/evp/position`
- Authentication: mTLS with emergency services client certificate
- Rate: 1 request/second per vehicle
- Payload: JSON with vehicle ID, GPS coordinates, speed, heading, priority level, digital signature

---

## 13. Software Stack

### 13.1 Edge Unit (Raspberry Pi)

| Component | Technology |
|-----------|-----------|
| OS | Raspberry Pi OS Lite (64-bit) |
| Runtime | Python 3.11+ |
| Controller Adapter | pyserial (RS-232) or socket (TCP) |
| MQTT Client | paho-mqtt |
| Local DB | SQLite (for offline data buffering) |
| Safety Monitor | Watchdog process (systemd) |

### 13.2 City Server

| Component | Technology |
|-----------|-----------|
| Core Engine | Python 3.11+ (FastAPI) |
| Optimization | NumPy + SciPy (Webster, Max-Pressure, MAXBAND) |
| Message Broker | Mosquitto (MQTT) |
| Database | PostgreSQL + TimescaleDB (time-series detector data) |
| Dashboard | Next.js 14+ (React, TypeScript) |
| Map | Leaflet.js + OpenStreetMap |
| Containerization | Docker Compose |
| AI (Optional) | PyTorch + Ultralytics YOLO |

### 13.3 Standalone Safety Unit

| Component | Technology |
|-----------|-----------|
| Firmware | MicroPython or Arduino C++ |
| Communication | LoRaWAN (TheThingsNetwork compatible) |
| Configuration | BLE (Bluetooth Low Energy) for initial setup via smartphone |

---

## 14. Phase 0 Implementation Plan

### Phase 0A: Core Infrastructure (Weeks 1–4)

- [ ] Repository setup (sinmb79/OpenITS)
- [ ] Edge Unit base: serial communication with KPA protocol emulator
- [ ] City Server base: FastAPI + MQTT + PostgreSQL
- [ ] Dashboard base: Next.js with map view (Leaflet + OSM)
- [ ] KPA protocol parser/encoder (from controller spec document)

### Phase 0B: Single Intersection (Weeks 5–8)

- [ ] Complete KPA 2010 adapter (read detector data, write timing plans)
- [ ] Webster optimizer implementation
- [ ] TOD plan generator from historical detector data
- [ ] Safety Monitor (conflict detection, fallback logic)
- [ ] Dashboard: single intersection detail view

### Phase 0C: Corridor / Multi-Intersection (Weeks 9–12)

- [ ] Green Wave planner (MAXBAND)
- [ ] Multi-intersection coordination state machine
- [ ] EVP Manager (GPS input → preemption routing → command dispatch)
- [ ] Protected Zone Manager (school/elderly zone logic)
- [ ] Dashboard: corridor view, EVP tracking map

### Phase 0D: Standalone Safety Unit (Weeks 13–16)

- [ ] ESP32 firmware: radar reading, beacon control, LoRa uplink
- [ ] Solar power management firmware
- [ ] City Server LoRa gateway integration
- [ ] Dashboard: unsignalized crossing status view

### Phase 0E: Simulation & Testing (Weeks 17–20)

- [ ] SUMO integration adapter (test OpenITS algorithms in simulation)
- [ ] KPA protocol emulator (test without real hardware)
- [ ] Automated test suite (safety invariant verification)
- [ ] Documentation: installation guide, API reference, operator manual

### Phase 0F: Pilot City (Weeks 21+)

- [ ] Partner with one Korean small city for field trial
- [ ] Install Edge Units at 5–10 intersections
- [ ] 30-day monitoring period (read-only, no signal changes)
- [ ] Graduate to advisory mode (suggest changes, human approves)
- [ ] Graduate to automatic mode after validation

---

## 15. Glossary

| Term | Definition |
|------|-----------|
| KPA | Korean Police Agency (경찰청) — publishes signal controller standards |
| CMU | Conflict Monitor Unit — hardware device that prevents dangerous signal states |
| TOD | Time-of-Day plan — pre-programmed signal timing schedules for different periods |
| EVP | Emergency Vehicle Preemption — giving green to approaching emergency vehicles |
| VDS | Video Detection System — camera-based vehicle detector |
| UTIS | Urban Traffic Information System — Korean national traffic data system |
| TCS | Traffic Cop Information Management System — Korean police traffic system |
| C-ITS | Cooperative Intelligent Transport System — next-gen V2X-based ITS |
| SBC | Single Board Computer (e.g., Raspberry Pi) |
| MQTT | Message Queuing Telemetry Transport — lightweight IoT messaging protocol |
| Webster | Webster's formula for optimal signal cycle length |
| Max-Pressure | Network-level signal control algorithm that maximizes throughput |
| MAXBAND | Algorithm for optimizing green wave bandwidth on arterial corridors |
| Green Wave | Coordinated signal timing that allows continuous flow along a corridor |
| LoRa | Long Range low-power radio technology for IoT |
| mTLS | Mutual TLS — both client and server authenticate with certificates |

---

**Document prepared for Codex implementation handoff.**  
**22B Labs — The 4th Path**  
**P4 := ⟨H⊕A⟩ ↦ Ω**
