import { useState } from "react";
import { useServer } from "@/hooks/useServer";
import { ControllerFirstTab } from "@/components/quick-deploy/ControllerFirstTab";
import { MarketFirstTab } from "@/components/quick-deploy/MarketFirstTab";
import { TopBar } from "@/components/quick-deploy/TopBar";
import type { Mode } from "@/lib/api";

export function QuickDeploy() {
  const { server } = useServer();
  const [tab, setTab] = useState<"market" | "controller">("market");
  const [connector, setConnector] = useState("binance_perpetual");
  const [pair, setPair] = useState("BTC-USDT");
  const [capital, setCapital] = useState(500);
  const [mode, setMode] = useState<Mode>("balanced");

  if (!server) {
    return <p className="p-6 text-[var(--color-text-muted)]">Select a server</p>;
  }

  return (
    <div className="-m-6 flex h-[calc(100%+3rem)] flex-col">
      <TopBar
        server={server} connector={connector} pair={pair}
        capital={capital} mode={mode} tab={tab}
        onConnector={setConnector} onPair={setPair}
        onCapital={setCapital} onMode={setMode} onTab={setTab}
      />
      <div className="flex-1 overflow-hidden">
        {tab === "controller" && (
          <ControllerFirstTab
            server={server} connector={connector} pair={pair}
            capital={capital} mode={mode}
          />
        )}
        {tab === "market" && (
          <MarketFirstTab
            server={server} connector={connector} pair={pair}
            capital={capital} mode={mode}
          />
        )}
      </div>
    </div>
  );
}
