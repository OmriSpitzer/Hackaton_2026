// Snapshot data for the flood חמ"ל dashboard. These values mirror the demo
// scenario in the reference screenshot. The map, causal graph, risk legend and
// decision panel read from here; the chat prefers live notifications from
// adva_server and falls back to this snapshot when none are available.

export type RiskLevel = "low" | "mid" | "high" | "danger";

export interface RiskLegendEntry {
  label: string;
  delta: string;
  level: RiskLevel;
}

export interface GraphContact {
  name: string;
  role?: string;
  phone?: string;
}

export interface GraphNode {
  id: string;
  label: string;
  percent: number;
  level: RiskLevel;
  x: number; // percent from left inside the graph canvas (LTR space)
  y: number; // percent from top
  column: number; // 0 is the right-most sequential step, higher values move left
  contacts: GraphContact[];
  actions: string[];
}

export interface GraphEdge {
  from: string;
  to: string;
}

export interface MapRegion {
  id: string;
  name: string;
  score: number;
  level: RiskLevel;
  x: number; // percent inside the map canvas
  y: number;
  lat: number;
  lng: number;
  path: string; // SVG path for the clickable section
}

export interface MapCity {
  name: string;
  x: number;
  y: number;
  lat: number;
  lng: number;
}

export interface ChatMessageData {
  id: string;
  author: string;
  text: string;
  time: string;
  level?: RiskLevel;
  score?: number;
  tag?: string;
}

export interface DecisionAction {
  id: string;
  label: string;
}

export const riskLegend: RiskLegendEntry[] = [
  { label: "שגרה", delta: "+1", level: "low" },
  { label: "מעקב", delta: "+2.5", level: "low" },
  { label: "היכון", delta: "+4", level: "mid" },
  { label: "התרעה", delta: "+6", level: "high" },
  { label: "חירום", delta: "+7.5", level: "danger" },
  { label: "סכנת חיים", delta: "+9", level: "danger" },
];

export const graph = {
  title: "ערבה תיכונה: מה עלול ליפול",
  subtitle: 'היכון. נמדדו 18 מ"מ ב-3 שעות, הסף הקטסטרופלי 21.',
  overallScore: 5.7,
  overallLevel: "high" as RiskLevel,
  eventsCount: 24,
  peopleAtRisk: 13,
  responseLine: "התקבל מענה: 0 מתוך 6 תת-אירועים.",
  responseHint:
    'בסכנה ללא מענה: רג"ב 2 בני אדם. לחץ ✓ ליד אירוע כדי לרשום את ההחלטה ואת איש הקשר.',
  nodes: [
    { id: "flood", label: "הצפה", percent: 49, level: "high", x: 88, y: 50, column: 0, contacts: [], actions: [] },
    { id: "underpass", label: "מעבר תחתי", percent: 44, level: "mid", x: 64, y: 16, column: 1, contacts: [], actions: [] },
    { id: "pumping", label: "תחנת שאיבה", percent: 34, level: "mid", x: 64, y: 50, column: 1, contacts: [], actions: [] },
    { id: "parking", label: "חניון תת-קרקעי", percent: 39, level: "mid", x: 64, y: 84, column: 1, contacts: [], actions: [] },
    { id: "ambulance", label: "נתיב אמבולנסים", percent: 31, level: "mid", x: 38, y: 28, column: 2, contacts: [], actions: [] },
    { id: "substation", label: "תחנת משנה לחשמל", percent: 30, level: "mid", x: 38, y: 72, column: 2, contacts: [], actions: [] },
    { id: "hospital", label: "בית חולים", percent: 22, level: "low", x: 14, y: 28, column: 3, contacts: [], actions: [] },
    { id: "clinic", label: "מרפאה", percent: 24, level: "low", x: 14, y: 72, column: 3, contacts: [], actions: [] },
  ] as GraphNode[],
  edges: [
    { from: "underpass", to: "flood" },
    { from: "ambulance", to: "underpass" },
    { from: "hospital", to: "ambulance" },
    { from: "pumping", to: "flood" },
    { from: "substation", to: "pumping" },
    { from: "clinic", to: "substation" },
    { from: "parking", to: "flood" },
  ] as GraphEdge[],
};

