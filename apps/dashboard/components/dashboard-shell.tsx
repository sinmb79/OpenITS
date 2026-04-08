"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useState } from "react";

import {
  fallbackIntersections,
  type DashboardIntersection,
  normalizeIntersection,
} from "../lib/mock-intersections";

const IntersectionMap = dynamic(
  () => import("./intersection-map").then((mod) => mod.IntersectionMap),
  { ssr: false },
);

type LiveSnapshot = {
  type: "snapshot";
  count: number;
  items: DashboardIntersection[];
};

type LiveStatus = "mock" | "http-live" | "ws-live";

type DetectorAnalytics = {
  sample_count: number;
  occupied_count: number;
  occupancy_rate: number;
  average_volume: number;
  peak_volume: number;
};

type AuditEntry = {
  action: string;
  issuer_id: string;
  phase: string;
  delivered: boolean;
  created_at: string;
};

type PriorityEvent = {
  vehicle_id: string;
  requested_phase: string;
  route_id: string;
  priority_strategy: string;
  command_status: string;
  issued_by: string;
  created_at: string;
};

type SavedTodPlan = {
  plan_id: string;
  name: string;
  corridor_id: string;
  status: string;
  cycle_length: number;
  hourly_volumes: number[];
  segments: Array<{ start_hour: number; end_hour: number; band: string }>;
  created_by: string;
  created_at: string;
  last_deployed_at?: string | null;
};

const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8010";
const commandApiKey = process.env.NEXT_PUBLIC_COMMAND_API_KEY ?? "openits-phase0a-dev-key";

function websocketUrlFromApi(baseUrl: string) {
  if (baseUrl.startsWith("https://")) {
    return baseUrl.replace("https://", "wss://");
  }
  if (baseUrl.startsWith("http://")) {
    return baseUrl.replace("http://", "ws://");
  }
  return `ws://${baseUrl}`;
}

function parseVolumes(input: string) {
  return input
    .split(",")
    .map((item) => Number(item.trim()))
    .filter((value) => Number.isFinite(value) && value >= 0);
}

