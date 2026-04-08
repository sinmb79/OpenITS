export type DashboardIntersection = {
  intersectionId: string;
  name: string;
  latitude: number;
  longitude: number;
  currentPhase: string;
  controllerMode: string;
  detectorCount: number;
};

export function normalizeIntersection(input: Record<string, unknown>): DashboardIntersection {
  return {
    intersectionId: String(input.intersectionId ?? input.intersection_id ?? "UNKNOWN"),
    name: String(input.name ?? "Unnamed Intersection"),
    latitude: Number(input.latitude ?? 37.5665),
    longitude: Number(input.longitude ?? 126.978),
    currentPhase: String(input.currentPhase ?? input.current_phase ?? "UNKNOWN"),
    controllerMode: String(input.controllerMode ?? input.controller_mode ?? "unknown"),
    detectorCount: Number(input.detectorCount ?? input.detector_count ?? 0),
  };
}

export const fallbackIntersections: DashboardIntersection[] = [
  {
    intersectionId: "ICN-0042",
    name: "Songdo Demo Intersection",
    latitude: 37.3925,
    longitude: 126.6393,
    currentPhase: "NS_THROUGH",
    controllerMode: "mock",
    detectorCount: 4,
  },
];