export const mapRegions: MapRegion[] = [
  {
    id: "north",
    name: "צפון",
    score: 0,
    level: "low",
    x: 52,
    y: 16,
    lat: 32.95,
    lng: 35.3,
    path: "M0,0 H100 V24 H0 Z",
  },
  {
    id: "haifa",
    name: "חיפה",
    score: 0,
    level: "low",
    x: 44,
    y: 28,
    lat: 32.79,
    lng: 34.99,
    path: "M0,24 H50 V36 H0 Z",
  },
  {
    id: "hefer",
    name: "מ.א. חפר",
    score: 8.4,
    level: "danger",
    x: 58,
    y: 30,
    lat: 32.37,
    lng: 34.91,
    path: "M50,24 H100 V36 H50 Z",
  },
  {
    id: "center",
    name: "מרכז",
    score: 0,
    level: "low",
    x: 44,
    y: 48,
    lat: 32.08,
    lng: 34.85,
    path: "M0,36 H52 V54 H0 Z",
  },
  {
    id: "jerusalem",
    name: "ירושלים",
    score: 0,
    level: "low",
    x: 62,
    y: 46,
    lat: 31.78,
    lng: 35.22,
    path: "M52,36 H100 V54 H52 Z",
  },
  {
    id: "beer-sheva",
    name: "באר שבע",
    score: 9.6,
    level: "danger",
    x: 48,
    y: 64,
    lat: 31.25,
    lng: 34.79,
    path: "M0,54 H100 V76 H0 Z",
  },
  {
    id: "arava",
    name: "ערבה תיכונה",
    score: 5.7,
    level: "mid",
    x: 50,
    y: 86,
    lat: 30.61,
    lng: 35.19,
    path: "M0,76 H100 V100 H0 Z",
  },
  {
    id: "eilat",
    name: "אילת",
    score: 0,
    level: "low",
    x: 50,
    y: 112,
    lat: 29.56,
    lng: 34.95,
    path: "M0,100 H100 V130 H0 Z",
  },
];

export const mapCities: MapCity[] = [
  { name: "קריית שמונה", x: 58, y: 10, lat: 33.21, lng: 35.57 },
  { name: "חיפה", x: 40, y: 26, lat: 32.79, lng: 34.99 },
  { name: "חדרה", x: 44, y: 34, lat: 32.43, lng: 34.92 },
  { name: "תל אביב", x: 40, y: 46, lat: 32.09, lng: 34.78 },
  { name: "ירושלים", x: 64, y: 48, lat: 31.77, lng: 35.21 },
  { name: "אשקלון", x: 36, y: 54, lat: 31.67, lng: 34.57 },
  { name: "מצפה רמון", x: 50, y: 78, lat: 30.61, lng: 34.8 },
  { name: "דימונה", x: 58, y: 68, lat: 31.07, lng: 35.03 },
];

// Israel outline (viewBox 0 0 100 130), split into the clickable sections above.
export const israelPath =
  "M50,6 L64,12 L66,24 L62,30 L68,38 L70,50 L64,56 L62,64 L58,74 L56,86 L54,100 L50,126 L44,126 L46,100 L44,86 L40,74 L34,64 L32,52 L36,42 L34,32 L38,20 L42,12 Z";

export const chatFilterOptions = ["היכון בלבד", "הכל", "התרעה ומעלה"];

export const chatQuickPrompts = [
  "מה כדאי לעשות?",
  "כמה זמן יש?",
  "מי מטפל?",
  "למה?",
];

export const chatScopeLine = "התשובה שלך תחול על: ערבה תיכונה (אין החלטה פתוחה)";
export const chatFooterLine = "מקשים: 1 עד 4 להחלטות, N להחלטה הבאה";

export const fallbackChatMessages: ChatMessageData[] = [
  {
    id: "memo-arava",
    author: "מערכת",
    tag: "ממוקד להתלהבות (2)",
    text: "באר שבע: 98 בסכנה, 90 דק' · מ.א. תמר: 25 בסכנה, 95 דק'",
    time: "06:00",
    level: "danger",
  },
  {
    id: "bot-intro",
    author: 'בוט החמ"ל',
    text:
      'כאן מחלחלים. דגל צהוב: המערכת שולחת לך היכון בלבד. מכונסה ופעילה. אפשר ללחוץ שליחה דרך 8 שעות. לחיווט על דגל או אזור בחר מהרשימה ולחיווט על ריבוע פותחת את ההכנה ואת איש הקשר.',
    time: "06:00",
  },
  {
    id: "beer-sheva-37",
    author: "באר שבע",
    text: "היכון · טופל אוטומטית",
    time: "07:35",
    score: 4.3,
    level: "mid",
  },
  {
    id: "tamar-40",
    author: "מ.א. תמר",
    text: "היכון · טופל אוטומטית",
    time: "07:40",
    score: 4.5,
    level: "mid",
  },
  {
    id: "beer-sheva-50",
    author: "באר שבע",
    text: "הערכה · חדשה עכשיו",
    time: "07:50",
    score: 6.1,
    level: "high",
  },
];

export const decision = {
  contactTitle: 'הטלפון של קב"ט הרשות',
  text:
    'ערבה תיכונה היכונה. נמדדו 19 מ"מ ב-3 שעות. ודא שאנשי הקשר זמינים. אין צורך בפעולה אחרת כרגע. עומק לירידת מד"ח, כבאות וצ"ח.',
  actions: [
    { id: "contacts", label: "ודא זמינות אנשי קשר" },
    { id: "monitor", label: "המשך ניטור מדי 15 דק'" },
    { id: "pumps", label: "בדוק מוכנות משאבות" },
  ] as DecisionAction[],
};

export const suggestedContactsTitle = "אנשי קשר מוצעים";
export const noSuggestedContacts = "אין אנשי קשר מוצעים";
