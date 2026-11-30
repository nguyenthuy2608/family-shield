export type AppTab = "home" | "family" | "history";
export type AppScreen = "home" | "transfer-home" | "bank-list" | "bank-transfer" | "review";
export type RiskVerdict = "scam" | "safe";
export type TransferStatus = "ready" | "held" | "cancelled" | "continued";
export type PaymentSource = "wallet" | "lucky-bag";
export type SheetName =
  | "risk" | "family-request" | "family-reply" | "hold" | "confirm"
  | "cancelled" | "completed" | "invite" | "invite-sent" | "detail" | "support"
  | "support-faq" | "support-chat" | "support-feedback" | "support-feedback-sent" | "offers";

export type AppState = {
  tab: AppTab;
  screen: AppScreen;
  sheet: SheetName | null;
  verdict: RiskVerdict | null;
  transfer: TransferStatus;
  recipient: string;
  account: string;
  bank: string;
  amount: string;
  message: string;
  onCall: boolean;
  networkCreated: boolean;
  networkName: string;
  memberName: string;
  memberPhone: string;
  relation: string;
  consent: boolean;
  inviteSent: boolean;
  feedback: string;
  paymentSource: PaymentSource;
  offer: string;
  offerCode: string;
};

export type AppAction =
  | { type: "tab"; tab: AppTab }
  | { type: "screen"; screen: AppScreen }
  | { type: "sheet"; sheet: SheetName | null }
  | { type: "field"; field: "recipient" | "account" | "bank" | "amount" | "message" | "onCall" | "networkName" | "memberName" | "memberPhone" | "relation" | "consent" | "feedback" | "paymentSource" | "offerCode"; value: string | boolean }
  | { type: "offer"; offer: string }
  | { type: "create-network" }
  | { type: "select-recipient"; name: string; bank?: string }
  | { type: "verdict"; verdict: RiskVerdict }
  | { type: "hold" }
  | { type: "cancel" }
  | { type: "continue" }
  | { type: "reset" };

export const initialAppState: AppState = {
  tab: "home", screen: "home", sheet: null, verdict: null, transfer: "ready",
  recipient: "", account: "", bank: "MBBank", amount: "", message: "",
  onCall: false, networkCreated: false, networkName: "Gia đình Thuỳ",
  memberName: "", memberPhone: "", relation: "Con gái", consent: true, inviteSent: false, feedback: "", paymentSource: "wallet", offer: "", offerCode: "",
};

export function transactionRisk(state: AppState) {
  const amount = Number(state.amount.replace(/\D/g, "")) || 0;
  const reasons: string[] = [];
  let score = 0;
  if (state.onCall) { score += 35; reasons.push("Bạn đang có cuộc gọi trong lúc chuyển tiền"); }
  if (amount >= 10_000_000) { score += 20; reasons.push("Số tiền chuyển ở mức cao"); }
  if (amount >= 30_000_000) { score += 15; reasons.push("Số tiền lớn so với giao dịch thông thường"); }
  if (state.recipient.toLowerCase().includes("khánh") || state.account.endsWith("01")) { score += 20; reasons.push("Người nhận mới, chưa có lịch sử giao dịch"); }
  if (!state.networkCreated) { score += 10; reasons.push("Bạn chưa kết nối người thân xác minh"); }
  return { score: Math.min(score, 100), high: score >= 45, reasons };
}

export function reduceAppState(state: AppState, action: AppAction): AppState {
  switch (action.type) {
    case "tab": return { ...state, tab: action.tab, screen: "home", sheet: null };
    case "screen": return { ...state, screen: action.screen, tab: "home", sheet: null };
    case "sheet": return { ...state, sheet: action.sheet };
    case "field": return { ...state, [action.field]: action.value };
    case "offer": return { ...state, offer: action.offer, sheet: null };
    case "create-network": return { ...state, networkCreated: true, inviteSent: true, tab: "family", screen: "home", sheet: "invite-sent" };
    case "select-recipient": return { ...state, recipient: action.name, bank: action.bank ?? state.bank, account: action.bank ? "686886681201" : "", screen: action.bank ? "bank-transfer" : "review", sheet: null };
    case "verdict": return { ...state, verdict: action.verdict, sheet: "family-reply" };
    case "hold": return { ...state, transfer: "held", sheet: "hold" };
    case "cancel": return { ...state, transfer: "cancelled", tab: "home", screen: "home", sheet: "cancelled" };
    case "continue": return { ...state, transfer: "continued", tab: "home", screen: "home", sheet: "completed" };
    case "reset": return { ...initialAppState, networkCreated: state.networkCreated, networkName: state.networkName, memberName: state.memberName, memberPhone: state.memberPhone, relation: state.relation, consent: state.consent };
  }
}