export function DashboardShell() {
  const [intersections, setIntersections] = useState<DashboardIntersection[]>(fallbackIntersections);
  const [liveStatus, setLiveStatus] = useState<LiveStatus>("mock");
  const [selectedIntersectionId, setSelectedIntersectionId] = useState<string>("ICN-0042");
  const [commandMessage, setCommandMessage] = useState<string>("No command sent yet");
  const [detectorAnalytics, setDetectorAnalytics] = useState<DetectorAnalytics | null>(null);
  const [auditEntries, setAuditEntries] = useState<AuditEntry[]>([]);
  const [priorityEvents, setPriorityEvents] = useState<PriorityEvent[]>([]);
  const [savedPlans, setSavedPlans] = useState<SavedTodPlan[]>([]);
  const [todName, setTodName] = useState("Morning Peak");
  const [todCorridorId, setTodCorridorId] = useState("C-seoul-01");
  const [todVolumes, setTodVolumes] = useState("80,120,300,720");
  const [vehicleId, setVehicleId] = useState("EV-119");
  const [priorityPhase, setPriorityPhase] = useState("NS_THROUGH");
  const [priorityStrategy, setPriorityStrategy] = useState("preempt");

  const selectedIntersection = useMemo(
    () =>
      intersections.find((item) => item.intersectionId === selectedIntersectionId) ?? intersections[0] ?? null,
    [intersections, selectedIntersectionId],
  );

  function controlHeaders() {
    return {
      "Content-Type": "application/json",
      "x-openits-command-key": commandApiKey,
    };
  }

  async function refreshControlData(intersectionId: string) {
    try {
      const [analyticsResponse, auditResponse, priorityResponse, plansResponse] = await Promise.all([
        fetch(`${apiBaseUrl}/api/v1/intersections/${intersectionId}/detector-analytics?window_minutes=120`, {
          cache: "no-store",
        }),
        fetch(`${apiBaseUrl}/api/v1/intersections/${intersectionId}/audit`, { cache: "no-store" }),
        fetch(`${apiBaseUrl}/api/v1/intersections/${intersectionId}/priority-events`, { cache: "no-store" }),
        fetch(`${apiBaseUrl}/api/v1/plans/tod`, { cache: "no-store" }),
      ]);

      if (analyticsResponse.ok) {
        setDetectorAnalytics(await analyticsResponse.json());
      }
      if (auditResponse.ok) {
        const payload = await auditResponse.json();
        setAuditEntries(payload.items ?? []);
      }
      if (priorityResponse.ok) {
        const payload = await priorityResponse.json();
        setPriorityEvents(payload.items ?? []);
      }
      if (plansResponse.ok) {
        const payload = await plansResponse.json();
        setSavedPlans(payload.items ?? []);
      }
    } catch {
      // Leave the previous snapshot visible when live control fetch fails.
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function loadInitialSnapshot() {
      try {
        const response = await fetch(`${apiBaseUrl}/api/v1/intersections`, { cache: "no-store" });
        if (!response.ok) {
          return;
        }
        const payload = await response.json();
        if (cancelled) {
          return;
        }
        const items = (payload.items ?? []).map(normalizeIntersection);
        setIntersections(items);
        if (items[0]) {
          setSelectedIntersectionId(items[0].intersectionId);
          void refreshControlData(items[0].intersectionId);
        }
        setLiveStatus("http-live");
      } catch {
        setLiveStatus("mock");
      }
    }

    loadInitialSnapshot();

    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    const url = `${websocketUrlFromApi(apiBaseUrl)}/ws/intersections/live`;
    const socket = new WebSocket(url);

    socket.onmessage = (event) => {
      const payload = JSON.parse(event.data) as LiveSnapshot;
      if (payload.type !== "snapshot") {
        return;
      }
      const items = payload.items.map(normalizeIntersection);
      setIntersections(items);
      if (!items.find((item) => item.intersectionId === selectedIntersectionId) && items[0]) {
        setSelectedIntersectionId(items[0].intersectionId);
      }
      setLiveStatus("ws-live");
    };

    socket.onerror = () => {
      setLiveStatus((current) => (current === "mock" ? current : "http-live"));
    };

    return () => {
      socket.close();
    };
  }, [selectedIntersectionId]);

  useEffect(() => {
    if (!selectedIntersection) {
      return;
    }
    void refreshControlData(selectedIntersection.intersectionId);
  }, [selectedIntersection]);

  const liveModeLabel = useMemo(() => {
    if (liveStatus === "ws-live") {
      return "WebSocket Live";
    }
    if (liveStatus === "http-live") {
      return "API Sync";
    }
    return "Mock Fallback";
  }, [liveStatus]);

  async function sendForcePhase(intersectionId: string, phase: string) {
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/intersections/${intersectionId}/commands`, {
        method: "POST",
        headers: controlHeaders(),
        body: JSON.stringify({
          action: "force_phase",
          phase,
          issuer_id: "dashboard-operator",
        }),
      });
      if (!response.ok) {
        setCommandMessage(`Command failed: ${response.status}`);
        return;
      }
      const payload = await response.json();
      setCommandMessage(`Command accepted for ${payload.intersection_id}: ${payload.payload.phase}`);
      await refreshControlData(intersectionId);
    } catch {
      setCommandMessage("Command failed: network error");
    }
  }

  async function saveTodPlan() {
    const volumes = parseVolumes(todVolumes);
    if (!volumes.length) {
      setCommandMessage("TOD save failed: enter comma-separated volumes");
      return;
    }

    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/plans/tod`, {
        method: "POST",
        headers: controlHeaders(),
        body: JSON.stringify({
          name: todName,
          corridor_id: todCorridorId,
          hourly_volumes: volumes,
          lost_time_seconds: 14,
          critical_flow_sum: 0.72,
          created_by: "dashboard-planner",
        }),
      });
      if (!response.ok) {
        setCommandMessage(`TOD save failed: ${response.status}`);
        return;
      }
      const payload = await response.json();
      setCommandMessage(`Saved plan ${payload.plan_id}`);
      if (selectedIntersection) {
        await refreshControlData(selectedIntersection.intersectionId);
      }
    } catch {
      setCommandMessage("TOD save failed: network error");
    }
  }

  async function deployPlan(planId: string) {
    if (!selectedIntersection) {
      return;
    }

    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/plans/tod/${planId}/deploy`, {
        method: "POST",
        headers: controlHeaders(),
        body: JSON.stringify({
          intersection_id: selectedIntersection.intersectionId,
          issuer_id: "dashboard-planner",
        }),
      });
      if (!response.ok) {
        setCommandMessage(`Plan deploy failed: ${response.status}`);
        return;
      }
      const payload = await response.json();
      setCommandMessage(`Plan deployed: ${payload.plan.plan_id}`);
      await refreshControlData(selectedIntersection.intersectionId);
    } catch {
      setCommandMessage("Plan deploy failed: network error");
    }
  }

  async function requestEvp() {
    if (!selectedIntersection) {
      return;
    }

    try {
      const response = await fetch(
        `${apiBaseUrl}/api/v1/intersections/${selectedIntersection.intersectionId}/evp/requests`,
        {
          method: "POST",
          headers: controlHeaders(),
          body: JSON.stringify({
            vehicle_id: vehicleId,
            requested_phase: priorityPhase,
            route_id: "fire-west",
            priority_strategy: priorityStrategy,
            issuer_id: "dashboard-dispatch",
          }),
        },
      );
      if (!response.ok) {
        setCommandMessage(`EVP request failed: ${response.status}`);
        return;
      }
      const payload = await response.json();
      setCommandMessage(`EVP accepted for ${payload.event.vehicle_id}`);
      await refreshControlData(selectedIntersection.intersectionId);
    } catch {
      setCommandMessage("EVP request failed: network error");
    }
  }

  return (
    <main className="page-shell">
      <section className="hero-panel">
        <div>
          <p className="eyebrow">OpenITS / Phase 0A+</p>
          <h1>Open Intelligent Traffic System</h1>
          <p className="hero-copy">
            Server, dashboard, MQTT field simulation, and Korean controller integration scaffold
            with operator control, TOD planning, and EVP flow mock support.
          </p>
        </div>
        <div className="status-strip">
          <div className="status-card">
            <span>Active intersections</span>
            <strong>{intersections.length}</strong>
          </div>
          <div className="status-card">
            <span>Telemetry mode</span>
            <strong>{liveModeLabel}</strong>
          </div>
          <div className="status-card">
            <span>Selected</span>
            <strong>{selectedIntersection?.intersectionId ?? "N/A"}</strong>
          </div>
          <div className="status-card">
            <span>Last action</span>
            <strong className="command-status">{commandMessage}</strong>
          </div>
        </div>
      </section>

      <section className="grid-shell">
        <article className="map-panel">
          <header className="panel-header">
            <div>
              <p className="eyebrow">Map</p>
              <h2>Intersection overview</h2>
            </div>
          </header>
          <IntersectionMap intersections={intersections} />
        </article>

        <article className="list-panel">
          <header className="panel-header">
            <div>
              <p className="eyebrow">Control</p>
              <h2>Operator console</h2>
            </div>
          </header>
          <div className="intersection-list">
            {intersections.map((item) => (
              <button
                key={item.intersectionId}
                type="button"
                className={`intersection-card selector-card ${
                  item.intersectionId === selectedIntersection?.intersectionId ? "selected" : ""
                }`}
                onClick={() => setSelectedIntersectionId(item.intersectionId)}
              >
                <div>
                  <h3>{item.name}</h3>
                  <p>{item.intersectionId}</p>
                </div>
                <dl>
                  <div>
                    <dt>Phase</dt>
                    <dd>{item.currentPhase}</dd>
                  </div>
                  <div>
                    <dt>Mode</dt>
                    <dd>{item.controllerMode}</dd>
                  </div>
                  <div>
                    <dt>Detectors</dt>
                    <dd>{item.detectorCount}</dd>
                  </div>
                </dl>
              </button>
            ))}
          </div>

          {selectedIntersection ? (
            <div className="control-stack">
              <div className="surface-block">
                <p className="eyebrow">Force Phase</p>
                <div className="command-row">
                  <button type="button" onClick={() => sendForcePhase(selectedIntersection.intersectionId, "NS_THROUGH")}>
                    Force N/S
                  </button>
                  <button type="button" onClick={() => sendForcePhase(selectedIntersection.intersectionId, "EW_LEFT")}>
                    Force E/W Left
                  </button>
                </div>
              </div>

              <div className="surface-block">
                <p className="eyebrow">EVP</p>
                <div className="field-grid">
                  <label>
                    Vehicle
                    <input value={vehicleId} onChange={(event) => setVehicleId(event.target.value)} />
                  </label>
                  <label>
                    Phase
                    <input value={priorityPhase} onChange={(event) => setPriorityPhase(event.target.value)} />
                  </label>
                  <label>
                    Strategy
                    <input
                      value={priorityStrategy}
                      onChange={(event) => setPriorityStrategy(event.target.value)}
                    />
                  </label>
                </div>
                <div className="command-row">
                  <button type="button" onClick={() => void requestEvp()}>
                    Request EVP
                  </button>
                </div>
              </div>
            </div>
          ) : null}
        </article>
      </section>

      <section className="ops-grid">
        <article className="list-panel">
          <header className="panel-header">
            <div>
              <p className="eyebrow">Planning</p>
              <h2>TOD plans</h2>
            </div>
          </header>
          <div className="surface-block">
            <div className="field-grid">
              <label>
                Plan name
                <input value={todName} onChange={(event) => setTodName(event.target.value)} />
              </label>
              <label>
                Corridor
                <input value={todCorridorId} onChange={(event) => setTodCorridorId(event.target.value)} />
              </label>
              <label className="field-span">
                Hourly volumes
                <input value={todVolumes} onChange={(event) => setTodVolumes(event.target.value)} />
              </label>
            </div>
            <div className="command-row">
              <button type="button" onClick={() => void saveTodPlan()}>
                Save TOD Plan
              </button>
            </div>
          </div>
          <div className="data-list">
            {savedPlans.map((plan) => (
              <div key={plan.plan_id} className="surface-block compact-block">
                <div className="row-between">
                  <div>
                    <strong>{plan.name}</strong>
                    <p>{plan.plan_id}</p>
                  </div>
                  <span className={`pill pill-${plan.status}`}>{plan.status}</span>
                </div>
                <p>
                  Corridor {plan.corridor_id} / Cycle {plan.cycle_length}s / Segments {plan.segments.length}
                </p>
                <div className="command-row">
                  <button type="button" onClick={() => void deployPlan(plan.plan_id)}>
                    Deploy
                  </button>
                </div>
              </div>
            ))}
          </div>
        </article>

        <article className="list-panel">
          <header className="panel-header">
            <div>
              <p className="eyebrow">History</p>
              <h2>Telemetry and audit</h2>
            </div>
          </header>
          <div className="surface-block compact-block">
            <div className="row-between">
              <strong>Detector analytics</strong>
              <span className="pill">{selectedIntersection?.intersectionId ?? "N/A"}</span>
            </div>
            <dl className="stats-grid">
              <div>
                <dt>Samples</dt>
                <dd>{detectorAnalytics?.sample_count ?? 0}</dd>
              </div>
              <div>
                <dt>Occupied</dt>
                <dd>{detectorAnalytics?.occupied_count ?? 0}</dd>
              </div>
              <div>
                <dt>Peak vol.</dt>
                <dd>{detectorAnalytics?.peak_volume ?? 0}</dd>
              </div>
              <div>
                <dt>Avg vol.</dt>
                <dd>{detectorAnalytics?.average_volume ?? 0}</dd>
              </div>
            </dl>
          </div>

          <div className="surface-block compact-block">
            <div className="row-between">
              <strong>Priority events</strong>
              <span className="pill">{priorityEvents.length}</span>
            </div>
            <div className="data-list">
              {priorityEvents.slice(0, 3).map((event) => (
                <div key={`${event.vehicle_id}-${event.created_at}`} className="mini-row">
                  <span>{event.vehicle_id}</span>
                  <span>{event.requested_phase}</span>
                  <span>{event.priority_strategy}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="surface-block compact-block">
            <div className="row-between">
              <strong>Command audit</strong>
              <span className="pill">{auditEntries.length}</span>
            </div>
            <div className="data-list">
              {auditEntries.slice(0, 4).map((entry) => (
                <div key={`${entry.action}-${entry.created_at}`} className="mini-row">
                  <span>{entry.action}</span>
                  <span>{entry.phase}</span>
                  <span>{entry.issuer_id}</span>
                </div>
              ))}
            </div>
          </div>
        </article>
      </section>
    </main>
  );
}
