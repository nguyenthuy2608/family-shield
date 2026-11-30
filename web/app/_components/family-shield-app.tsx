"use client";

import { useReducer } from "react";
import { PhoneApp } from "./phone-app";
import { PopupSheet } from "./popup-sheet";
import { initialAppState, reduceAppState } from "./app-state";

export function FamilyShieldApp() {
  const [state, dispatch] = useReducer(reduceAppState, initialAppState);

  return (
    <div className="flex min-h-dvh w-full items-center justify-center overflow-hidden bg-[#ececf1] px-3 py-3 max-sm:px-0 max-sm:py-0">
      <div className="relative h-[874px] max-h-[calc(100dvh_-_24px)] w-[414px] max-w-[calc(100vw_-_24px)] rounded-[58px] border-[8px] border-[#292a2e] bg-[#17181c] p-[5px] shadow-[0_28px_80px_rgba(20,20,30,0.32)] max-sm:h-dvh max-sm:max-h-none max-sm:w-full max-sm:max-w-none max-sm:rounded-none max-sm:border-0 max-sm:bg-phone-canvas max-sm:p-0 max-sm:shadow-none">
        <span className="pointer-events-none absolute -left-[4px] top-[150px] z-10 hidden h-7 w-1 rounded-l bg-[#494a4e] sm:block" aria-hidden="true" />
        <span className="pointer-events-none absolute -left-[4px] top-[205px] z-10 hidden h-12 w-1 rounded-l bg-[#494a4e] sm:block" aria-hidden="true" />
        <span className="pointer-events-none absolute -left-[4px] top-[270px] z-10 hidden h-12 w-1 rounded-l bg-[#494a4e] sm:block" aria-hidden="true" />
        <span className="pointer-events-none absolute -right-[4px] top-[220px] z-10 hidden h-16 w-1 rounded-r bg-[#494a4e] sm:block" aria-hidden="true" />
        <div className="relative h-full overflow-hidden bg-phone-canvas sm:rounded-[47px]">
          <PhoneApp state={state} dispatch={dispatch} onOpenAlerts={() => dispatch({ type: "sheet", sheet: "risk" })} />
          <PopupSheet sheet={state.sheet} state={state} dispatch={dispatch} />
          <div className="pointer-events-none absolute left-1/2 top-[11px] z-40 hidden h-[34px] w-[112px] -translate-x-1/2 rounded-full bg-black sm:block" aria-hidden="true" />
          <div className="pointer-events-none absolute bottom-[7px] left-1/2 z-40 hidden h-[5px] w-[104px] -translate-x-1/2 rounded-full bg-black sm:block" aria-hidden="true" />
        </div>
      </div>
    </div>
  );
}
