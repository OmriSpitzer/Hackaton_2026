export interface LoginCredentials {
  username: string;
  password: string;
}

export interface AdvaUser {
  id: string;
  username: string;
  auth_level: number;
  created_at: string;
}

interface RequestError extends Error {
  status?: number;
  body?: unknown;
}

export async function requestApp<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      body && typeof body === "object" && "detail" in body
        ? String((body as { detail?: unknown }).detail)
        : "request failed";
    const error = new Error(detail) as RequestError;
    error.status = response.status;
    error.body = body;
    throw error;
  }
  return body as T;
}

export async function loginUser(credentials: LoginCredentials): Promise<AdvaUser> {
  return requestApp<AdvaUser>("/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export interface RippleNodeFlood {
  in_flood_domain?: boolean;
  flood_depth_m?: number | null;
  flow_velocity?: number | null;
  peak_discharge_m3s?: number | null;
  nearest_channel?: {
    distance_m?: number;
    discharge_m3s?: number;
    drainage_km2?: number;
  } | null;
}

export interface RippleGraphNode {
  node_id: string;
  name?: string;
  node_type?: string;
  location?: {
    lat?: number;
    lon?: number;
  } | null;
  flood?: RippleNodeFlood | null;
}

export interface RippleGraphEdge {
  source: string;
  target: string;
  relation?: string;
  chance?: number;
}

export interface RippleGraph {
  graph_id?: string;
  title?: string;
  nodes: RippleGraphNode[];
  edges: RippleGraphEdge[];
}

export interface RippleDropAlert {
  node_id: string;
  name?: string | null;
  node_type?: string | null;
  ripple_chance: number;
  lives?: number;
  expected_lives?: number;
  expected_money_nis?: number;
  relation?: string;
  path?: string[];
  notify?: string[];
  location?: {
    lat?: number;
    lon?: number;
  } | null;
  flood?: RippleNodeFlood | null;
}

export interface RippleFloodSummary {
  source?: string;
  bbox?: number[];
  rain?: {
    source?: string;
    rain_mm_per_hour?: number;
    duration_hours?: number;
    forcing_station_id?: number;
    forcing_station_name?: string;
    observed_at?: string;
  };
  files?: {
    flood_depth?: string | null;
    peak_discharge?: string | null;
    flow_velocity?: string | null;
    terrain?: string | null;
    channels?: string | null;
  };
}

export interface RippleGraphAndDrop {
  graph: RippleGraph;
  drop: RippleDropAlert[];
  flood?: RippleFloodSummary | null;
}

export async function fetchRippleGraphAndDrop(): Promise<RippleGraphAndDrop> {
  return requestApp<RippleGraphAndDrop>("/ripple");
}
