CREATE TABLE IF NOT EXISTS intersections (
    intersection_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    controller_mode TEXT NOT NULL,
    current_phase TEXT NOT NULL,
    detector_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS detector_events (
    event_id BIGSERIAL PRIMARY KEY,
    intersection_id TEXT NOT NULL REFERENCES intersections (intersection_id),
    detector_id TEXT NOT NULL,
    occupied BOOLEAN NOT NULL,
    volume INTEGER NOT NULL DEFAULT 0,
    observed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO intersections (
    intersection_id,
    name,
    latitude,
    longitude,
    controller_mode,
    current_phase,
    detector_count
)
VALUES (
    'ICN-0042',
    'Songdo Demo Intersection',
    37.3925,
    126.6393,
    'mock',
    'NS_THROUGH',
    4
)
ON CONFLICT (intersection_id) DO NOTHING;
