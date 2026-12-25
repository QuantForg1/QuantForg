"use client";

import type { ComponentType } from "react";
import { LotSizeTool } from "@/components/tools/lot-size-tool";
import { MarketReplayTool } from "@/components/tools/market-replay";
import { MarginTool, PipValueTool, ProfitLossTool } from "@/components/tools/pip-margin-pnl-tools";
import { BrokerCheckTool, TradingPlanTool } from "@/components/tools/plan-broker-tools";
import { PropFirmTool, RiskOfRuinTool } from "@/components/tools/risk-prop-tools";
import { EconomicCalendarTool, SessionsTool } from "@/components/tools/sessions-calendar";

export const TOOL_COMPONENTS: Record<string, ComponentType> = {
  "lot-size": LotSizeTool,
  "pip-value": PipValueTool,
  margin: MarginTool,
  "profit-loss": ProfitLossTool,
  "risk-of-ruin": RiskOfRuinTool,
  "prop-firm": PropFirmTool,
  "market-replay": MarketReplayTool,
  sessions: SessionsTool,
  "economic-calendar": EconomicCalendarTool,
  "trading-plan": TradingPlanTool,
  "broker-check": BrokerCheckTool,
};
